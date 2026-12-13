const MOD = "gongruo-session0";
const FRAME_MS = 125;
const STEP = 10;
const marches = new Map();

function roadPose({northX, eastY, radius}, distance) {
  const exitX = northX + radius;
  const curveY = eastY - radius;
  const arc = Math.PI * radius / 2;
  if (distance >= 0) return {x: exitX + distance, y: eastY, angle: 0};
  if (distance <= -arc) return {x: northX, y: curveY + distance + arc, angle: Math.PI / 2};
  const angle = -distance / radius;
  return {x: exitX - radius * Math.sin(angle), y: curveY + radius * Math.cos(angle), angle};
}

function waitFrame(signal) {
  return new Promise(resolve => {
    const finish = () => {
      clearTimeout(timer);
      signal.removeEventListener("abort", finish);
      resolve();
    };
    const timer = setTimeout(finish, FRAME_MS);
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
  if (marches.has(scene.id)) return;
  if (!towerIsStanding(scene)) return ui.notifications.warn("Raise the gate-tower before starting the convoy.");
  const members = Object.values(route.groups).flat();
  if (members.some(({id}) => !scene.tokens.get(id))) return ui.notifications.warn("Some S1 convoy tokens are missing. Re-import the adventure to restore them.");
  const {northX, eastY, radius, entryY} = route;
  const start = Math.ceil(Math.max(...members.map(member => member.x)) - northX - radius
    + Math.PI * radius / 2 + eastY - radius - entryY + scene.grid.size);
  const controller = new AbortController();
  const {signal} = controller;
  const march = {controller};
  marches.set(scene.id, march);
  try {
    march.done = (async () => {
      for (let remaining = start; ; remaining = Math.max(0, remaining - STEP)) {
        if (signal.aborted || game.scenes.active?.id !== scene.id || !towerIsStanding(scene)) break;
        const updates = frame(scene, route, remaining);
        if (updates.length) await scene.updateEmbeddedDocuments("Token", updates, {animate: false});
        if (signal.aborted || remaining === 0) break;
        await waitFrame(signal);
      }
    })();
    await march.done;
  } finally {
    marches.delete(scene.id);
  }
}

export async function stopConvoy(scene) {
  const march = marches.get(scene.id);
  if (!march) return;
  march.controller.abort();
  await march.done;
}
