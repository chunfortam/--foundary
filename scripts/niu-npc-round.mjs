const MOD = "gongruo-session0";
const AUTO = "autoNpcTurns";
const RESOLVED = "resolvedNiuTurns";
const inFlight = new Map();
const levels = ["failure", "regular", "hard", "extreme", "critical"];
const entities = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"};
const esc = value => value.replace(/[&<>"']/g, char => entities[char]);

const hp = token => Number(token.actor?.system.attribs?.hp?.value);
const cocid = item => item?.flags?.CoC7?.cocidFlag?.id ?? "";
const isInvestigator = token => token.actor?.type === "character" || token.actor?.hasPlayerOwner;
const side = (scene, token) => scene.flags[MOD].niuCombatSides[token.actorId];
const eligibleScene = scene => Boolean(scene?.flags?.[MOD]?.niuCombatSides)
  && canvas.scene?.id === scene.id && game.scenes.active?.id === scene.id;
const alive = token => !token.hidden && hp(token) > 0 && !token.combatant?.isDefeated
  && !token.actor.statuses?.has(CONFIG.specialStatusEffects.DEFEATED)
  && !token.actor.hasConditionStatus?.("dead");

function weapons(actor) {
  return actor.items.filter(item => item.type === "weapon").flatMap(item => {
    const skill = actor.items.get(item.system.skill?.main?.id);
    const id = cocid(skill);
    const chance = Number(skill?.system.value);
    if (!(chance > 0) || !(id.startsWith("i.skill.fighting-") || id.startsWith("i.skill.firearms-")
      || skill.system.properties?.fighting || skill.system.properties?.firearm)) return [];
    return [{item, chance, ranged: item.system.properties.rngd, bow: id === "i.skill.firearms-bow"}];
  }).sort((a, b) => b.chance - a.chance);
}

function canAttack(scene, token) {
  return token && alive(token) && token.actor.type === "npc" && !isInvestigator(token)
    && ["mongol", "wanderer"].includes(side(scene, token)) && weapons(token.actor).length > 0;
}

function closestEnemy(scene, attacker) {
  const grid = canvas.grid;
  const center = token => token.object?.center ?? {
    x: token.x + token.width * grid.size / 2, y: token.y + token.height * grid.size / 2,
  };
  const opposition = side(scene, attacker) === "mongol" ? "wanderer" : "mongol";
  let closest;
  for (const token of scene.tokens) {
    if (side(scene, token) !== opposition || !alive(token)
      || (opposition === "mongol" && isInvestigator(token))) continue;
    const distance = grid.measurePath([center(attacker), center(token)]).distance;
    if (!closest || distance < closest.distance) closest = {token, distance};
  }
  return closest;
}

function inMeleeReach(attacker, target) {
  const {size} = canvas.grid;
  const gap = (axis, extent) => Math.max(0,
    (attacker[axis] - target[axis]) / size - target[extent],
    (target[axis] - attacker[axis]) / size - attacker[extent]
  );
  return Math.max(gap("x", "width"), gap("y", "height")) < 1 - 1e-6;
}

function damageFormula(actor, weapon) {
  const {properties, range} = weapon.item.system;
  const base = range.normal.damage;
  const db = String(actor.system.attribs.db?.value || 0);
  let bonus = "";
  if (properties.addb) bonus = db;
  else if (properties.ahdb) {
    bonus = db.replace(/([+-]?)(\d+)(?:d(\d+))?/gi, (_, sign, count, faces) => {
      const half = sign === "-" ? Math.ceil : Math.floor;
      return faces ? `${sign}${count}d${half(faces / 2)}` : `${sign}${half(count / 2)}`;
    });
  }
  return {base, formula: bonus ? `${base} + (${bonus})` : base};
}

const maxDamage = formula => new Roll(formula).evaluateSync({maximize: true}).total;

function bestMelee(actor, all) {
  return all.filter(weapon => !weapon.ranged).sort((a, b) =>
    b.chance - a.chance || maxDamage(damageFormula(actor, b).formula) - maxDamage(damageFormula(actor, a).formula)
  )[0];
}

async function chooseWeapon(actor, distance, adjacent) {
  const all = weapons(actor);
  const melee = bestMelee(actor, all);
  if (!adjacent || !melee) {
    for (const weapon of all.filter(w => w.ranged).sort((a, b) => Number(b.bow) - Number(a.bow))) {
      const range = weapon.item.system;
      const base = range.baseRange ? await range.baseRange() : Number(range.range.normal.value);
      const long = range.longRange ? await range.longRange() : 2 * base;
      const extreme = range.extremeRange ? await range.extremeRange() : 4 * base;
      const yards = canvas.grid.units === "ft" ? distance / 3 : distance;
      if (extreme > 0 && yards <= extreme) return {...weapon, difficulty: yards <= base ? 1 : yards <= long ? 2 : 3};
    }
  }
  if (melee && adjacent) return {...melee, difficulty: 1};
}

async function attackRoll(chance, rolls) {
  const roll = await new Roll("1d100").evaluate();
  rolls.push(roll);
  const value = roll.total;
  const level = value === 1 ? 4 : value <= Math.floor(chance / 5) ? 3
    : value <= Math.floor(chance / 2) ? 2 : value <= chance && value < 100 ? 1 : 0;
  const label = value === 100 || (chance < 50 && value >= 96) ? "fumble" : levels[level];
  return {level, text: `${value} vs ${chance}% (${label})`};
}

async function damage(source, target, weapon, level, rolls, apply) {
  const {base, formula} = damageFormula(source.actor, weapon);
  const extreme = level >= 3 && (weapon.difficulty !== 3 || level === 4);
  const finalFormula = !extreme ? formula : weapon.item.system.properties.impl || weapon.bow
    ? `${maxDamage(formula)} + (${base})` : String(maxDamage(formula));
  const roll = await new Roll(finalFormula).evaluate();
  rolls.push(roll);
  const raw = Math.max(0, roll.total);
  if (!apply) return {text: `Potential damage: ${raw} (${finalFormula}) before armour. Target: ${hp(target)} HP, unchanged.`};

  return {
    text: `Hit for ${raw} (${finalFormula}) before armour. Pending HP update for ${esc(target.name)} (${hp(target)} HP).`,
    apply: () => applyDamage(target, raw, finalFormula),
  };
}

async function applyDamage(target, raw, finalFormula) {
  const remainingBefore = hp(target);
  const dealt = await target.actor.dealDamage(raw);
  const remaining = hp(target);
  const defeated = remaining === 0;
  if (defeated) {
    await target.combatant?.update({defeated: true});
  }
  const major = dealt >= Math.ceil(target.actor.system.attribs.hp.max / 2);
  return `Damage: ${raw} (${finalFormula}), armour absorbed ${raw - dealt}; ${dealt} damage. ${remainingBefore} → ${remaining} HP.`
    + (defeated ? " Defeated." : "")
    + (major ? " Major wound (at least half maximum HP in one hit)." : defeated ? " No new major wound from this hit." : "");
}

async function resolveAttack(scene, attacker) {
  if (!eligibleScene(scene) || !canAttack(scene, attacker)) return;
  const enemy = closestEnemy(scene, attacker);
  if (!enemy) return;
  const {token: target, distance} = enemy;
  const weapon = await chooseWeapon(attacker.actor, distance, inMeleeReach(attacker, target));
  if (!eligibleScene(scene)) return;
  const whisper = ChatMessage.getWhisperRecipients("GM").map(user => user.id);
  if (!whisper.length) throw new Error("No GM recipients for S1 NPC turn");
  const speaker = ChatMessage.getSpeaker({scene, token: attacker});
  if (!weapon) {
    await ChatMessage.create({
      speaker, whisper,
      content: `<p>${esc(attacker.name)} closes in on ${esc(target.name)} — no attack (out of reach). Move the token manually.</p>`,
    });
    return;
  }
  const rolls = [];
  const attack = await attackRoll(weapon.chance, rolls);
  let outcome = `Miss. Target: ${hp(target)} HP.`;
  let hit;
  let prefix = "";
  let suffix = "";
  let defence = "No opposed defence against a ranged attack.";
  if (isInvestigator(target)) {
    defence = "Investigator defence is rolled at the table; Keeper applies any damage manually.";
    if (attack.level >= weapon.difficulty) hit = await damage(attacker, target, weapon, attack.level, rolls, false);
  } else if (weapon.ranged) {
    if (attack.level >= weapon.difficulty) hit = await damage(attacker, target, weapon, attack.level, rolls, true);
  } else {
    const counter = bestMelee(target.actor, weapons(target.actor));
    const dodge = Number(target.actor.items.find(item => cocid(item) === "i.skill.dodge")?.system.value) || 0;
    const dodgeChosen = dodge >= (counter?.chance ?? 0);
    const chance = dodgeChosen ? dodge : counter.chance;
    const defend = chance > 0 ? await attackRoll(chance, rolls) : {level: 0, text: "untrained"};
    defence = `${dodgeChosen ? "Dodge" : "Fight back"}: ${defend.text}.`;
    if (attack.level > 0 && (dodgeChosen ? attack.level > defend.level : attack.level >= defend.level)) {
      hit = await damage(attacker, target, weapon, attack.level, rolls, true);
    } else if (!dodgeChosen && defend.level > attack.level) {
      prefix = `Fight back hits ${esc(attacker.name)} with ${esc(counter.item.name)}. `;
      suffix = ` Target: ${hp(target)} HP.`;
      hit = await damage(target, attacker, {...counter, difficulty: 1}, defend.level, rolls, true);
    } else if (attack.level > 0) outcome = `Dodged. Target: ${hp(target)} HP.`;
  }
  const difficulty = weapon.difficulty > 1 ? `; needs ${levels[weapon.difficulty]} success` : "";
  const content = result => `<p><strong>${esc(attacker.name)} → ${esc(target.name)}</strong></p>`
    + `<p>${esc(weapon.item.name)}: ${attack.text}${difficulty}. ${defence}</p><p>${prefix}${result}${suffix}</p>`;
  const message = await ChatMessage.create({
    speaker, whisper, rolls,
    content: content(hit?.text ?? outcome),
  });
  if (message && hit?.apply) await message.update({content: content(await hit.apply())});
}

export async function npcRound(scene) {
  if (!game.user.isGM || !eligibleScene(scene)) return;
  if (game.combat?.started) return ui.notifications.warn("Use the Combat Tracker while combat is running in S1.");
  if (inFlight.has(scene.id)) return;
  const job = (async () => {
    for (const token of scene.tokens) await resolveAttack(scene, token);
  })();
  inFlight.set(scene.id, job);
  try {
    await job;
  } finally {
    if (inFlight.get(scene.id) === job) inFlight.delete(scene.id);
  }
}

export function registerNpcCombatSettings() {
  game.settings.register(MOD, AUTO, {
    name: "Auto-resolve NPC turns",
    hint: "In S1, reposition an eligible NPC during its turn; its attack rolls when you click Next Turn.",
    scope: "world", config: true, type: Boolean, default: true,
  });
}

export async function onCombatTurn(combat, changed, options) {
  if (!game.user.isGM || game.user.id !== game.users.activeGM?.id || !combat.active || !combat.started
    || options?.turnEvents === false || options?.direction !== 1 || !("turn" in changed || "round" in changed)
    || !game.settings.get(MOD, AUTO)) return;
  const {round, turn, previous, turns} = combat;
  if (!previous?.round || previous.turn == null || turn == null) return;
  const outgoing = turns[previous.turn];
  const combatant = previous.combatantId ? combat.combatants.get(previous.combatantId) : outgoing;
  if (combatant !== outgoing) return;
  const skip = candidate => combat.settings.skipDefeated && candidate.isDefeated;
  const next = turns.findIndex((candidate, index) => index > previous.turn && !skip(candidate));
  const first = turns.findIndex(candidate => !skip(candidate));
  const advanced = next !== -1 ? round === previous.round && turn === next
    : round === previous.round + 1 && turn === Math.max(0, first);
  if (!advanced) return;
  const scene = canvas.scene;
  const token = combatant?.token;
  if (!eligibleScene(scene) || token?.parent?.id !== scene.id || combatant.isDefeated
    || !canAttack(scene, token)) return;
  const outgoingRound = previous.round;
  const key = `${outgoingRound}.${combatant.id}`;
  const job = (inFlight.get(scene.id) ?? Promise.resolve()).catch(() => {}).then(async () => {
    if (!combat.active || !combat.started || !eligibleScene(scene) || !canAttack(scene, token) || combatant.isDefeated
      || combat.getFlag(MOD, RESOLVED)?.[outgoingRound]?.[combatant.id]) return;
    await combat.update({[`flags.${MOD}.${RESOLVED}.${key}`]: true});
    await resolveAttack(scene, token);
  });
  inFlight.set(scene.id, job);
  try {
    await job;
  } catch (error) {
    console.error("S1 NPC turn failed", error);
    ui.notifications.error("S1 NPC turn failed; see the console.");
  } finally {
    if (inFlight.get(scene.id) === job) inFlight.delete(scene.id);
  }
}
