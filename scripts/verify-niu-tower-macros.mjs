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
let clock = 0;
let nextSaveMs = 0;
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
      clock += nextSaveMs;
      nextSaveMs = 0;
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
const pauseListeners = new Set();
globalThis.game = game;
globalThis.ui = ui;
const register = (event, callback) => hooks.set(event, callback);
globalThis.Hooks = {
  on(event, callback) {
    if (event === 'pauseGame') pauseListeners.add(callback);
    else register(event, callback);
  },
  once: register,
  off(event, callback) {
    assert.equal(event, 'pauseGame');
    assert.ok(pauseListeners.delete(callback));
  },
};
const setPaused = paused => {
  game.paused = paused;
  for (const listener of pauseListeners) listener(paused);
};
const settings = new Map();
let speed;
game.settings = {
  register(mod, key, config) { settings.set(`${mod}.${key}`, config); },
  get(mod, key) {
    assert.equal(key, 'marchSpeed');
    return speed ?? settings.get(`${mod}.${key}`).default;
  },
};
await import('./update.mjs');
hooks.get('init')();
const marchSettings = settings.get('gongruo-session0.marchSpeed');
assert.equal(marchSettings.scope, 'world');
assert.equal(marchSettings.config, true);
assert.equal(marchSettings.type, Number);
assert.equal(marchSettings.default, 0.625);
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
const nativePerformance = globalThis.performance;
globalThis.performance = {now: () => clock};
globalThis.setTimeout = (callback, delay) => {
  assert.ok(delay > 0 && delay <= 125);
  timers.set(++timerId, {callback, delay});
  return timerId;
};
globalThis.clearTimeout = id => timers.delete(id);
const flush = () => new Promise(setImmediate);
const tick = async () => {
  assert.equal(timers.size, 1);
  const [{callback, delay}] = timers.values();
  clock += delay;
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
  let testedPause = false;
  for (let i = 0; i < 360; i++) {
    const northY = !cart.hidden && cart.rotation === 90 ? cart.y : null;
    await tick();
    if (northY !== null && cart.rotation === 90) assert.equal(cart.y - northY, 5);
    sawNorth ||= !niu.hidden && !cart.hidden && cart.rotation === 90;
    if (sawNorth && !testedPause) {
      const frozen = stage();
      const frozenUpdates = tokenUpdates.length;
      setPaused(true);
      for (let i = 0; i < 5; i++) await tick();
      assert.deepEqual(stage(), frozen);
      assert.equal(tokenUpdates.length, frozenUpdates);
      setPaused(false);
      await tick();
      assert.equal(cart.y, frozen[convoy.indexOf(cart.id)].y + 5);
      testedPause = true;
    }
    if (!niu.hidden && !cart.hidden) assert.ok(Math.abs(distance() - aboard) < 1.5);
    if (!cart.hidden && cart.rotation > 0 && cart.rotation < 90) break;
  }
  assert.ok(testedPause && cart.rotation > 0 && cart.rotation < 90);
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
  speed = 1.25;
  const replay = march();
  await flush();
  assert.deepEqual(stage(), atEntry);
  let measuredConvoySpeed = false;
  for (let i = 0; timers.size && i < 180; i++) {
    const northY = !cart.hidden && cart.rotation === 90 ? cart.y : null;
    await tick();
    if (northY !== null && cart.rotation === 90) {
      assert.equal(cart.y - northY, 10);
      measuredConvoySpeed = true;
    }
  }
  assert.ok(measuredConvoySpeed);
  assert.equal(timers.size, 0);
  await replay;
  assert.deepEqual(stage(), original);
  setPaused(true);
  const waitingConvoy = march();
  await flush();
  await tick();
  assert.deepEqual(stage(), original);
  await raise();
  await waitingConvoy;
  assert.equal(timers.size, 0);
  assert.equal(pauseListeners.size, 0);
  setPaused(false);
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

  speed = undefined;
  const entering = arrive();
  await flush();
  await arrive();
  await tick();
  assert.ok(riders.some(token => !token.hidden) && riders.some(token => token.hidden));
  assert.ok(riders.filter(token => !token.hidden).every(token => token.x < reinforcementRoute.entryX));
  assert.equal(Math.min(...riders.map(token => token.x)), reinforcementRoute.entryX - 5);
  setPaused(true);
  const frozenRiders = home();
  const frozenUpdates = tokenUpdates.length;
  for (let i = 0; i < 5; i++) await tick();
  assert.deepEqual(home(), frozenRiders);
  assert.equal(tokenUpdates.length, frozenUpdates);
  await raise();
  await entering;
  assert.equal(timers.size, 0);
  assert.equal(pauseListeners.size, 0);
  assert.deepEqual(home(), initial);
  setPaused(false);

  await collapse();
  speed = 1.25;
  const secondArrival = arrive();
  await flush();
  nextSaveMs = 50;
  await tick();
  assert.equal(Math.min(...riders.map(token => token.x)), reinforcementRoute.entryX - 10);
  assert.equal([...timers.values()][0].delay, 75);
  nextSaveMs = 175;
  await tick();
  assert.equal(Math.min(...riders.map(token => token.x)), reinforcementRoute.entryX - 34);
  for (let i = 0; timers.size && i < 30; i++) await tick();
  await secondArrival;
  assert.equal(timers.size, 0);
  assert.deepEqual(home(), reinforcementRoute.riders.map(({x, y}) => ({x, y, hidden: false})));
  assert.deepEqual(visible(), ['fallen']);
  await arrive();
  assert.match(warnings.at(-1), /^Reset the gate-tower/);
  await raise();
  assert.deepEqual(home(), initial);
  setPaused(true);
  const pausedArrival = arrive();
  await flush();
  game.scenes.active = next;
  await tick();
  await pausedArrival;
  assert.equal(timers.size, 0);
  assert.equal(pauseListeners.size, 0);
  assert.deepEqual(home(), initial);
  setPaused(false);
  assert.deepEqual(nonRiders(), beforeArrival);
  assert.ok(tokenUpdates.slice(firstUpdate).flat().every(update => riders.some(token => token.id === update._id)));
} finally {
  globalThis.setTimeout = nativeSetTimeout;
  globalThis.clearTimeout = nativeClearTimeout;
  globalThis.performance = nativePerformance;
}
console.log('PASS: The full S1 convoy enters from the north, keeps Niu aboard around the corner, halts on collapse, and can replay to its staged positions.');
console.log('PASS: S1 reinforcements enter from the east with the tower down; reset cancels their arrival and hides them back off-map.');
console.log('PASS: Both S1 marches use the 0.625 squares/s world default and read the changed speed on replay.');
console.log('PASS: Token save latency counts toward frame time, and an over-budget save does not slow the route clock.');
console.log('PASS: Time Stop freezes both marches, unpausing resumes without a jump, and reset or scene change still cancels.');
