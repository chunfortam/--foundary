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

const npcScene = {...scene, tokens: [], grid: {
  ...scene.grid,
  measurePath([a, b]) {
    return {distance: this.distance * Math.hypot(b.x - a.x, b.y - a.y) / this.size};
  }
}};
const trackerScene = {
  ...npcScene,
  get flags() { return npcScene.flags; },
  get tokens() { return new Map(npcScene.tokens.map(token => [token.id, token])); },
};
const actors = new Map(adventure.actors.map(actor => [actor._id, actor]));
function combatToken(name, x, changes = {}) {
  const token = s1.tokens.find(t => t.name.includes(name));
  const data = structuredClone(token ? actors.get(token.actorId) : [...actors.values()].find(a => a.name.includes(name)));
  const items = data.items.map(item => {
    if (item.type === 'skill') {
      const base = item.system.adjustments.base;
      assert.equal(typeof base, 'number', item.name);
      item.system.value = Object.values(item.system.adjustments).reduce((total, value) => total + parseInt(value, 10), 0);
    }
    return {...item, id: item._id};
  });
  items.get = id => items.find(i => i.id === id);
  const actor = {
    ...data, items, statuses: new Set(),
    async dealDamage(raw) {
      const {armor, hp} = this.system.attribs;
      const dealt = Math.max(0, raw - Number(armor?.value ?? 0));
      hp.value = Math.max(0, hp.value - dealt);
      if (dealt >= hp.max) this.statuses.add('dead');
      else {
        if (dealt >= Math.ceil(hp.max / 2)) this.statuses.add('criticalWounds');
        if (!hp.value) {
          this.statuses.add('unconscious');
          if (this.statuses.has('criticalWounds')) this.statuses.add('dying');
        }
      }
      return dealt;
    },
    async toggleStatusEffect(status, {active}) {
      assert.equal(active, true);
      this.statuses.add(status);
    },
  };
  actor.system.attribs.db = {value: '1D4'};
  actor.system.attribs.armor ??= {value: 0};
  return {name, id: name, actorId: data._id, actor, x, y: 0, width: 1, height: 1, hidden: false,
    disposition: token?.disposition, parent: npcScene, ...changes};
}
const messages = [];
let rejectWhisper = false;
const dice = [];
const npcHooks = new Map();
const npcSettings = new Map();
const npcGame = {
  user: {isGM: true, id: 'gm'},
  users: {activeGM: {id: 'gm'}},
  scenes: {active: npcScene, get: id => id === trackerScene.id ? trackerScene : undefined},
  settings: {
    register(_mod, key, data) { npcSettings.set(key, data.default); },
    get(_mod, key) { return npcSettings.get(key); },
  },
};
Object.assign(globalThis, {
  game: npcGame, ui, canvas: {scene: npcScene, grid: {
    size: 64, distance: 1.5, units: 'm',
    measurePath([a, b]) { return {distance: 1.5 * Math.hypot(b.x - a.x, b.y - a.y) / 64}; },
  }},
  CONFIG: {specialStatusEffects: {DEFEATED: 'dead'}},
  Hooks: {on(event, fn) { npcHooks.set(event, fn); }, once(event, fn) { npcHooks.set(event, fn); }},
  ChatMessage: {
    getSpeaker: ({token}) => ({alias: token.name}),
    getWhisperRecipients: kind => (assert.equal(kind, 'GM'), [{id: 'gm'}]),
    async create(message) {
      if (rejectWhisper) throw new Error('Whisper rejected');
      messages.push(message);
      return {async update(changes) { Object.assign(message, changes); }};
    },
  },
  Roll: class {
    constructor(formula) { this.formula = formula; }
    evaluateSync({maximize}) {
      assert.ok(maximize);
      this.total = [...this.formula.matchAll(/\d+d(\d+)/gi)].reduce((total, [, faces]) => total + Number(faces), 0);
      return this;
    }
    async evaluate() {
      assert.ok(dice.length, `Unexpected roll: ${this.formula}`);
      this.total = dice.shift();
      return this;
    }
  },
});
await import('./update.mjs?npc-combat');
npcHooks.get('init')();
assert.equal(npcSettings.get('autoNpcTurns'), true);
const npcMacro = adventure.macros.find(m => m.name === 'NPC回合 NPC round');
assert.equal(npcMacro.ownership.default, 0);
const runNpcMacro = new AsyncFunction('game', 'canvas', 'ui', npcMacro.command);
const runRound = () => runNpcMacro(npcGame, globalThis.canvas, ui);

