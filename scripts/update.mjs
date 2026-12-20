// After `git pull`, re-import the adventure when the module version changed.
// The adventure ships as plain JSON (adventure.json) rather than a LevelDB pack: Foundry rewrites pack
// databases on every launch, which left pulled packs pointing at stale local files.
// Document IDs are stable, so the import updates existing world documents in place.
import {registerMarchSettings, startConvoy, stopConvoy, startReinforcements, resetReinforcements} from "./niu-convoy.mjs";
import {registerNpcCombatSettings, npcRound, onCombatTurn} from "./niu-npc-round.mjs";

const MOD = "gongruo-session0";
const HO4_ACTOR_ID = "eSQXsGFRLRPvcwGB";

export function preservePlacedTokens(importData, scenes, prevKitTokenIds = new Set()) {
  const prevIds = prevKitTokenIds instanceof Set ? prevKitTokenIds : new Set(prevKitTokenIds ?? []);
  const nextKitTokenIds = [];
  const seenKitIds = new Set();
  for (const list of [importData.toCreate?.Scene, importData.toUpdate?.Scene]) {
    for (const sceneData of list ?? []) {
      for (const token of sceneData.tokens ?? []) {
        if (token._id && !seenKitIds.has(token._id)) {
          seenKitIds.add(token._id);
          nextKitTokenIds.push(token._id);
        }
      }
    }
  }
  for (const sceneData of importData.toUpdate?.Scene ?? []) {
    const existing = scenes?.get(sceneData._id);
    if (!existing?.tokens) continue;
    const kitTokens = sceneData.tokens ?? [];
    const kitIds = new Set(kitTokens.map(t => t._id));
    const levelIds = sceneData.levels?.length ? new Set(sceneData.levels.map(l => l._id)) : null;
    const defaultLevel = sceneData.initialLevel ?? sceneData.levels?.[0]?._id;
    const kept = [];
    for (const token of existing.tokens) {
      const id = token.id ?? token._id;
      if (!id || kitIds.has(id) || prevIds.has(id)) continue;
      const data = typeof token.toObject === "function" ? token.toObject() : structuredClone(token);
      if (levelIds && data.level && !levelIds.has(data.level) && defaultLevel) data.level = defaultLevel;
      kept.push(data);
    }
    if (kept.length) {
      const keeperPlacedHo4 = kept.some(t => t.actorLink && t.actorId === HO4_ACTOR_ID);
      const incoming = keeperPlacedHo4 ? kitTokens.filter(t => !t.actorLink || t.actorId !== HO4_ACTOR_ID) : kitTokens;
      sceneData.tokens = [...incoming, ...kept];
    }
  }
  return nextKitTokenIds;
}

export async function reimport() {
  const res = await fetch(`modules/${MOD}/adventure.json?v=${game.modules.get(MOD).version}`, { cache: "no-store" });
  if (!res.ok) return ui.notifications.error(`${MOD}: adventure.json not found (${res.status})`);
  const Adventure = CONFIG.Adventure.documentClass;
  const adventure = new Adventure(await res.json());
  // Adventure#import also records compendium bookkeeping that needs a pack; this is the same workflow without it.
  const importData = await adventure.prepareImport({ importFields: [] });
  // Keep tokens the GM placed on kit scenes, while still updating or removing the kit's own tokens.
  const prevKitTokenIds = new Set(game.settings.get(MOD, "kitTokenIds") ?? []);
  const nextKitTokenIds = preservePlacedTokens(importData, game.scenes, prevKitTokenIds);
  // The import overwrites scenes; keep which town-map places the GM has revealed so far.
  const shown = new Map(placeTiles().map(t => [t.id, t.hidden]));
  await adventure.importContent(importData);
  const restore = placeTiles().filter(t => shown.has(t.id) && shown.get(t.id) !== t.hidden).map(t => ({ _id: t.id, hidden: shown.get(t.id) }));
  if (restore.length) await townScene().updateEmbeddedDocuments("Tile", restore);
  await ui.sidebar.render();
  await game.settings.set(MOD, "kitTokenIds", nextKitTokenIds);
  await game.settings.set(MOD, "importedVersion", game.modules.get(MOD).version);
  ui.notifications.info(`公若渡河: adventure re-imported (v${game.modules.get(MOD).version}).`);
}

// Open the GM journal page that runs the scene on screen, scrolled to its heading.
async function sceneJournal(scene = canvas.scene) {
  const f = scene?.flags?.[MOD];
  // The scene's own journal link (Scene config → Journal Notes) decides the page, so a link the GM changed is honoured;
  // the module flag only adds the heading, and only while the link still points at the page the heading is on.
  const entry = scene?.journal ?? game.journal.get(f?.journal);
  if (!entry) return ui.notifications.warn("公若渡河: this scene has no journal page linked.");
  if (!entry.testUserPermission(game.user, "OBSERVER")) return;
  const page = entry.pages.get(scene.journal ? scene.journalEntryPage : f?.page);
  const anchor = f?.heading && page?.id === f.page ? Object.values(page.toc ?? {}).find(h => h.text.includes(f.heading))?.slug : undefined;
  return entry.sheet.render(true, { pageId: page?.id, anchor });
}

