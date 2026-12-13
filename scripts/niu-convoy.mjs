const MOD = "gongruo-session0";
const FRAME_MS = 125;
const MARCH_SPEED = "marchSpeed";
const convoyMarches = new Map();
const reinforcementMarches = new Map();
const reinforcementResets = new Set();

export function registerMarchSettings() {
  game.settings.register(MOD, MARCH_SPEED, {
    name: "March speed (grid squares per second)",
    hint: "Applies to the S1 convoy and reinforcements the next time they march.",
    scope: "world",
    config: true,
    type: Number,
    range: {min: 0.1, max: 3, step: 0.025},
    default: 0.625,
  });
}

function roadPose({northX, eastY, radius}, distance) {
  const exitX = northX + radius;
  const curveY = eastY - radius;
  const arc = Math.PI * radius / 2;
  if (distance >= 0) return {x: exitX + distance, y: eastY, angle: 0};
  if (distance <= -arc) return {x: northX, y: curveY + distance + arc, angle: Math.PI / 2};
  const angle = -distance / radius;
  return {x: exitX - radius * Math.sin(angle), y: curveY + radius * Math.cos(angle), angle};
}

function waitFrame(signal, delay) {
  return new Promise(resolve => {
    const finish = () => {
      clearTimeout(timer);
      signal.removeEventListener("abort", finish);
      resolve();
    };
    const timer = setTimeout(finish, delay);
    signal.addEventListener("abort", finish, {once: true});
  });
}

function frame(scene, route, remaining) {
  const updates = [];
  for (const [anchorId, members] of Object.entries(route.groups)) {
    const anchor = members.find(member => member.id === anchorId);
    const pose = roadPose(route, anchor.x - route.northX - route.radius - remaining);
    const sin = Math.sin(pose.angle);
    const cos = Math.cos(pose.angle);
    for (const member of members) {
      const token = scene.tokens.get(member.id);
      const dx = member.x - anchor.x;
      const dy = member.y - route.eastY;
      const w = token.width * scene.grid.size;
      const h = token.height * scene.grid.size;
      const cx = pose.x + dx * cos - dy * sin;
      const cy = pose.y + dx * sin + dy * cos;
      const rotation = member.turn ? Math.round(pose.angle * 180 / Math.PI) : 0;
      const halfHeight = member.turn ? (w * sin + h * cos) / 2 : h / 2;
      const hidden = cy + halfHeight <= route.entryY;
      const x = Math.round(cx - w / 2);
      const y = Math.max(0, Math.round(cy - h / 2));
      if (token.x !== x || token.y !== y || token.hidden !== hidden || token.rotation !== rotation) {
        updates.push({_id: token.id, x, y, hidden, rotation});
      }
    }
  }
  return updates;
}

function towerIsStanding(scene) {
  const standing = scene.tiles.find(tile => tile.flags?.[MOD]?.niuTower === "standing");
  const fallen = scene.tiles.find(tile => tile.flags?.[MOD]?.niuTower === "fallen");
  return standing?.hidden === false && fallen?.hidden === true;
}

export async function startConvoy(scene) {
  if (!game.user.isGM || game.scenes.active?.id !== scene.id) return;
  const route = scene.flags?.[MOD]?.niuConvoy;
  if (!route) return;
  if (convoyMarches.has(scene.id)) return;
  if (!towerIsStanding(scene)) return ui.notifications.warn("Raise the gate-tower before starting the convoy.");
  const members = Object.values(route.groups).flat();
  if (members.some(({id}) => !scene.tokens.get(id))) return ui.notifications.warn("Some S1 convoy tokens are missing. Re-import the adventure to restore them.");
  const {northX, eastY, radius, entryY} = route;
  const start = Math.ceil(Math.max(...members.map(member => member.x)) - northX - radius
    + Math.PI * radius / 2 + eastY - radius - entryY + scene.grid.size);
  await runMarch(scene, convoyMarches, start, remaining => frame(scene, route, remaining),
    () => towerIsStanding(scene));
}

async function runMarch(scene, marches, start, getUpdates, canContinue = () => true) {
  const pixelsPerMs = game.settings.get(MOD, MARCH_SPEED) * scene.grid.size / 1000;
  const controller = new AbortController();
  const {signal} = controller;
  let startedAt = performance.now();
  let pausedAt = game.paused ? startedAt : null;
  const onPause = paused => {
    if (paused) pausedAt ??= performance.now();
    else if (pausedAt !== null) {
      startedAt += performance.now() - pausedAt;
      pausedAt = null;
    }
  };
  Hooks.on("pauseGame", onPause);
  const march = {controller};
  marches.set(scene.id, march);
  try {
    march.done = (async () => {
      for (;;) {
        if (signal.aborted || game.scenes.active?.id !== scene.id || !canContinue()) break;
        if (game.paused) {
          await waitFrame(signal, FRAME_MS);
          continue;
        }
        const frameStartedAt = performance.now();
        const remaining = Math.max(0, start - (frameStartedAt - startedAt) * pixelsPerMs);
        const updates = getUpdates(remaining);
        if (updates.length) await scene.updateEmbeddedDocuments("Token", updates, {animate: false});
        if (signal.aborted || remaining === 0) break;
        const delay = FRAME_MS - (performance.now() - frameStartedAt);
        if (delay > 0) await waitFrame(signal, delay);
      }
    })();
    await march.done;
  } finally {
    Hooks.off("pauseGame", onPause);
    marches.delete(scene.id);
  }
}

async function stopMarch(scene, marches) {
  const march = marches.get(scene.id);
  if (!march) return;
  march.controller.abort();
  await march.done;
}

export async function stopConvoy(scene) {
  await stopMarch(scene, convoyMarches);
}

function reinforcementFrame(scene, {entryX, riders}, remaining) {
  return riders.flatMap(({id, x, homeX, y}) => {
    const token = scene.tokens.get(id);
    if (!token) return [];
    const nextX = Math.min(homeX, x + Math.round(remaining));
    const hidden = nextX >= entryX;
    if (token.x === nextX && token.y === y && token.hidden === hidden) return [];
    return [{_id: id, x: nextX, y, hidden}];
  });
}

export async function startReinforcements(scene) {
  if (!game.user.isGM || game.scenes.active?.id !== scene.id) return;
  const route = scene.flags?.[MOD]?.niuReinforcements;
  if (!route || reinforcementMarches.has(scene.id) || reinforcementResets.has(scene.id)) return;
  const tokens = route.riders.map(({id}) => scene.tokens.get(id));
  if (tokens.some(token => !token)) return ui.notifications.warn("Some S1 reinforcements are missing. Re-import the adventure to restore them.");
  if (tokens.some(token => !token.hidden)) return ui.notifications.warn("Reset the gate-tower before replaying the reinforcements.");
  const start = route.entryX - Math.min(...route.riders.map(rider => rider.x));
  await runMarch(scene, reinforcementMarches, start, remaining => reinforcementFrame(scene, route, remaining));
}

export async function resetReinforcements(scene) {
  const route = scene.flags?.[MOD]?.niuReinforcements;
  if (!game.user.isGM || !route || reinforcementResets.has(scene.id)) return;
  reinforcementResets.add(scene.id);
  try {
    await stopMarch(scene, reinforcementMarches);
    const updates = reinforcementFrame(scene, route, Infinity);
    if (updates.length) await scene.updateEmbeddedDocuments("Token", updates, {animate: false});
  } finally {
    reinforcementResets.delete(scene.id);
  }
}
