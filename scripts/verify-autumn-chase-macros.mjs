import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const adventure = JSON.parse(readFileSync(new URL('../adventure.json', import.meta.url), 'utf8'));
const sceneData = adventure.scenes.find(scene => scene.name.startsWith('F5 · '));
const macro = adventure.macros.find(item => item.name === 'Reveal Next Chase Stop');
const AsyncFunction = (async () => {}).constructor;
const execute = new AsyncFunction('game', 'canvas', 'ui', macro.command);
const game = {user: {isGM: true}};
const stop = tile => tile.flags['gongruo-session0']?.chaseStop;
const tiles = sceneData.tiles.slice().reverse().map(tile => ({
  ...tile, async update(changes) { Object.assign(this, changes); },
}));
const canvas = {scene: {id: sceneData._id, tiles}};
const messages = [];
const ui = {notifications: {info: message => messages.push(message)}};
const next = () => execute(game, canvas, ui);
const visible = () => tiles.filter(tile => !tile.hidden).map(stop).sort();
const setHidden = (number, hidden) => { tiles.find(tile => stop(tile) === number).hidden = hidden; };

await next();
assert.deepEqual(visible(), [6]);
await next();
assert.deepEqual(visible(), [6, 7]);
setHidden(6, true);
await next();
assert.deepEqual(visible(), [7, 8]);
setHidden(8, true);
setHidden(9, false);
await next();
assert.deepEqual(visible(), [7, 9]);
assert.match(messages.at(-1), /Show or Hide Chase Stops/);
setHidden(7, true);
setHidden(9, true);
await next();
assert.deepEqual(visible(), [6]);
console.log('PASS: Next Chase Stop starts at 6, skips manually re-hidden earlier stops, and redirects to individual controls after stop 9.');