// Town map (scene 7): every place label is a tile flagged with its place key. A hidden tile is invisible to players.
function townScene() { return game.scenes.find(s => s.tiles.some(t => t.flags?.[MOD]?.place)); }
function placeTiles() { return townScene()?.tiles.filter(t => t.flags?.[MOD]?.place) ?? []; }

// GM dialog: tick the places the players know about. Changes apply at once.
async function places() {
  if (!game.user.isGM) return;
  const scene = townScene();
  if (!scene) return ui.notifications.warn("公若渡河: town map scene not found; re-import the adventure.");
  const esc = foundry.utils.escapeHTML ?? (s => s);
  const groups = {};
  for (const t of placeTiles()) (groups[t.flags[MOD].group] ??= []).push(t);
  const rows = Object.entries(groups).map(([g, ts]) => `<h4 style="margin:8px 0 2px;border-bottom:1px solid #8884">${esc(g)}</h4>` + ts.map(t => {
    const f = t.flags[MOD];
    return `<label style="display:flex;gap:6px;align-items:baseline;padding:1px 0"><input type="checkbox" data-place="${t.id}" ${t.hidden ? "" : "checked"}>
      <span><b>${esc(f.name)}</b>${f.when ? `<br><small style="opacity:.75">${esc(f.when)}</small>` : ""}</span></label>`;
  }).join("")).join("");
  const content = `<p style="margin:0 0 4px">Ticked = players see the label. Unticked = only you see it, faded.<br>勾选＝玩家可见；未勾选＝仅主持人可见。</p>
    <p style="margin:0 0 4px"><button type="button" data-preset="start">Start of the 12th 一月十二日开局</button>
    <button type="button" data-preset="all">Show all 全部显示</button> <button type="button" data-preset="none">Hide all 全部隐藏</button></p>
    <div style="max-height:60vh;overflow-y:auto">${rows}</div>`;
  const set = updates => updates.length ? scene.updateEmbeddedDocuments("Tile", updates) : null;
  const wire = root => {
    root.querySelectorAll("input[data-place]").forEach(el => el.addEventListener("change", () => set([{ _id: el.dataset.place, hidden: !el.checked }])));
    root.querySelectorAll("button[data-preset]").forEach(b => b.addEventListener("click", async () => {
      const show = t => b.dataset.preset === "all" ? true : b.dataset.preset === "none" ? false : !!t.flags[MOD].start;
      await set(placeTiles().filter(t => t.hidden === show(t)).map(t => ({ _id: t.id, hidden: !show(t) })));
      for (const t of placeTiles()) { const el = root.querySelector(`input[data-place="${t.id}"]`); if (el) el.checked = !t.hidden; }
    }));
  };
  const title = "城图 Town map: places";
  const V2 = foundry.applications?.api?.DialogV2;
  if (V2) {
    const dlg = new V2({ window: { title }, position: { width: 420 }, content, buttons: [{ action: "close", label: "Close 关闭", default: true }] });
    await dlg.render({ force: true });
    wire(dlg.element);
  } else new Dialog({ title, content, buttons: { close: { label: "Close 关闭" } }, render: html => wire(html[0] ?? html) }, { width: 420 }).render(true);
}

async function confirm(title, content) {
  const V2 = foundry.applications?.api?.DialogV2;
  if (V2) return V2.confirm({ window: { title }, content, rejectClose: false, modal: true });
  return Dialog.confirm({ title, content });
}

if (typeof Hooks !== "undefined") {
  Hooks.on("updateCombat", onCombatTurn);
  Hooks.on("updateScene", async (_scene, changed, _options, userId) => {
    if (changed.active !== true || !game.user.isGM || game.user.id !== userId) return;
    const rescue = game.scenes.find(s => s.flags?.[MOD]?.niuBattleMusic);
    if (!rescue) return;
    const {playlist, sound} = rescue.flags[MOD].niuBattleMusic;
    const track = game.playlists.get(playlist)?.sounds.get(sound);
    if (track?.playing) await track.update({playing: false, pausedTime: null});
  });

  Hooks.once("init", () => {
    game.settings.register(MOD, "importedVersion", { scope: "world", config: false, type: String, default: "" });
    game.settings.register(MOD, "kitTokenIds", { scope: "world", config: false, type: Array, default: [] });
    registerMarchSettings();
    registerNpcCombatSettings();
    game.gongruo = { reimport, places, sceneJournal, startConvoy, stopConvoy, startReinforcements, resetReinforcements, npcRound };
  });

  Hooks.once("ready", async () => {
    if (!game.user.isGM) return;
    const current = game.modules.get(MOD).version;
    if (game.settings.get(MOD, "importedVersion") === current) return;
    const ok = await confirm(
      `公若渡河 Session 0 · v${current}`,
      `<p>模组已更新到 v${current}，是否重新导入冒险内容？<br>
       Module updated to v${current}. Re-import the adventure now?</p>
       <p style="font-size:0.9em">已导入的角色、场景、日志与播放列表会被原地更新（你对它们的修改会被覆盖，但你自行放置的指示物与城图地点勾选会保留）。<br>
       Imported actors, scenes, journals and playlists are updated in place (your edits to them are overwritten, but tokens you placed and town-map place ticks are kept).
       You can run it later with <code>game.gongruo.reimport()</code> in a script macro.</p>`
    );
    if (ok) await reimport();
    else if (ok === false) await game.settings.set(MOD, "importedVersion", current); // explicit "No" skips this version; closing the dialog asks again next launch
  });
}