const foot = combatToken('Escort foot soldier 1', 0, {disposition: 1});
const horse = combatToken('Escort horseman 1', -64, {disposition: -1});
const fang = combatToken('Nameless Fang', 64, {disposition: -1});
fang.actor.system.attribs.hp.value = 3;
fang.actor.system.attribs.armor.value = 2;
fang.combatant = {async update({defeated}) { this.isDefeated = defeated; }};
const pc = combatToken('Lu Bluecliff', 192);
const yue = combatToken('Doctor Yue', 0);
yue.actor.items = fang.actor.items;
const niu = combatToken('General Niu', 0);
const prisoner = combatToken('Prisoner 1.1', 0);
const dead = combatToken('Winding Stream', 0);
dead.actor.system.attribs.hp.value = 0;
const hidden = combatToken('Tower Jiang', 0, {hidden: true});
npcScene.tokens = [foot, horse, fang, pc, yue, niu, prisoner, dead, hidden];
npcGame.user.isGM = false;
await runRound();
npcGame.user.isGM = true;
npcGame.scenes.active = next;
await runRound();
npcGame.scenes.active = npcScene;
assert.equal(messages.length, 0);
rejectWhisper = true;
dice.push(15, 30, 7);
await assert.rejects(runRound, /Whisper rejected/);
assert.equal(dice.length, 0);
assert.equal(fang.actor.system.attribs.hp.value, 3);
assert.equal(messages.length, 0);
rejectWhisper = false;
dice.push(15, 30, 7, 35, 5);
await runRound();
assert.equal(dice.length, 0);
assert.equal(messages.length, 2);
assert.match(messages[0].content, /Escort foot soldier 1 → Nameless Fang.*Sabre.*Fight back.*armour absorbed 2; 5 damage.*3 → 0 HP.*Defeated/);
assert.equal(fang.actor.system.attribs.hp.value, 0);
assert.ok(fang.combatant.isDefeated);
assert.deepEqual([...fang.actor.statuses], ['unconscious']);
assert.match(messages[1].content, /Escort horseman 1 → Lu Bluecliff.*Bow.*at the table/);
assert.match(messages[1].content, /Potential damage: 5.*1[Dd]2.*unchanged/);
assert.equal(pc.actor.system.attribs.hp.value, 12);
assert.deepEqual(messages.map(m => m.whisper), [['gm'], ['gm']]);

const fighter = combatToken('Nameless Fang', 0);
fighter.actor.items = fighter.actor.items.filter(item => item.type !== 'weapon');
fighter.actor.items.get = id => fighter.actor.items.find(i => i.id === id);
const du = combatToken('Du Hillwatch', 0);
du.actor.items.find(item => item.name === 'Dodge').system.value = 70;
const togg = combatToken('General Toghan', 0, {disposition: 1});
const owned = combatToken('Marshal Ashu', 128, {disposition: 1});
owned.actor.hasPlayerOwner = true;
const foe = combatToken('Escort foot soldier 2', -64, {disposition: 1});
foe.actor.items.find(item => item.name === 'Dodge').system.value = 35;
const nearbyPc = combatToken('Shen Pearl', 0);
npcScene.tokens = [du, fighter, togg, foe, nearbyPc, owned];
dice.push(50, 15, 8, 30, 20);
await runRound();
assert.equal(dice.length, 0);
assert.match(messages[2].content, /Du Hillwatch → Escort foot soldier 2.*Fight back hits Du Hillwatch/);
assert.match(messages[3].content, /Escort foot soldier 2 → Du Hillwatch.*Dodge.*Dodged/);
console.log('PASS: S1 uses actor sides despite flipped dispositions, skips hidden/defeated and noncombatants, and never attacks allies.');
console.log('PASS: NPC rounds re-pick after defeat, select sabres or bows, apply armour and HP to NPCs, and only whisper potential investigator damage.');

