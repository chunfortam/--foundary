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
const playlistData = adventure.playlists.find(playlist => playlist._id === sceneData.playlist);
const normalSound = playlistData.sounds.find(sound => sound._id === sceneData.playlistSound);
const reprisalSound = playlistData.sounds.find(sound => sound.path.endsWith('/The_Han_Fog_Rises_Stifled_Breath.ogg'));
assert.match(normalSound.path, /\/Overheat\.ogg$/);
assert.equal(reprisalSound.repeat, true);
accessSync(new URL(`../${reprisalSound.path.split('/').slice(2).join('/')}`, import.meta.url));
const playback = [];
const sounds = new Map([normalSound, reprisalSound].map(sound => [sound._id, {...sound, playing: sound === normalSound}]));
const playlist = {
  sounds,
  async playSound(sound) { playback.push(['play', sound._id]); sound.playing = true; },
  async stopSound(sound) { playback.push(['stop', sound._id]); sound.playing = false; },
};
const scene = {id: sceneData._id, tiles, tokens, weather: sceneData.weather, playlist: sceneData.playlist, playlistSound: sceneData.playlistSound};
const game = {user: {isGM: true}, scenes: {active: scene}, playlists: new Map([[playlistData._id, playlist]])};
const canvas = {scene};
const ui = {notifications: {warn: message => messages.push(message)}};
let choice, tileUpdates = 0, weatherUpdates = 0, legacySelection;
overlay.update = async ({hidden, alpha, 'texture.src': src}) => {
  tileUpdates++;
  Object.assign(overlay, {hidden, alpha});
  if (src) overlay.texture.src = src;
};
scene.update = async (changes) => {
  assert.deepEqual(Object.keys(changes), ['weather', 'playlist', 'playlistSound']);
  weatherUpdates++;
  Object.assign(scene, changes);
};

const V2 = {wait: async ({buttons, rejectClose}) => {
  assert.equal(rejectClose, false);
  assert.deepEqual(buttons.map(button => button.label), ['The reprisal', 'The fog rises', 'Normal map']);
  if (choice) return buttons.find(button => button.action === choice).callback();
}};
class Dialog {
  constructor({buttons}) { this.buttons = buttons; }
  render() { legacySelection = this.buttons[choice].callback(); }
}
const run = (api = {DialogV2: V2}) => execute(game, canvas, ui, {applications: {api}}, Dialog);

const art = 'town_the-reprisal.webp';
accessSync(new URL(`../assets/maps/${art}`, import.meta.url));
for (const [view, weather] of [['reprisal', ''], ['fog', 'fog'], ['reprisal', ''], ['fog', 'fog']]) {
  choice = view;
  await run();
  assert.equal(overlay.hidden, false);
  assert.equal(overlay.alpha, 1);
  assert.equal(overlay.texture.src, `modules/${mod}/assets/maps/${art}`);
  assert.equal(scene.weather, weather);
  assert.equal(scene.playlistSound, reprisalSound._id);
}
choice = undefined;
await run();
assert.deepEqual([tileUpdates, weatherUpdates], [4, 4], 'Closing the picker leaves the current view unchanged');
choice = 'normal';
await run({});
await legacySelection;
assert.equal(overlay.hidden, true);
assert.equal(overlay.alpha, 0);
assert.equal(scene.weather, '');
assert.equal(scene.playlistSound, normalSound._id);
assert.deepEqual(playback, [
  ['stop', normalSound._id], ['play', reprisalSound._id],
  ['stop', reprisalSound._id], ['play', normalSound._id],
], 'Switching fog does not restart the reprisal cue, and normal restores its original track');
assert.deepEqual(placedLabels, originalLabels);
assert.deepEqual(tokens, sceneData.tokens);

choice = 'fog';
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
assert.deepEqual([tileUpdates, weatherUpdates], [5, 5], 'Wrong scene, missing tile, scene changes, and non-GMs cannot switch views');
game.user.isGM = true;
game.scenes.active = {id: 'other-active-scene'};
game.playlists.set('keeper-playlist', {sounds: new Map([['keeper-cue', {}]])});
Object.assign(scene, {playlist: 'keeper-playlist', playlistSound: 'keeper-cue'});
await run();
assert.equal(scene.playlist, playlistData._id);
assert.equal(scene.playlistSound, reprisalSound._id);
assert.equal(game.playlists.get(scene.playlist).sounds.get(scene.playlistSound)._id, reprisalSound._id);
assert.equal(playback.length, 4, 'Preparing an inactive town scene does not start music');
console.log('PASS: Keeper can show the reprisal painting with or without native fog and restore the normal map without changing place labels or tokens.');
console.log('PASS: Closing the picker, switching scenes, missing artwork tile, and non-GM users leave the view unchanged.');
console.log('PASS: Reprisal and fog share the bundled cue without restarting it; normal restores Overheat, and inactive scenes do not start playback.');
console.log('PASS: Preparing a town with a custom playlist saves the bundled playlist and sound together for scene activation.');
