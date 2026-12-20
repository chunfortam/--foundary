import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const MOD = 'gongruo-session0';
const adventureJson = JSON.parse(readFileSync(new URL('../adventure.json', import.meta.url), 'utf8'));
const moduleJson = JSON.parse(readFileSync(new URL('../module.json', import.meta.url), 'utf8'));

class MockCollection extends Map {
  [Symbol.iterator]() { return this.values(); }
  find(fn) { for (const v of this.values()) if (fn(v)) return v; }
  filter(fn) { const out = []; for (const v of this.values()) if (fn(v)) out.push(v); return out; }
  some(fn) { for (const v of this.values()) if (fn(v)) return true; return false; }
}

function makeTokenDoc(data) {
  const source = structuredClone(data);
  return {
    id: source._id,
    _id: source._id,
    actorId: source.actorId,
    x: source.x,
    y: source.y,
    flags: source.flags ?? {},
    toObject() { return structuredClone(source); },
  };
}

function makeSceneDoc(sceneData) {
  const doc = {
    id: sceneData._id,
    _id: sceneData._id,
    name: sceneData.name,
    tokens: new MockCollection(),
    tiles: new MockCollection(),
    async updateEmbeddedDocuments(kind, updates) {
      assert.equal(kind, 'Tile');
      for (const {_id, hidden} of updates) doc.tiles.get(_id).hidden = hidden;
    },
  };
  for (const t of sceneData.tokens ?? []) doc.tokens.set(t._id, makeTokenDoc(t));
  for (const tile of sceneData.tiles ?? []) doc.tiles.set(tile._id, {...structuredClone(tile), id: tile._id});
  return doc;
}

// Simulate Foundry globals before importing scripts/update.mjs so Hooks.once runs.
const hookCallbacks = {};
const registeredSettings = {};
const settingsStore = {};
const notifications = {info: [], warn: [], error: []};
let sidebarRenders = 0;
let currentAdventurePayload = adventureJson;
let failImportContent = false;

globalThis.Hooks = {
  on(name, fn) { hookCallbacks[name] = fn; },
  once(name, fn) { hookCallbacks[name] = fn; },
};
globalThis.fetch = async () => ({
  ok: true,
  status: 200,
  async json() { return structuredClone(currentAdventurePayload); },
});
globalThis.ui = {
  notifications: {
    info: msg => notifications.info.push(msg),
    warn: msg => notifications.warn.push(msg),
    error: msg => notifications.error.push(msg),
  },
  sidebar: {
    async render() { sidebarRenders += 1; },
  },
};
globalThis.game = {
  user: {isGM: true},
  modules: new Map([[MOD, {version: moduleJson.version}]]),
  settings: {
    register(mod, key, cfg) {
      registeredSettings[`${mod}.${key}`] = cfg;
      if (!(key in settingsStore)) settingsStore[key] = structuredClone(cfg.default);
    },
    get(_mod, key) { return structuredClone(settingsStore[key]); },
    async set(_mod, key, value) { settingsStore[key] = structuredClone(value); },
  },
  scenes: new MockCollection(),
};
globalThis.CONFIG = {
  Adventure: {
    documentClass: class MockAdventure {
      constructor(data) { this.data = data; }
      async prepareImport() {
        const toCreate = {Scene: []};
        const toUpdate = {Scene: []};
        for (const s of this.data.scenes) {
          if (game.scenes.has(s._id)) toUpdate.Scene.push(structuredClone(s));
          else toCreate.Scene.push(structuredClone(s));
        }
        return {toCreate, toUpdate};
      }
      async importContent(importData) {
        if (failImportContent) throw new Error('simulated import failure');
        for (const s of importData.toCreate?.Scene ?? []) game.scenes.set(s._id, makeSceneDoc(s));
        for (const s of importData.toUpdate?.Scene ?? []) game.scenes.set(s._id, makeSceneDoc(s));
      }
    },
  },
};

const {preservePlacedTokens, reimport} = await import(new URL('./update.mjs', import.meta.url));

const props = new Set(['渡船 River boat', '药车 Medicine cart', '囚车 Cage cart', '挽马 Draught horse',
  '彩楼 Painted gate-tower', '神臂弓 God-Arm Bow', '戴镣囚犯 Shackled prisoner', '路人 Bystander']);
const actorBars = new Map();
const friendlyIds = new Set();
for (const actor of adventureJson.actors) {
  const prototype = actor.prototypeToken;
  const friendly = actor.type === 'npc' && prototype.disposition === 1;
  if (friendly) friendlyIds.add(actor._id);
  const expected = props.has(actor.name) ? 0 : actor.type === 'character' || friendly ? 50 : 40;
  assert.equal(prototype.displayBars, expected, actor.name);
  assert.equal(prototype.bar1.attribute, 'attribs.hp', actor.name);
  actorBars.set(actor._id, expected);
}
for (const scene of adventureJson.scenes) {
  for (const token of scene.tokens) {
    assert.equal(token.displayBars, scene.name.startsWith('F6 · ') ? 0 : actorBars.get(token.actorId),
      `${scene.name}: ${token.name}`);
    assert.equal(token.bar1.attribute, 'attribs.hp', token.name);
  }
}