const flags = {};
const rearguard = combatToken('Escort horseman 2', -128);
const trackerTurns = [
  {id: 'c-foot', token: foot}, {id: 'c-pc', token: pc}, {id: 'c-rearguard', token: rearguard},
].map(({id, token}) => ({id, tokenId: token.id, sceneId: npcScene.id}));
delete trackerTurns[2].sceneId;
const combat = {
  active: true, round: 0, turn: null, scene: null,
  turns: trackerTurns, combatants: new Map(trackerTurns.map(c => [c.id, c])),
  settings: {skipDefeated: false},
  get started() { return this.round > 0; },
  getFlag: (_mod, key) => flags[key],
  async update(changes) {
    const [[path, value]] = Object.entries(changes);
    const [, , flag, round, key] = path.split('.');
    ((flags[flag] ??= {})[round] ??= {})[key] = value;
    await updateTurn(this, {flags});
  },
};
const updateTurn = npcHooks.get('updateCombat');
function advance(round, turn, direction = 1) {
  combat.previous = {round: combat.round, turn: combat.turn, combatantId: combat.turns[combat.turn]?.id};
  const changed = {...(round !== combat.round && {round}), ...(turn !== combat.turn && {turn})};
  Object.assign(combat, changed);
  return updateTurn(combat, changed, {direction});
}
npcGame.combat = combat;
const shen = combatToken('Shen Pearl', 0);
npcScene.tokens = [foot, pc, shen, rearguard];
await advance(1, 0, null);
assert.equal(messages.length, 4);
foot.x = 128;
dice.push(35, 7);
npcGame.scenes.active = next;
await Promise.all([advance(1, 1), updateTurn(combat, {turn: 1}, {direction: 1})]);
assert.match(messages[4].content, /Escort foot soldier 1 → Lu Bluecliff.*Sabre.*Potential damage: 7/);
assert.equal(messages.length, 5);
npcGame.scenes.active = npcScene;
await runRound();
assert.match(warnings.at(-1), /Combat Tracker/);
await advance(1, 0, -1);
await advance(1, 1);
await advance(1, 2);
assert.equal(messages.length, 5);
npcScene.tokens = [foot, pc, rearguard];
dice.push(4, 11);
combat.scene = trackerScene;
const npcCanvas = globalThis.canvas;
globalThis.canvas = undefined;
npcGame.scenes.active = next;
await advance(2, 0);
globalThis.canvas = npcCanvas;
npcGame.scenes.active = npcScene;
assert.match(messages[5].content, /Escort horseman 2 → Lu Bluecliff.*Bow.*extreme.*Potential damage: 11 \(8 \+ \(1D6\)\)/i);
assert.ok(flags.resolvedNiuTurns[1]['c-rearguard']);
assert.equal(flags.resolvedNiuTurns[2], undefined);
npcSettings.set('autoNpcTurns', false);
await advance(2, 1);
npcSettings.set('autoNpcTurns', true);
await advance(2, 0, -1);
npcGame.users.activeGM.id = 'other';
await advance(2, 1);
npcGame.users.activeGM.id = 'gm';
await advance(2, 0, -1);
await advance(2, 1, null);
await advance(2, 0, -1);
await advance(2, 2);
await advance(2, 0, -1);
await advance(3, 0);
await advance(2, 2, -1);
rearguard.actor.system.attribs.hp.value = 0;
await advance(3, 0);
assert.match(messages.at(-1).content, /Escort horseman 2 — no attack \(defeated, dead, or at 0 HP\)/);
assert.ok(flags.resolvedNiuTurns[2]['c-rearguard']);
messages.pop();
await advance(4, 0);
await advance(0, null, null);
assert.equal(dice.length, 0);
assert.equal(messages.length, 6);
foot.x = 0;
console.log('PASS: Next Turn resolves the outgoing NPC once from its new position, including the last turn at round rollover.');
console.log('PASS: Combat start, PC turns, rewind, jumps, reset, disabled automation, dead turns, and non-active GMs do not resolve an attack.');
npcGame.combat = null;
const general = combatToken('Marshal Ashu', 0, {name: '<Ashu> & allies'});
npcScene.tokens = [general, pc];
await runRound();
assert.match(messages[6].content, /&lt;Ashu&gt; &amp; allies closes in on Lu Bluecliff — no attack/);
assert.equal(pc.actor.system.attribs.hp.value, 12);
console.log('PASS: Out-of-reach melee posts an escaped GM-only notice with no dice or damage.');
fang.actor.system.attribs.hp.value = 3;
fang.actor.statuses.clear();
fang.combatant.isDefeated = false;
npcScene.tokens = [foot, fang];
dice.push(15, 30, 9);
await runRound();
assert.match(messages[7].content, /Defeated.*Major wound/);
assert.ok(fang.combatant.isDefeated);
assert.deepEqual([...fang.actor.statuses], ['criticalWounds', 'unconscious', 'dying']);
assert.equal(dice.length, 0);
console.log('PASS: A rejected whisper leaves HP untouched; nonfatal zero-HP hits preserve CoC7 unconscious and dying conditions.');
const archer = combatToken('Escort horseman 1', 0);
const diagonal = combatToken('Lu Bluecliff', 64, {y: 64});
npcScene.tokens = [archer, diagonal];
dice.push(90);
await runRound();
assert.match(messages[8].content, /Sabre: 90/);
archer.width = 2;
diagonal.x = 128;
dice.push(90);
await runRound();
assert.match(messages[9].content, /Sabre: 90/);
assert.equal(dice.length, 0);
console.log('PASS: Exact diagonal measurement keeps adjacent token footprints in melee reach, including a two-square token.');
const staged = name => {
  const {x, y, width, height} = s1.tokens.find(token => token.name.endsWith(name));
  return combatToken(name, x, {y, width, height});
};
const stagedEscort = staged('Escort foot soldier 6');
const xie = staged('Xie Cloudmane');
npcScene.tokens = [stagedEscort, xie];
dice.push(90);
await runRound();
assert.match(messages[10].content, /Escort foot soldier 6 → Xie Cloudmane.*Bow: 90/);
xie.x = stagedEscort.x;
xie.y = stagedEscort.y + 128;
dice.push(90);
await runRound();
assert.match(messages[11].content, /Bow: 90/);
assert.equal(dice.length, 0);
console.log('PASS: Escort 6 uses his bow against Xie at the real S1 start positions and across exactly one empty square.');

