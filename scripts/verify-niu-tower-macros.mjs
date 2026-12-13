import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const adventure = JSON.parse(readFileSync(new URL('../adventure.json', import.meta.url), 'utf8'));
const s1 = adventure.scenes.find(scene => scene.name.startsWith('S1 · '));
const tiles = s1.tiles.map(tile => ({...tile, id: tile._id})).reverse();
const unrelated = {id: 'unrelated', flags: {}, hidden: false};
const scene = {
  id: s1._id,
  tiles: [...tiles, unrelated],
  async updateEmbeddedDocuments(kind, updates) {
    assert.equal(kind, 'Tile');
    assert.equal(updates.length, 2);
    for (const {_id, hidden} of updates) tiles.find(tile => tile.id === _id).hidden = hidden;
  },
};
const game = {user: {isGM: true}};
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
canvas.scene = scene;
await collapse();
await collapse();
assert.deepEqual(visible(), ['fallen']);
await raise();
assert.deepEqual(visible(), ['standing']);
assert.equal(unrelated.hidden, false);
console.log('PASS: S1 Keeper macros collapse and raise the tower by tile flag without touching unrelated tiles.');
