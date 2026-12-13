import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const adventure = JSON.parse(readFileSync(new URL('../adventure.json', import.meta.url), 'utf8'));
const s1 = adventure.scenes.find(scene => scene.name.startsWith('S1 · '));
const {niuBattleMusic: music, niuConvoy: route, niuReinforcements: reinforcementRoute} = s1.flags['gongruo-session0'];
const tiles = s1.tiles.map(tile => ({...tile, id: tile._id})).reverse();
const unrelated = {id: 'unrelated', flags: {}, hidden: false};
const tokens = new Map(s1.tokens.map(token => [token._id, {...token, id: token._id}]));
const tokenUpdates = [];
let blockFrame;
const scene = {
  id: s1._id,
  flags: s1.flags,
  grid: s1.grid,
  tokens,
  tiles: [...tiles, unrelated],
  async updateEmbeddedDocuments(kind, updates, options) {
    if (kind === 'Token') {
      assert.deepEqual(options, {animate: false});
      if (blockFrame) await blockFrame;
      tokenUpdates.push(updates);
      for (const update of updates) Object.assign(tokens.get(update._id), update);
      return;
    }
    assert.equal(kind, 'Tile');
    assert.equal(updates.length, 2);
    for (const {_id, hidden} of updates) tiles.find(tile => tile.id === _id).hidden = hidden;
  },
};
const soundUpdates = [];
const track = {
  playing: false,
  async update(changes) {
    soundUpdates.push([changes, visible()]);
    Object.assign(this, changes);
  },
};
const otherTrack = {playing: true};
const playlist = adventure.playlists.find(p => p._id === music.playlist);
assert.match(playlist.sounds.find(s => s._id === music.sound).path, /\/local\/wu_wang_yi\.ogg$/);
const sounds = new Map([[music.sound, track], ['other', otherTrack]]);
const game = {
  user: {isGM: true, id: 'gm'},
  playlists: new Map([[playlist._id, {sounds}]]),
  scenes: [scene],
};
const next = {id: 'next'};
game.scenes.active = next;
const canvas = {scene};
const warnings = [];
const ui = {notifications: {warn: warning => warnings.push(warning)}};
const AsyncFunction = (async () => {}).constructor;
const [collapse, raise, march, arrive] = [
  'Collapse the gate-tower', 'Raise the gate-tower (reset)', '车队入场 Convoy rides in', '援军到 Reinforcements arrive',
].map(name => {
  const macro = adventure.macros.find(m => m.name === name);
  assert.equal(macro.ownership.default, 0);
  return () => new AsyncFunction('game', 'canvas', 'ui', macro.command)(game, canvas, ui);
});
const visible = () => tiles.filter(tile => !tile.hidden).map(tile => tile.flags['gongruo-session0'].niuTower);
assert.deepEqual(visible(), ['standing']);
game.user.isGM = false;
await collapse();
assert.deepEqual(visible(), ['standing']);
game.user.isGM = true;
canvas.scene = {...scene, id: 'wrong-scene'};
await collapse();
assert.match(warnings.at(-1), /^Open S1/);
canvas.scene = {...scene, tiles: [tiles[1]]};
await collapse();
assert.match(warnings.at(-1), /^Expected one standing and one fallen/);
assert.deepEqual(soundUpdates, []);
canvas.scene = scene;
await collapse();
assert.deepEqual(visible(), ['fallen']);
assert.deepEqual(soundUpdates, []);
await raise();
game.scenes.active = scene;
await collapse();
await collapse();
assert.deepEqual(visible(), ['fallen']);
await raise();
await raise();
assert.deepEqual(visible(), ['standing']);
assert.equal(unrelated.hidden, false);
assert.deepEqual(soundUpdates, [
  [{playing: true}, ['fallen']],
  [{playing: false, pausedTime: null}, ['standing']],
]);
sounds.delete(music.sound);
await collapse();
assert.deepEqual(visible(), ['fallen']);
await raise();
assert.deepEqual(visible(), ['standing']);
sounds.set(music.sound, track);
assert.equal(otherTrack.playing, true);
console.log('PASS: S1 Keeper macros swap only the tower tiles, then start or stop only Wu Wang Yi once.');

const hooks = new Map();
globalThis.game = game;
globalThis.ui = ui;
const register = (event, callback) => hooks.set(event, callback);
globalThis.Hooks = {on: register, once: register};
game.settings = {register() {}};
await import('./update.mjs');
hooks.get('init')();
const updateScene = hooks.get('updateScene');
await updateScene(scene, {active: true}, {}, 'gm');
assert.equal(track.playing, false);
await collapse();
await updateScene(next, {active: false}, {}, 'gm');
await updateScene(next, {active: true}, {}, 'other-gm');
assert.equal(track.playing, true);
await updateScene(scene, {active: true}, {}, 'gm');
assert.equal(track.playing, false);
await collapse();
assert.equal(track.playing, true);
game.scenes.active = next;
await updateScene(next, {active: true}, {}, 'gm');
assert.equal(track.playing, false);
assert.equal(otherTrack.playing, true);
console.log('PASS: Rehearsing S1 never starts music; activating S1 or another scene stops only Wu Wang Yi.');

const convoy = Object.values(route.groups).flat().map(member => member.id);
const intended = s1.tokens.filter(token => !token.hidden && /General Toghan|Escort |Cage cart|Draught horse|General Niu|Prisoner /.test(token.name));
assert.equal(convoy.length, 30);
assert.deepEqual(new Set(convoy), new Set(intended.map(token => token._id)));
const stage = () => convoy.map(id => {
  const {x, y, rotation, hidden, sort} = tokens.get(id);
  return {x, y, rotation, hidden, sort};
});
const original = stage();
const rest = () => [...tokens.values()].filter(token => !convoy.includes(token.id)).map(token => ({...token}));
const restOriginal = rest();

