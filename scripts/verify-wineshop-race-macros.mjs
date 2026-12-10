import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const adventure = JSON.parse(readFileSync(new URL('../adventure.json', import.meta.url), 'utf8'));
const data = adventure.scenes.find(scene => scene.name.startsWith('F6 · '));
const AsyncFunction = (async () => {}).constructor;
const game = {user: {isGM: true}};
const messages = [];
const ui = {notifications: {info: message => messages.push(message), warn: message => messages.push(message)}};
const tiles = data.tiles.slice().reverse().map(tile => ({
  ...tile, id: tile._id, async update(changes) { Object.assign(this, changes); },
}));
const unrelated = {id: 'unrelated', flags: {}, hidden: true};
const scene = {id: data._id, tiles: [...tiles, unrelated], async updateEmbeddedDocuments(kind, changes) {
  assert.equal(kind, 'Tile');
  for (const {_id, hidden} of changes) await this.tiles.find(tile => tile.id === _id).update({hidden});
}};
const canvas = {scene};
const controls = ['Reveal Next Race Stop', 'Reveal Whole Race Route', 'Reset Race Route'].map(name => {
  const macro = adventure.macros.find(m => m.name === name);
  return () => new AsyncFunction('game', 'canvas', 'ui', macro.command)(game, canvas, ui);
});
const [next, all, reset] = controls;
const visible = () => tiles.filter(tile => !tile.hidden).map(tile => tile.flags['gongruo-session0'].raceStop).sort();

game.user.isGM = false;
for (const control of controls) await control();
assert.deepEqual(visible(), []);
assert.deepEqual(messages, []);
game.user.isGM = true;
canvas.scene = {...scene, id: 'wrong-scene'};
for (const control of controls) await control();
assert.deepEqual(visible(), []);
assert.equal(messages.length, 3);
assert.ok(messages.every(message => /Open the Wineshop Rooftop Race first/.test(message)));
canvas.scene = scene;

for (const stop of [2, 3, 4, 5, 6]) {
  await next();
  assert.deepEqual(visible(), Array.from({length: stop - 1}, (_, i) => i + 2));
}
await next();
assert.match(messages.at(-1), /last race stop is already visible/);
await reset();
assert.deepEqual(visible(), []);
await next();
assert.deepEqual(visible(), [2]);
await all();
assert.deepEqual(visible(), [2, 3, 4, 5, 6]);
await reset();
assert.deepEqual(visible(), []);
assert.equal(unrelated.hidden, true);

console.log('PASS: Race macros are restricted to the Keeper on F6 and reveal in order, reveal all, and reset without touching unrelated tiles.');