// 1. Init hook registers settings including kitTokenIds.
assert.equal(typeof hookCallbacks.init, 'function');
hookCallbacks.init();
assert.equal(registeredSettings[`${MOD}.kitTokenIds`].type, Array);
assert.deepEqual(registeredSettings[`${MOD}.kitTokenIds`].default, []);

// Populate world with all kit scenes except the last one (to test toCreate + toUpdate together),
// plus a GM-created custom scene that is not in adventure.json.
const newKitScene = adventureJson.scenes.at(-1);
for (const s of adventureJson.scenes.slice(0, -1)) game.scenes.set(s._id, makeSceneDoc(s));
const customScene = makeSceneDoc({
  _id: 'customScene00001',
  name: 'GM Custom Encounter',
  tokens: [{_id: 'customSceneTok01', actorId: 'customActor00001', name: 'Bandit', x: 100, y: 200}],
});
game.scenes.set(customScene.id, customScene);

// Pick a scene with kit tokens and add GM-placed tokens:
// - linked PC token
// - unlinked NPC token with modified delta (HP/effects)
// - custom actor token with a stale v14 level id
// - also move a kit token to verify kit tokens are still updated in place from adventure.json
const banquet = adventureJson.scenes.find(s => s.name.startsWith("1 · "));
const banquetDoc = game.scenes.get(banquet._id);
const firstKitToken = banquet.tokens[0];
banquetDoc.tokens.get(firstKitToken._id).toObject = () => ({...structuredClone(firstKitToken), x: 9999});
const friendlyScene = adventureJson.scenes.find(s => s._id !== newKitScene._id
  && s.tokens.some(t => friendlyIds.has(t.actorId)));
const shippedFriendly = friendlyScene.tokens.find(t => friendlyIds.has(t.actorId));
game.scenes.get(friendlyScene._id).tokens.set(shippedFriendly._id,
  makeTokenDoc({...shippedFriendly, displayBars: 40}));
const gmFriendly = {...shippedFriendly, _id: 'gmPlacedAlly0001', displayBars: 40};
game.scenes.get(friendlyScene._id).tokens.set(gmFriendly._id, makeTokenDoc(gmFriendly));

const gmLinked = {
  _id: 'gmPlacedPc000001',
  actorId: firstKitToken.actorId,
  actorLink: true,
  name: 'GM Placed PC',
  x: 320,
  y: 448,
  level: 'defaultLevel0000',
  flags: {},
};
const gmUnlinked = {
  _id: 'gmPlacedNpc00002',
  actorId: banquet.tokens[1].actorId,
  actorLink: false,
  name: 'Wounded Guard',
  x: 512,
  y: 640,
  level: 'defaultLevel0000',
  delta: {_id: 'delta00000000001', system: {attribs: {hp: {value: 4}}}},
  flags: {},
};
const gmStaleLevel = {
  _id: 'gmPlacedCustom03',
  actorId: 'gmCustomActor999',
  actorLink: false,
  name: 'Custom Messenger',
  x: 700,
  y: 800,
  level: 'oldMigratedLevel',
  flags: {},
};
for (const t of [gmLinked, gmUnlinked, gmStaleLevel]) banquetDoc.tokens.set(t._id, makeTokenDoc(t));

const tea = adventureJson.scenes.find(s => s.name.startsWith('8 · '));
const kitLing = tea.tokens.find(t => t.name === 'Ling Xuchun 凌序春');
const keeperLing = {...kitLing, _id: 'keeperPlacedLing', x: 500, y: 650, hidden: true};
const teaDoc = game.scenes.get(tea._id);
teaDoc.tokens.delete(kitLing._id);
teaDoc.tokens.set(keeperLing._id, makeTokenDoc(keeperLing));
const otherLing = banquet.tokens.find(t => t.actorId === kitLing.actorId);
const unlinkedLing = {...otherLing, _id: 'keeperUnlinkedHO', actorLink: false};
banquetDoc.tokens.set(unlinkedLing._id, makeTokenDoc(unlinkedLing));

// Toggle a town-map place tile to confirm existing tile-preservation still works.
const town = adventureJson.scenes.find(s => s.tiles?.some(t => t.flags?.[MOD]?.place));
const townDoc = game.scenes.get(town._id);
const hiddenPlace = town.tiles.find(t => t.flags?.[MOD]?.place && t.hidden);
townDoc.tiles.get(hiddenPlace._id).hidden = false;