const timers = new Map();
let timerId = 0;
const nativeSetTimeout = globalThis.setTimeout;
const nativeClearTimeout = globalThis.clearTimeout;
globalThis.setTimeout = (callback, delay) => {
  assert.equal(delay, 125);
  timers.set(++timerId, callback);
  return timerId;
};
globalThis.clearTimeout = id => timers.delete(id);
const flush = () => new Promise(setImmediate);
const tick = async () => {
  assert.equal(timers.size, 1);
  const [[, callback]] = timers;
  callback();
  await flush();
};
try {
  await march();
  assert.match(warnings.at(-1), /^Activate S1/);
  game.scenes.active = scene;
  game.user.isGM = false;
  await march();
  game.user.isGM = true;
  await march();
  assert.match(warnings.at(-1), /^Raise the gate-tower/);
  assert.deepEqual(stage(), original);
  await raise();
  const moving = march();
  await flush();
  const atEntry = stage();
  assert.ok(atEntry.every(token => token.hidden));
  assert.notDeepEqual(atEntry, original);
  await march();
  assert.deepEqual(stage(), atEntry);
  const cart = [...tokens.values()].find(token => token.name.endsWith('Cage cart 2'));
  const niu = [...tokens.values()].find(token => token.name.includes('General Niu'));
  const niuOffset = token => [token.x + token.width * scene.grid.size / 2, token.y + token.height * scene.grid.size / 2];
  const distance = () => {
    const [nx, ny] = niuOffset(niu);
    const [cx, cy] = niuOffset(cart);
    return Math.hypot(nx - cx, ny - cy);
  };
  const memberPos = id => Object.values(route.groups).flat().find(member => member.id === id);
  const anchor = memberPos(cart.id);
  const passenger = memberPos(niu.id);
  const aboard = Math.hypot(passenger.x - anchor.x, passenger.y - anchor.y);
  let sawNorth = false;
  for (let i = 0; i < 180; i++) {
    await tick();
    sawNorth ||= !niu.hidden && !cart.hidden && cart.rotation === 90;
    if (!niu.hidden && !cart.hidden) assert.ok(Math.abs(distance() - aboard) < 1.5);
    if (!cart.hidden && cart.rotation > 0 && cart.rotation < 90) break;
  }
  assert.ok(sawNorth && cart.rotation > 0 && cart.rotation < 90);
  let release;
  blockFrame = new Promise(resolve => { release = resolve; });
  await tick();
  const collapseInFlight = collapse();
  await flush();
  assert.deepEqual(visible(), ['standing']);
  release();
  blockFrame = null;
  await Promise.all([moving, collapseInFlight]);
  assert.deepEqual(visible(), ['fallen']);
  assert.equal(timers.size, 0);
  assert.notDeepEqual(stage(), original);
  const stopped = stage();
  await march();
  assert.deepEqual(stage(), stopped);
  await raise();
  const replay = march();
  await flush();
  assert.deepEqual(stage(), atEntry);
  for (let i = 0; timers.size && i < 180; i++) await tick();
  assert.equal(timers.size, 0);
  await replay;
  assert.deepEqual(stage(), original);
  assert.deepEqual(rest(), restOriginal);
  assert.ok(tokenUpdates.flat().every(update => convoy.includes(update._id)));

  const riders = reinforcementRoute.riders.map(({id}) => tokens.get(id));
  const home = () => riders.map(({x, y, hidden}) => ({x, y, hidden}));
  const initial = home();
  const nonRiders = () => [...tokens.values()].filter(token => !riders.includes(token)).map(token => ({...token}));
  const beforeArrival = nonRiders();
  const firstUpdate = tokenUpdates.length;
  await collapse();
  game.scenes.active = next;
  await arrive();
  assert.match(warnings.at(-1), /^Activate S1/);
  game.scenes.active = scene;
  game.user.isGM = false;
  await arrive();
  game.user.isGM = true;
  assert.equal(timers.size, 0);
  assert.deepEqual(home(), initial);

  const entering = arrive();
  await flush();
  await arrive();
  await tick();
  assert.ok(riders.some(token => !token.hidden) && riders.some(token => token.hidden));
  assert.ok(riders.filter(token => !token.hidden).every(token => token.x < reinforcementRoute.entryX));
  await raise();
  await entering;
  assert.equal(timers.size, 0);
  assert.deepEqual(home(), initial);

  await collapse();
  const secondArrival = arrive();
  await flush();
  for (let i = 0; timers.size && i < 30; i++) await tick();
  await secondArrival;
  assert.equal(timers.size, 0);
  assert.deepEqual(home(), reinforcementRoute.riders.map(({x, y}) => ({x, y, hidden: false})));
  assert.deepEqual(visible(), ['fallen']);
  await arrive();
  assert.match(warnings.at(-1), /^Reset the gate-tower/);
  await raise();
  assert.deepEqual(home(), initial);
  assert.deepEqual(nonRiders(), beforeArrival);
  assert.ok(tokenUpdates.slice(firstUpdate).flat().every(update => riders.some(token => token.id === update._id)));
} finally {
  globalThis.setTimeout = nativeSetTimeout;
  globalThis.clearTimeout = nativeClearTimeout;
}
console.log('PASS: The full S1 convoy enters from the north, keeps Niu aboard around the corner, halts on collapse, and can replay to its staged positions.');
console.log('PASS: S1 reinforcements enter from the east with the tower down; reset cancels their arrival and hides them back off-map.');