const winding = combatToken('Winding Stream', 0, {hidden: true});
assert.equal(winding.actor.items.find(item => item.name === 'Dodge').system.value, 65);
const song = combatToken('Song Zeyi', 0);
const unassigned = combatToken('Winding Stream', 0, {id: 'unassigned', actorId: 'custom-actor'});
const candidates = [winding, song, unassigned, general, yue, niu, prisoner, pc, foot];
const diagnosticTurns = candidates.map(token => ({id: token.id, tokenId: token.id, sceneId: npcScene.id}));
Object.assign(combat, {
  round: 5, turn: 0, turns: diagnosticTurns, combatants: new Map(diagnosticTurns.map(c => [c.id, c])),
});
npcScene.tokens = [winding, song, unassigned, general, yue, niu, prisoner, pc];
const initialCount = messages.length;
const errors = [];
const logError = console.error;
console.error = (...args) => errors.push(args);
ui.notifications.error = message => errors.push(message);
rejectWhisper = true;
try {
  await advance(5, 1);
  assert.equal(messages.length, initialCount);
  assert.equal(flags.resolvedNiuTurns[5], undefined);
  assert.match(errors.at(-1), /S1 NPC turn failed/);
  rejectWhisper = false;
  await updateTurn(combat, {turn: 1}, {direction: 1});
} finally {
  rejectWhisper = false;
  console.error = logError;
}
assert.match(messages.at(-1).content, /Winding Stream — no attack \(token is hidden\)/);
assert.ok(flags.resolvedNiuTurns[5][winding.id]);
await updateTurn(combat, {turn: 1}, {direction: 1});
assert.equal(messages.length, initialCount + 1);
await advance(5, 2);
assert.match(messages.at(-1).content, /Song Zeyi — no attack \(no usable weapon\)/);
await advance(5, 3);
assert.match(messages.at(-1).content, /Winding Stream — no attack \(actor has no S1 combat side\)/);
npcScene.tokens = [general, yue, niu, prisoner];
await advance(5, 4);
assert.match(messages.at(-1).content, /Ashu.*no eligible opponent/);
await advance(5, 5);
await advance(5, 6);
await advance(5, 7);
await advance(5, 8);
assert.equal(messages.length, initialCount + 4);
npcScene.tokens = [winding, foot];
npcScene.flags = {};
await advance(6, 0);
assert.match(messages.at(-1).content, /Escort foot soldier 1.*re-import the adventure/);
assert.equal(messages.length, initialCount + 5);
assert.ok(flags.resolvedNiuTurns[5][foot.id]);
assert.ok(messages.slice(initialCount).every(message => message.whisper.join() === 'gm'));
npcScene.flags = scene.flags;
npcScene.tokens = [foot, pc];
combat.round = 6;
combat.turn = 8;
console.error = (...args) => errors.push(args);
rejectWhisper = true;
dice.push(90, 90);
try {
  await advance(7, 0);
  assert.equal(flags.resolvedNiuTurns[6], undefined);
  assert.equal(messages.length, initialCount + 5);
  rejectWhisper = false;
  await updateTurn(combat, {round: 7, turn: 0}, {direction: 1});
} finally {
  rejectWhisper = false;
  console.error = logError;
}
assert.match(messages.at(-1).content, /Escort foot soldier 1 → Lu Bluecliff.*90.*Miss/);
assert.ok(flags.resolvedNiuTurns[6][foot.id]);
assert.equal(dice.length, 0);
console.log('PASS: S1 tracker resolves while viewed but inactive and off-canvas; named skips whisper only to the Keeper and failed whispers can retry.');