// 2. First upgrade (prevKitTokenIds is empty): GM tokens kept, kit tokens updated, town tile kept.
await reimport();
const after1 = game.scenes.get(banquet._id);
const extraFriendly = Number(friendlyScene._id === banquet._id);
assert.equal(after1.tokens.size, banquet.tokens.length + 4 + extraFriendly);
assert.equal(after1.tokens.get(firstKitToken._id).x, firstKitToken.x, 'kit token updated from adventure.json');
assert.equal(after1.tokens.get(gmLinked._id).x, 320);
assert.deepEqual(after1.tokens.get(gmUnlinked._id).toObject().delta, gmUnlinked.delta);
assert.equal(after1.tokens.get(gmStaleLevel._id).toObject().level, banquet.initialLevel);
assert.equal(game.scenes.get(customScene.id).tokens.has('customSceneTok01'), true);
assert.equal(game.scenes.get(town._id).tiles.get(hiddenPlace._id).hidden, false);
assert.equal(game.scenes.has(newKitScene._id), true);
assert.deepEqual(game.scenes.get(tea._id).tokens.filter(t => t.actorId === kitLing.actorId).map(t => t.toObject()),
  [keeperLing], 'a pre-existing linked Ling replaces the incoming starter token on the same scene');
assert.equal(after1.tokens.has(otherLing._id), true, 'an unlinked copy does not suppress the starter token');
assert.equal(after1.tokens.has(unlinkedLing._id), true);
const updatedFriendlies = game.scenes.get(friendlyScene._id).tokens;
assert.equal(updatedFriendlies.get(shippedFriendly._id).toObject().displayBars, 50);
assert.equal(updatedFriendlies.get(gmFriendly._id).toObject().displayBars, 40);
console.log('PASS: Friendly NPC HP bars are public on prototypes and shipped tokens; re-import leaves GM-placed bars alone.');

const totalKitTokens = adventureJson.scenes.reduce((n, s) => n + s.tokens.length, 0);
assert.equal(settingsStore.kitTokenIds.length, totalKitTokens);
assert.equal(settingsStore.importedVersion, moduleJson.version);
assert.equal(sidebarRenders, 1);

// 3. Subsequent re-import: kit removes a kit token; GM copy-pastes a kit token (new _id, same flags/actor).
const removedKitToken = banquet.tokens[1];
const gmCopyOfKit = {
  ...structuredClone(firstKitToken),
  _id: 'gmCopiedKitTok04',
  x: 128,
  y: 128,
};
after1.tokens.set(gmCopyOfKit._id, makeTokenDoc(gmCopyOfKit));

const nextAdventure = structuredClone(adventureJson);
const nextBanquet = nextAdventure.scenes.find(s => s._id === banquet._id);
nextBanquet.tokens = nextBanquet.tokens.filter(t => t._id !== removedKitToken._id);
currentAdventurePayload = nextAdventure;

await reimport();
const after2 = game.scenes.get(banquet._id);
assert.equal(after2.tokens.has(removedKitToken._id), false, 'removed kit token is not resurrected');
assert.equal(after2.tokens.has(gmCopyOfKit._id), true, 'GM copy of kit token is preserved');
assert.equal(after2.tokens.has(gmLinked._id), true, 'previously placed GM tokens survive repeated re-imports');
assert.equal(after2.tokens.has(gmUnlinked._id), true);
assert.equal(after2.tokens.has(gmStaleLevel._id), true);
assert.equal(after2.tokens.size, nextBanquet.tokens.length + 5 + extraFriendly);
assert.equal(settingsStore.kitTokenIds.includes(removedKitToken._id), false);
assert.deepEqual(game.scenes.get(tea._id).tokens.filter(t => t.actorId === kitLing.actorId).map(t => t.toObject()),
  [keeperLing], 'repeated re-import still preserves exactly one linked Ling');
console.log('PASS: an existing Keeper-placed linked HO4 token keeps its placement and visibility without duplication.');

// 4. Failed importContent does not overwrite saved settings.
const prevSavedIds = structuredClone(settingsStore.kitTokenIds);
game.modules.get(MOD).version = '0.6.99';
failImportContent = true;
await assert.rejects(() => reimport(), /simulated import failure/);
assert.deepEqual(settingsStore.kitTokenIds, prevSavedIds);
assert.equal(settingsStore.importedVersion, moduleJson.version);

// 5. Direct unit check: v12/v13 token without level field stays untouched.
const v12Data = {
  toCreate: {Scene: []},
  toUpdate: {Scene: [{_id: 's1', tokens: [{_id: 'k1', x: 0, y: 0}]}]},
};
const v12Scenes = new Map([['s1', {
  tokens: [{_id: 'k1', x: 5, y: 5}, {_id: 'g1', x: 10, y: 20}],
}]]);
const ids = preservePlacedTokens(v12Data, v12Scenes, []);
assert.deepEqual(ids, ['k1']);
assert.deepEqual(v12Data.toUpdate.Scene[0].tokens.map(t => t._id), ['k1', 'g1']);
assert.equal('level' in v12Data.toUpdate.Scene[0].tokens[1], false);

console.log(`PASS: re-import preserves GM-placed tokens (${totalKitTokens} kit tokens tracked across ${adventureJson.scenes.length} scenes).`);
