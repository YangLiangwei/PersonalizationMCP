'use strict';

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { randomUUID } = require('node:crypto');
const { createRequire } = require('node:module');
const { setTimeout: delay } = require('node:timers/promises');

const moduleDir = path.resolve(process.env.NETEASE_API_DIR || path.join(os.homedir(), '.local/share/personalizationmcp/netease'));
const authFile = path.resolve(process.env.NETEASE_AUTH_FILE || path.join(os.homedir(), '.config/personalizationmcp/netease/auth.json'));
const report = (data) => process.stdout.write(JSON.stringify(data) + '\n');
// The dependency's diagnostic output is never part of the MCP protocol.
console.log = console.info = console.warn = console.error = () => {};

let sdk;
class BridgeError extends Error {}

function loadSdk() {
  try {
    return createRequire(path.resolve(moduleDir, 'package.json'))('@neteasecloudmusicapienhanced/api');
  } catch {
    throw new BridgeError('NetEase Enhanced is not installed in the configured directory.');
  }
}

async function query(name, params = {}) {
  let response;
  for (let attempt = 0; attempt < 2; attempt += 1) {
    try {
      response = await sdk[name]({ ...params, proxy: process.env.NETEASE_API_PROXY, timeout: 9000 });
      break;
    } catch (error) {
      const transient = [502, 503, 504].includes(error?.status);
      if (name.startsWith('login_') || !transient || attempt === 1) {
        throw new BridgeError('NetEase could not complete the request.');
      }
      await delay(300);
    }
  }
  if (!response?.body) throw new BridgeError('NetEase returned an unexpected response.');
  return response.body;
}

function selectCookie(input) {
  const header = Array.isArray(input) ? input.join('; ') : String(input || '');
  const fields = header.split(';').map((part) => part.trim());
  const music = fields.find((part) => /^MUSIC_U=[^=;\s]/.test(part));
  if (!music) return '';
  const csrf = fields.find((part) => /^__csrf=[^;\s]+$/.test(part));
  return [music, csrf].filter(Boolean).join('; ');
}

function readSession() {
  try {
    if (fs.statSync(authFile).mode & 0o077) {
      throw new BridgeError('NetEase session file must have owner-only permissions.');
    }
    const cookie = selectCookie(JSON.parse(fs.readFileSync(authFile, 'utf8')).cookie);
    if (cookie) return cookie;
  } catch (error) {
    if (error instanceof BridgeError) throw error;
  }
  throw new BridgeError('Sign in to NetEase Cloud Music locally before using account tools.');
}

function saveSession(cookie) {
  const directory = path.dirname(authFile);
  fs.mkdirSync(directory, { recursive: true, mode: 0o700 });
  const temporary = path.join(directory, '.login-' + randomUUID());
  try {
    fs.writeFileSync(temporary, JSON.stringify({ cookie }) + '\n', { mode: 0o600, flag: 'wx' });
    fs.renameSync(temporary, authFile);
  } finally {
    fs.rmSync(temporary, { force: true });
  }
}

async function account(cookie) {
  const body = await query('user_account', { cookie });
  const current = body.profile;
  if (body.code !== 200 || !current?.userId) {
    throw new BridgeError('NetEase login is unavailable or expired. Scan a new QR code locally.');
  }
  return { user_id: current.userId, nickname: current.nickname, url: 'https://music.163.com/#/user/home?id=' + current.userId };
}

async function login(output) {
  if (!output) throw new BridgeError('Specify a local output file for the login QR image.');
  const keyResponse = await query('login_qr_key');
  const key = keyResponse.data?.unikey || keyResponse.unikey;
  if (!key) throw new BridgeError('NetEase did not issue a login QR key.');
  const qr = (await query('login_qr_create', { key, qrimg: true })).data?.qrimg;
  if (typeof qr !== 'string' || !/^data:image\/png;base64,[A-Za-z0-9+/=]+$/.test(qr)) {
    throw new BridgeError('NetEase did not supply a login QR image.');
  }
  fs.writeFileSync(output, Buffer.from(qr.split(',')[1], 'base64'), { mode: 0o600, flag: 'wx' });
  report({ status: 'waiting_for_scan' });
  const deadline = Date.now() + 180_000;
  let consecutiveFailures = 0;
  let scanReported = false;
  while (Date.now() < deadline) {
    await delay(2000);
    let status;
    try {
      status = await query('login_qr_check', { key });
      consecutiveFailures = 0;
    } catch (error) {
      consecutiveFailures += 1;
      if (consecutiveFailures >= 5) throw error;
      continue;
    }
    if (status.code === 800) break;
    if (status.code === 803) {
      const cookie = selectCookie(status.cookie);
      if (!cookie) throw new BridgeError('NetEase did not return a signed-in session.');
      saveSession(cookie);
      report({ status: 'signed_in' });
      return;
    }
    if (status.code === 802 && !scanReported) {
      report({ status: 'waiting_for_phone_confirmation' });
      scanReported = true;
    }
    if (![801, 802].includes(status.code)) {
      throw new BridgeError('NetEase rejected the QR login request.');
    }
  }
  throw new BridgeError('The NetEase login QR code expired.');
}

