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
let dialog;
const foundry = {applications: {api: {DialogV2: {async wait(options) { dialog = options; }}}}};
const controls = ['Reveal Next Race Stop', 'Reveal Whole Race Route', 'Reset Race Route', 'Show or Hide Race Stops'].map(name => {
  const macro = adventure.macros.find(m => m.name === name);
  return () => new AsyncFunction('game', 'canvas', 'ui', 'foundry', macro.command)(game, canvas, ui, foundry);
});
const [next, all, reset, manage] = controls;
const visible = () => tiles.filter(tile => !tile.hidden).map(tile => tile.flags['gongruo-session0'].chaseStop ?? 'shortcut').sort();

game.user.isGM = false;
for (const control of controls) await control();
assert.deepEqual(visible(), []);
assert.deepEqual(messages, []);
game.user.isGM = true;
canvas.scene = {...scene, id: 'wrong-scene'};
for (const control of controls) await control();
assert.deepEqual(visible(), []);
assert.equal(messages.length, 4);
assert.ok(messages.every(message => /Open the Wineshop Rooftop Race first/.test(message)));
canvas.scene = scene;

await next();
assert.deepEqual(visible(), [4, 5, 7, 8, 'shortcut']);
await next();
assert.deepEqual(visible(), [4, 5, 6, 7, 8, 'shortcut']);
await next();
assert.match(messages.at(-1), /Show or Hide Race Stops/);
await reset();
assert.deepEqual(visible(), []);
await manage();
assert.equal(dialog.window.title, 'Show or Hide Race Stops');
await dialog.buttons.find(button => button.label === 'Reveal Long leap').callback();
assert.deepEqual(visible(), ['shortcut']);
await next();
assert.deepEqual(visible(), [4, 5, 7, 8, 'shortcut']);
await manage();
await dialog.buttons.find(button => button.label === 'Reveal 6 · Red pennant').callback();
assert.deepEqual(visible(), [4, 5, 6, 7, 8, 'shortcut']);
await manage();
await dialog.buttons.find(button => button.label === 'Hide 4 · Alley gap').callback();
assert.deepEqual(visible(), [5, 6, 7, 8, 'shortcut']);
await next();
assert.deepEqual(visible(), [5, 6, 7, 8, 'shortcut']);
await all();
assert.deepEqual(visible(), [4, 5, 6, 7, 8, 'shortcut']);
await dialog.buttons.find(button => button.label === 'Hide all').callback();
assert.deepEqual(visible(), []);
assert.equal(unrelated.hidden, true);

console.log('PASS: Keeper-only F6 macros reveal the fork and finish in order, toggle stops or the shortcut, reveal all, and reset without touching unrelated tiles.');
