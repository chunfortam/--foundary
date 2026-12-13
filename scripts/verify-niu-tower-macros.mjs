import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const adventure = JSON.parse(readFileSync(new URL('../adventure.json', import.meta.url), 'utf8'));
const s1 = adventure.scenes.find(scene => scene.name.startsWith('S1 · '));
const music = s1.flags['gongruo-session0'].niuBattleMusic;
const tiles = s1.tiles.map(tile => ({...tile, id: tile._id})).reverse();
const unrelated = {id: 'unrelated', flags: {}, hidden: false};
const scene = {
  id: s1._id,
  flags: s1.flags,
  tiles: [...tiles, unrelated],
  async updateEmbeddedDocuments(kind, updates) {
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
const [collapse, raise] = ['Collapse the gate-tower', 'Raise the gate-tower (reset)'].map(name => {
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
globalThis.Hooks = {on: (event, callback) => hooks.set(event, callback), once() {}};
await import('./update.mjs');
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