function song(entry) {
  if (!entry?.id || typeof entry.name !== 'string') return null;
  return {
    id: entry.id,
    title: entry.name,
    artists: (entry.ar || entry.artists || []).map((item) => item.name),
    url: 'https://music.163.com/#/song?id=' + entry.id,
  };
}

function getList(body, rows) {
  if (body.code !== 200 || !Array.isArray(rows)) {
    throw new BridgeError('NetEase did not return the requested records.');
  }
  return rows;
}

async function read(operation, arg1, arg2, option) {
  const cookie = readSession();
  if (operation === 'profile') return account(cookie);
  const limit = Number(arg1);
  const offset = Number(arg2 || 0);
  if (!Number.isInteger(limit) || limit < 1 || limit > 50 || !Number.isSafeInteger(offset) || offset < 0) {
    throw new BridgeError('Limit must be 1–50 and offset must be a nonnegative integer.');
  }
  if (operation === 'recent') {
    const data = await query('record_recent_song', { cookie, limit });
    const tracks = getList(data, data.data?.list).slice(0, limit).flatMap((entry) => {
      const track = song(entry.data || entry.song);
      return track ? [{ ...track, played_at_ms: entry.playTime ?? null }] : [];
    });
    return { tracks };
  }
  if (operation === 'playlist_tracks') {
    const id = Number(option);
    if (!Number.isSafeInteger(id) || id <= 0) throw new BridgeError('Provide a valid NetEase playlist ID.');
    const data = await query('playlist_track_all', { id, limit, offset, cookie });
    return { playlist_id: id, tracks: getList(data, data.songs).map(song).filter(Boolean) };
  }

  const uid = (await account(cookie)).user_id;
  if (operation === 'rank') {
    if (option !== 'week' && option !== 'all') throw new BridgeError('Choose week or all for the listening period.');
    const recent = option === 'week';
    const data = await query('user_record', { uid, type: recent ? 1 : 0, cookie });
    const tracks = getList(data, recent ? data.weekData : data.allData).slice(0, limit).flatMap((entry) => {
      const track = song(entry.song);
      return track ? [{ ...track, play_count: entry.playCount ?? null }] : [];
    });
    return { period: option, tracks };
  }
  if (operation === 'playlists') {
    const data = await query('user_playlist', { uid, limit, offset, cookie });
    const playlists = getList(data, data.playlist).map((item) => ({
      id: item.id, name: item.name, track_count: item.trackCount, own_playlist: item.creator?.userId === uid,
      url: 'https://music.163.com/#/playlist?id=' + item.id,
    }));
    return { playlists, has_more: data.more === true };
  }
  if (operation === 'likes') {
    const data = await query('likelist', { uid, cookie });
    const ids = getList(data, data.ids);
    const page = ids.slice(offset, offset + limit);
    if (!page.length) return { tracks: [], total: ids.length };
    const detail = await query('song_detail', { ids: page.join(','), cookie });
    const byId = new Map(getList(detail, detail.songs).map((entry) => [entry.id, song(entry)]));
    return { tracks: page.map((id) => byId.get(id)).filter(Boolean), total: ids.length };
  }
  throw new BridgeError('Unknown NetEase query.');
}

async function main(action, arg1, arg2, option) {
  sdk = loadSdk();
  if (action === 'login') {
    await login(arg1);
  } else {
    report(await read(action, arg1, arg2, option));
  }
}

let temporaryDirectory;
async function run() {
  const [action, arg1, arg2, option] = process.argv.slice(2);
  const firstArgument = action === 'login' && arg1 ? path.resolve(arg1) : arg1;
  temporaryDirectory = fs.mkdtempSync(path.join(os.tmpdir(), 'personalhub-netease-'));
  // Enhanced creates an anonymous token file under the system temporary directory when loaded.
  process.env.TMPDIR = temporaryDirectory;
  process.chdir(temporaryDirectory);
  await main(action, firstArgument, arg2, option);
}

run().catch((error) => {
  report({ error: error instanceof BridgeError ? error.message : 'NetEase query failed.' });
  process.exitCode = 1;
}).finally(() => {
  if (temporaryDirectory) fs.rmSync(temporaryDirectory, { recursive: true, force: true });
});