const copiedPC = {...pc, name: 'Lu Bluecliff on the copy'};
const copy = {...trackerScene, id: 'copied-s1', tokens: new Map([foot, copiedPC].map(token => [token.id, token]))};
const unrelatedScene = {...copy, id: 'unrelated', flags: {}};
npcGame.scenes.get = id => [trackerScene, copy, unrelatedScene].find(scene => scene.id === id);
combat.scene = copy;
diagnosticTurns.at(-1).sceneId = copy.id;
combat.turn = diagnosticTurns.length - 1;
dice.push(90);
await advance(8, 0);
assert.equal(messages.at(-1).speaker.scene, copy.id);
assert.match(messages.at(-1).content, /Escort foot soldier 1 → Lu Bluecliff on the copy.*90.*Miss/);
assert.ok(flags.resolvedNiuTurns[7][foot.id]);
const copyMessageCount = messages.length;
diagnosticTurns.at(-1).sceneId = unrelatedScene.id;
combat.turn = diagnosticTurns.length - 1;
await advance(9, 0);
assert.equal(messages.length, copyMessageCount);
assert.equal(flags.resolvedNiuTurns[8], undefined);
console.log('PASS: A copied S1 with the combat side flag resolves from its own tokens; an unrelated scene stays silent.');

copy.flags = {'gongruo-session0': {niuCombatSides: {
  ...npcScene.flags['gongruo-session0'].niuCombatSides, [togg.actorId]: 'mongol',
}}};
copy.tokens = new Map([togg, du, foe].map(token => [token.id, token]));
const manualTurns = [togg, du, foe].map(token => ({id: token.id, tokenId: token.id, sceneId: copy.id}));
Object.assign(combat, {
  turn: 0, turns: manualTurns, combatants: new Map(manualTurns.map(c => [c.id, c])),
});
await advance(9, 1);
assert.equal(messages.length, copyMessageCount);
assert.equal(flags.resolvedNiuTurns[9], undefined);
dice.push(90, 90);
await advance(9, 2);
assert.equal(dice.length, 0);
assert.match(messages.at(-1).content, /Du Hillwatch → Escort foot soldier 2.*90.*Miss/);
assert.equal(messages.length, copyMessageCount + 1);
console.log('PASS: Toghan stays silent on Next Turn, and wanderers pick the next-nearest enemy even with the old side mapping.');

const huaide = combatToken('Huaide, the Pagoda Arhat', 192);
assert.equal(huaide.actor.items.find(item => item.name === 'Fighting (Brawl)').system.value, 50);
assert.equal(huaide.actor.items.find(item => item.name === 'Dodge').system.value, 70);
const huaideHp = huaide.actor.system.attribs.hp.value;
copy.tokens = new Map([foot, huaide].map(token => [token.id, token]));
const armourTurns = [foot, huaide].map(token => ({id: token.id, tokenId: token.id, sceneId: copy.id}));
Object.assign(combat, {
  turn: 0, turns: armourTurns, combatants: new Map(armourTurns.map(c => [c.id, c])),
});
dice.push(30, 7);
await advance(9, 1);
assert.equal(dice.length, 0);
assert.match(messages.at(-1).content, /Escort foot soldier 1 → Huaide.*armour absorbed 3; 4 damage/);
assert.equal(huaide.actor.system.attribs.hp.value, huaideHp - 4);
console.log('PASS: Huaide has Dodge 70 and Brawl 50 and absorbs 3 damage with armour.');
