# 公若渡河 · Session 0 kit (Foundry VTT, CoC7)

Bilingual (中文 / English) Foundry VTT adventure module for the first session of the wuxia Call of Cthulhu scenario **公若渡河** by 江涔 (Dicecho / 魔都). For private use at your own table; the scenario text belongs to its author.

## Requirements 需求
- Foundry VTT v12–v14
- Call of Cthulhu 7th edition system **CoC7** (8.x) installed

## Install 安装
The repository is private, so install from git (Foundry's manifest-URL installer cannot reach it).

1. Clone into your Foundry user data folder; the folder name **must** be `gongruo-session0` (Foundry matches it against the module id):
   `git clone https://github.com/chunfortam/--foundary.git "<FoundryData>/Data/modules/gongruo-session0"`
   (Windows default: `%LOCALAPPDATA%\FoundryVTT\Data\modules\gongruo-session0`)
2. Restart Foundry, open your CoC7 world, enable **公若渡河 Session 0** in Manage Modules.
3. On the next load the module asks to import the adventure; click Yes. (Manual route: run `game.gongruo.reimport()` in a script macro or the F12 console.)
4. Give each of the three original players **Observer** permission on their own HO journal (right-click the journal → Configure Ownership). The Player Primer is already visible to all players.

## Update 更新
`git pull` in the module folder, then reload Foundry (F5). When the module version has changed, a dialog offers to re-import; document IDs are stable, so existing actors, scenes, journals and the playlist are **updated in place** (your edits to those documents are overwritten, though tokens you placed on scenes and your town-map place ticks are kept; copies you made under other names are untouched). To re-import at any time, run `game.gongruo.reimport()` in a script macro.

The adventure ships as plain `adventure.json` (no compendium database), so a pull always delivers the new content and the module folder never shows local modifications.

## Fourth investigator: Ling Xuchun 凌序春
In the Actors directory, find her in **Investigators**; if using a player login, give that player **Owner** permission on her actor. Her linked HO4 token is in every scene, including on the town map. She starts hidden when staged off-screen at the Temple and the Undying family's house, and on the title, idle and reference screens. Share **Letter from Ling Xuchun 凌序春** with the party. At the table, print pages 7–8 of `print/character-sheets.pdf`: one character sheet and one public in-world letter, no secret handout.

Ling uses the book's characteristics, Luck 65, and three of its five skill ratings (p. 53). The GM lowered Dodge from 70 to 60 and Swim from 60 to 40. Her rogue training and extra gear are invented for the fourth-player adaptation. In the GM's version, the investigators defeated Autumn 秋筠, ending the Green Rot 绿腐 and saving Ling Daiqiu 凌代秋. Ling has already given them the family needles 绣花针 and joins them to repay them for saving her brother. Keep the book's three prologues as written and introduce Ling in the current campaign scene.

## Contents 内容
- Actors: four pre-built investigators (the book's HO1 游侠 / HO2 商贾 / HO3 命官 and Ling Xuchun as HO4); NPCs for session 0 (Marshal Ashu, Duan Driftwood, General Niu, Captain Liu, Doctor Yue, Mongol soldiers and horsemen, the Jiang twins, Winding Stream, the boatman); creatures (Gla'aki's spine, Undying Servant).
- Title and idle scenes: scene 0 is the title page — the scenario's cover art (by the author, `assets/cover_zh.jpg`) re-lettered in English as "Crossing the Han" (`assets/cover.webp`); scene 0a is a looping ink-wash pagoda video (`assets/intro.webm`, our own render) for breaks. Both play the Banquet track. Scene 0c is a bilingual ink-wash regional map of the Han River with Fencewall 樊城 (north bank) and Southbright 襄阳 (south bank) (`assets/map_twin_cities.webp`), for the Primer and "where are we" questions.
- Portrait macros: four macros ("肖像 …" / "Portrait: Ling Xuchun"), in the Macro Directory. Drag them onto hotbar slots; one click opens the HO portrait full-screen for the GM and pushes it to every player (`ImagePopout.shareImage`). Players close it with the X.
- Journals: player pages are English-first with Chinese only on names/terms (`content.player()` strips the Chinese paragraphs and annotates first mentions). The Player Primer opens with "故事 The story so far" and "人物 Who's who" (portraits from `assets/portraits`); each original HO handout opens with "Who you are"; the GM runbook has a GM "Who's who" (secrets in red) and "The whole story & timeline".
- Campaign (Days 1–6): `build/campaign.py` builds the GM journal "主持人 · GM: Campaign (Days 1–6)" (sandbox rules, the five districts location by location, the Street Crossing rescue, the Temple, the assassination, the warship raid, the Watchtower finale, optional/personal events, endings, campaign NPC stats) and the player journal "规则卡与文书 · Rules cards & handouts" (the two set-piece rules cards the book shows to players, and every letter/page/poem as a handout). English-first with Chinese on names; condensed from pp. 16–56 of the scenario.
- Campaign scenes 7–17, plus 8a (the Pharmacy 药铺), R1 (East dock fishermen's huts, after 15) and R2 (the reeds, forcing the crossing, after 16) (`assets/maps/town, teahouse, pharmacy, theatre, temple, house, mourning, sickroom, gaol, dock, huts, pavilion, reeds, tower.webp`, all 1536×1024 / 64 px grid, our own renders): the labelled town map for the action rounds, then one battle map per set piece with PCs and NPC/monster tokens pre-placed (ambushers hidden). The huts add a generic Fisherman actor with explicitly GM-convenience civilian stats. New fisherman, He Bo and goddess portraits/round tokens accompany the riverbank maps; He Bo and the goddess are texture overrides for Gla'aki's dream lures, not separate actors.
- Back Street scenes B1–B3 add the Guildhall 会馆, burning house 失火民宅, and Seven Treasures jeweller 七宝行 (`assets/maps/guildhall, burning, treasures.webp`, all 1536×1024 / 64 px grid, our own renders), with the old woman, manager and assistant actors.
- Street Crossing scene S1 is General Niu’s 15 January rescue (book p.28); scene 6 remains the 12 January crossing. Niu occupies one of the middle cart’s three prisoner spaces. With S1 active, run **车队入场 Convoy rides in** to bring the whole convoy around the corner. **Collapse the gate-tower** halts it in place; to replay, run **Raise the gate-tower (reset)**, then **Convoy rides in** again. Skip the march macro to use the staged positions. Use a player login on the table TV so hidden tokens and tiles stay hidden.
- In active S1, the Keeper can run **援军到 Reinforcements arrive** to bring twelve Mongol horsemen in from the open east end to block the road ahead of the convoy. They do not arrive automatically, and the fallen tower still cuts off the north approach. **Raise the gate-tower (reset)** hides the riders and sends them back off-map.
- To slow down or speed up both marches, open **Game Settings → Configure Settings → 公若渡河 Session 0** and change **March speed (grid squares per second)**. The default is **0.625**, half the previous convoy speed. The new speed applies the next time either group starts moving.
- Foundry’s **Time Stop** freezes both marches. Unpause to resume from the same spot, or use **Raise the gate-tower (reset)** to cancel the march while paused.
- **Auto-resolve NPC turns** is on by default for combatants on S1, even when S1 is not active or on the Keeper’s canvas. Start combat in the **Combat Tracker**, reposition an NPC during its turn, then click **Next Turn**. It attacks the nearest visible opponent once per round; Mongols never attack other Mongols, even if token colours were changed. **General Toghan is played by hand**: he neither attacks automatically nor gets picked as an automatic target. The Keeper gets a whisper with the result or the reason an eligible NPC couldn’t attack. NPC damage is applied automatically; investigators roll physical defence dice and the Keeper applies their damage manually. Without a running combat, activate S1 and use **NPC回合 NPC round** once per round.
- Before playing S1, open **S2 · General Niu’s rescue: Planning map** in Scenes. It shows the party’s corner ambush, the gate-tower blocking the north approach behind the carts, and the getaway routes. S2’s Scene Notes cite the book and mark the corner placement as invented.
- Next to **F4 · The Wineshop**, open **F6 · Wineshop Rooftop Race 酒肆轻功赛** for the optional Lu Bluecliff (HO1) vs. Ling Xuchun (HO4) lightness contest. Both racers start at 1 and use the Autumn Chase movement and hazard rules. At the loading beam, choose the rooftop route, the safe market-lane detour, or the risky long leap. Right-click F6 and open **Scene Notes** for racing tricks and Keeper macros to reveal the next section, select individual stops or the shortcut, reveal all, or hide the fork and finish again. Use a player login on the table TV so unrevealed stops stay hidden.
- Front Street scenes F1–F4 add the book stalls, Wang Wu's Restaurant, the Lings' house and the hidden Wineshop (`assets/maps/stalls, wangwu, lings, wineshop.webp`, all 1536×1024 / 64 px grid, our own renders), with GM journal links and existing music tracks.
- People links: the journal "主持人 · GM: People 人物卡" has one page per NPC (the dossier blocks). Every NPC name in the GM journals is a link to that page; hovering shows one line on who they are. Names and aliases are in `campaign.ALIASES`; a bare "Fan", "Wang", "Ling" or "Song" is not linked because it is ambiguous. Player journals are not linked.
- Scene journals: every scene is linked to the GM journal page that runs it (`SCENE_PAGE` in `build/build.py`). The macro "本场景笔记 Open this scene's journal" (`game.gongruo.sceneJournal()`) opens that page at the right heading for the scene on screen; Foundry's own right-click → Scene Notes on a scene opens the same page at its top.
- Magistracy visits (M1–M3): Prefect Xu's mansion, the Academy, and its Library have separate table scenes with NPCs and links to the Magistracy quarter notes. The Academy and Library are still one stop on the town map.
- Town map places (scene 7): `assets/maps/town.webp` carries only the fixed labels (districts, gate, river). Each of the 24 visitable places is a label tile (`assets/maps/town_labels/`, positions and reveal notes in `build/town_labels.py`; run `python3 build/town_labels.py` after editing it, then `build/build.py`). The macro "城图 Town map: places" (`game.gongruo.places()`) lists them with tick boxes; an unticked place is hidden from players and faded for the GM. Five start hidden. A re-import keeps the GM's ticks.
- Town map reprisal (scene 7): after re-importing, activate Scene 7 for the table TV and run **城图 Town map: reprisal** from the Macro Directory (or drag it to the hotbar). **The reprisal** shows the painting with clear weather and plays **The Han Fog Rises: Stifled Breath**, an original cue. When the families' prayers strengthen the Lady of the Han, choose **The fog rises** to add Foundry's fog without restarting the music. **Normal map** restores the original map and music and clears the fog. None of the choices move investigator tokens or change place labels.
- `python3 build/print_campaign.py` → `print/campaign-gm-pack.pdf` (A4): the Days 1–6 GM journal, the two rules cards, every handout boxed for cutting out, and the GM who's who with portraits.
- Scenes (80 px grid = 1 inch on a 55" 4K table): the Victory Banquet, the North Gate, the Magistracy, Night Crossing of the Han River, the Coffin Shop, and the Street Crossing for the optional Day One extension (GM Runbook → 加时 Extended: Day One).
- Journals: Player Primer + Cheat Sheet + Glossary (players); HO1/HO2/HO3 handouts (private); Ling's public letter; GM Runbook with the three book intros and the Night Crossing, NPC quick reference, timeline and truth.
- Printables: `print/character-sheets.pdf` (three book sheets and three secrets, then Ling's sheet and letter) and `print/gm-pack.pdf` (GM checklist, agenda, scene beats with every roll, NPC card), both A4.

## Known gaps 已知缺口
- Money and gear (house rule; the book has no currency, prices or equipment lists): Credit Rating instead of coins, and period belongings on each pregen so the "keep three named possessions" choice on a failed Swim roll matters. The rule is in the player Rules Cheat Sheet, the GM sandbox page and the GM pack. Shared untrained skills are listed at their starting values.
- The scenario's 点穴 rules attachment is not in the published PDF; the cheat sheet contains a house rule to use until you get the attachment from the author's QQ group (1095875707).
- General Niu has no stats in the original; the sheet uses GM estimates.
- Portraits and round tokens for all 16 actors are AI-generated (OpenAI gpt-image) in a Chinese ink-wash style.
- Sound effects: playlist 音效 Sound effects — 斩 Slash (HO2 intro), 箭 Arrows (Night Crossing volley), 战 Battle (sword-on-sword loop for fights); mp3s from pixabay.com under the Pixabay Content License.
- Music: 19 bundled Kevin MacLeod tracks (incompetech.com), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). S1 starts silent; **Collapse the gate-tower** starts looping [吾往矣 (Wu Wang Yi)](https://www.youtube.com/watch?v=X1YEIbBTd28), and **Raise the gate-tower (reset)** stops it. Supply `assets/music/local/wu_wang_yi.ogg` in the module folder. The audio is not included; without it, S1 has no music. See [local audio setup](assets/music/local/README.md).
- Maps are AI-generated (OpenAI gpt-image) for this kit, 3072x2048, gridless art with the Foundry grid set per scene (128 px = 1.5 m; coffin shop 256 px). Nudge the grid in Scene Configuration if squares feel off.


## Rebuilding 重新生成
Edit `build/content.py` (text) or `build/build.py` (actors/scenes), then from the repo root:
```
python3 build/build.py
```
Requires Python 3 with Pillow. This regenerates `adventure.json` and `module.json`.

To repaint the rooftop race map and its reveal tiles with the Autumn Chase painter, run `python3 build/paint_wineshop_race.py` (DejaVu Serif, Liberation Sans and Noto Serif CJK). Add `--previews <directory>` to export the starting, all-stops, and side-by-side comparison PNGs.

To regenerate the labelled reprisal map from `assets/maps/town_the-reprisal_base.webp`, run `python3 build/paint_town_reprisal.py` (Pillow and Noto Serif CJK).

Printables: `python3 build/print_sheets.py` and `python3 build/print_gm.py` (need Chrome/Chromium and the Noto CJK fonts) regenerate `print/character-sheets.pdf` and `print/gm-pack.pdf`.
