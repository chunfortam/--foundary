import assert from 'node:assert/strict';
import {accessSync, readFileSync} from 'node:fs';

const mod = 'gongruo-session0';
const adventure = JSON.parse(readFileSync(new URL('../adventure.json', import.meta.url)));
const sceneData = adventure.scenes.find(scene => scene.name.startsWith('7 · '));
const macro = adventure.macros.find(macro => macro.name === '城图 Town map: reprisal');
const AsyncFunction = (async () => {}).constructor;
const execute = new AsyncFunction('game', 'canvas', 'ui', 'foundry', 'Dialog', macro.command);
const tiles = structuredClone(sceneData.tiles);
const overlay = tiles.find(tile => tile.flags[mod].townReprisal);
const placedLabels = tiles.filter(tile => tile.flags[mod].place);
const originalLabels = structuredClone(placedLabels);
const tokens = structuredClone(sceneData.tokens);
const messages = [];
const game = {user: {isGM: true}};
const scene = {id: sceneData._id, tiles, tokens};
const canvas = {scene};
const ui = {notifications: {warn: message => messages.push(message)}};
let choice, updates = 0;
overlay.update = async ({hidden, alpha, 'texture.src': src}) => {
  updates++;
  Object.assign(overlay, {hidden, alpha});
  if (src) overlay.texture.src = src;
};

const V2 = {wait: async ({buttons, rejectClose}) => {
  assert.equal(rejectClose, false);
  if (choice) return buttons.find(button => button.action === choice).callback();
}};
class Dialog {
  constructor({buttons}) { this.buttons = buttons; }
  render() { return this.buttons[choice].callback(); }
}
const run = (api = {DialogV2: V2}) => execute(game, canvas, ui, {applications: {api}}, Dialog);

for (const stage of ['the-gates-fall', 'the-reprisal', 'the-mourning-streets']) {
  choice = stage;
  await run();
  assert.equal(overlay.hidden, false);
  assert.equal(overlay.alpha, 1);
  assert.equal(overlay.texture.src, `modules/${mod}/assets/maps/town_${stage}.webp`);
  accessSync(new URL(`../assets/maps/town_${stage}.webp`, import.meta.url));
}
choice = undefined;
await run();
assert.equal(updates, 3, 'Closing the picker leaves the current view unchanged');
choice = 'normal';
await run({});
assert.equal(overlay.hidden, true);
assert.equal(overlay.alpha, 0);
assert.deepEqual(placedLabels, originalLabels);
assert.deepEqual(tokens, sceneData.tokens);

choice = 'the-gates-fall';
canvas.scene = {id: 'wrong-scene'};
await run();
assert.match(messages.at(-1), /Open Scene 7/);
canvas.scene = {...scene, tiles: placedLabels};
await run();
assert.match(messages.at(-1), /Re-import/);
canvas.scene = scene;
await run({DialogV2: {wait: async ({buttons}) => {
  canvas.scene = {id: 'wrong-scene'};
  await buttons.find(button => button.action === choice).callback();
}}});
canvas.scene = scene;
game.user.isGM = false;
await run();
assert.equal(updates, 4, 'Wrong scene, missing tile, scene changes, and non-GMs cannot switch stages');
console.log('PASS: Keeper can select all reprisal views and restore the original map without changing place labels or tokens.');
console.log('PASS: Closing the picker, switching scenes, missing artwork tile, and non-GM users leave the view unchanged.');
