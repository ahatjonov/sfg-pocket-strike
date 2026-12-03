const canvas = document.getElementById("gameCanvas");
const ctx = canvas.getContext("2d");
const miniCanvas = document.getElementById("minimap");
const miniCtx = miniCanvas.getContext("2d");

// Dust 2 (2x2) xaritasi: 22x22
// 1 = Qumtosh devor (Dust2), 2 = Yog'och quti (A-site), 3 = Yashil konteyner, 4 = Dubl eshiklar
const MAP = [
  [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
  [1,0,0,0,0,0,0,1,0,0,0,0,0,0,0,2,2,0,0,0,0,1],
  [1,0,0,0,0,0,0,1,0,0,0,0,0,0,0,2,0,0,0,0,0,1],
  [1,0,0,2,0,0,0,4,0,0,3,3,0,0,0,0,0,0,2,0,0,1],
  [1,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,0,0,2,0,0,1],
  [1,0,0,0,0,1,1,1,0,0,0,0,1,1,0,0,0,0,0,0,0,1],
  [1,1,4,1,1,1,0,0,0,0,2,0,0,1,0,0,3,0,0,0,0,1],
  [1,0,0,0,0,0,0,0,0,0,2,0,0,1,0,0,3,0,0,1,1,1],
  [1,0,0,0,0,0,0,1,1,4,1,1,0,0,0,0,0,0,0,0,0,1],
  [1,0,0,3,0,0,0,1,0,0,0,1,0,0,0,2,0,0,0,0,0,1],
  [1,0,0,3,0,0,0,1,0,0,0,1,0,0,0,0,0,0,1,4,1,1],
  [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,0,0,1],
  [1,0,0,0,2,2,0,0,0,1,1,0,0,0,3,0,0,0,1,0,0,1],
  [1,1,0,0,0,0,0,0,0,1,1,0,0,0,3,0,0,0,0,0,0,1],
  [1,0,0,0,0,0,1,1,4,1,1,1,0,0,0,0,0,0,0,0,0,1],
  [1,0,0,2,0,0,1,0,0,0,0,0,0,0,2,0,0,1,1,0,0,1],
  [1,0,0,0,0,0,1,0,0,0,0,0,0,0,2,0,0,1,0,0,0,1],
  [1,0,0,0,0,0,0,0,0,2,0,0,0,0,0,0,0,1,0,0,0,1],
  [1,0,0,0,0,0,0,0,0,0,0,0,1,4,1,0,0,0,0,0,0,1],
  [1,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,1],
  [1,0,0,0,0,0,0,0,0,0,0,0,1,0,0,0,0,0,0,0,0,1],
  [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
];

const SPAWNS = {
  SF: { x: 3.0, y: 2.5, angle: 0.4, radius: 4.2 },
  T:  { x: 18.5, y: 19.5, angle: -2.4, radius: 4.2 }
};

const WEAPONS = {
  knife:  { name: "Pichoq",  dmg: 55,  rate: 380,  range: 2.0, clip: 1,  reserve: 1,   auto: false, zoom: 1.0,  pellets: 1, spread: 0 },
  glock:  { name: "Glock-18",dmg: 26,  rate: 220,  range: 18,  clip: 20, reserve: 80,  auto: false, zoom: 1.35, pellets: 1, spread: 0.02 },
  usp:    { name: "USP-S",   dmg: 30,  rate: 240,  range: 19,  clip: 12, reserve: 48,  auto: false, zoom: 1.35, pellets: 1, spread: 0.015 },
  deagle: { name: "Deagle",  dmg: 52,  rate: 340,  range: 21,  clip: 7,  reserve: 35,  auto: false, zoom: 1.45, pellets: 1, spread: 0.015 },
  mp5:    { name: "MP5",     dmg: 23,  rate: 105,  range: 17,  clip: 30, reserve: 90,  auto: true,  zoom: 1.5,  pellets: 1, spread: 0.03 },
  p90:    { name: "P90",     dmg: 21,  rate: 85,   range: 16,  clip: 50, reserve: 100, auto: true,  zoom: 1.45, pellets: 1, spread: 0.04 },
  m3:     { name: "M3 Shot", dmg: 19,  rate: 750,  range: 11,  clip: 8,  reserve: 32,  auto: false, zoom: 1.25, pellets: 6, spread: 0.11 },
  ak47:   { name: "AK-47",   dmg: 36,  rate: 130,  range: 24,  clip: 30, reserve: 90,  auto: true,  zoom: 1.65, pellets: 1, spread: 0.025 },
  m4a1:   { name: "M4A1",    dmg: 33,  rate: 115,  range: 24,  clip: 30, reserve: 90,  auto: true,  zoom: 1.7,  pellets: 1, spread: 0.02 },
  awp:    { name: "AWP",     dmg: 115, rate: 1150, range: 32,  clip: 5,  reserve: 20,  auto: false, zoom: 3.4,  pellets: 1, spread: 0.002 }
};

let ws = null;
let myId = "local_" + Math.floor(Math.random() * 9999);
let gameStarted = false;
let audioCtx = null;

// Sozlamalar
const settings = {
  volume: 0.8,
  sens: 1.0,
  scale: 1.0
};

const player = {
  name: "O'yinchi",
  team: "SF",
  x: 3.0, y: 2.5, angle: 0.4,
  z: 0, vz: 0, grounded: true, crouching: false,
  hp: 100, armor: 0, helmet: false, money: 800,
  inventory: ["knife", "usp"],
  currentIdx: 1,
  ammo: {},
  grenades: [], // "he", "flash", "smoke"
  lastShot: 0,
  recoil: 0,
  reloadAnim: 0,
  scoped: false,
  walkPhase: 0,
  stepTimer: 0
};

function resetAllAmmo() {
  for (const [k, w] of Object.entries(WEAPONS)) {
    player.ammo[k] = [w.clip, w.reserve];
  }
}
resetAllAmmo();

const scores = { SF: 0, T: 0 };
const remotePlayers = {};
let bots = [];
let activeGrenades = []; // Uchayotgan granatalar
let smokeClouds = [];    // Tutun bulutlari
let sparks = [];         // O'q uchqunlari
let hitmarkerTimer = 0;
let hitmarkerHead = false;
let flashBlindAlpha = 0;

let buyTimeLeft = 30;
let roundEnding = false;
const textures = {};

// Dust 2 teksturalari
function generateTextures() {
  const makeTex = (drawFn) => {
    const c = document.createElement("canvas");
    c.width = 64; c.height = 64;
    drawFn(c.getContext("2d"));
    return c;
  };

  // 1: Dust 2 qumtosh devor
  textures[1] = makeTex((g) => {
    g.fillStyle = "#c9a66b"; g.fillRect(0, 0, 64, 64);
    g.fillStyle = "#b58e52";
    for (let y = 0; y < 64; y += 16) {
      g.fillRect(0, y, 64, 2);
      const off = (y / 16) % 2 === 0 ? 0 : 16;
      for (let x = off; x < 64; x += 32) g.fillRect(x, y, 2, 16);
    }
    g.fillStyle = "rgba(92, 64, 28, 0.25)";
    g.fillRect(0, 52, 64, 12);
  });

  // 2: Yog'och quti (A-site)
  textures[2] = makeTex((g) => {
    g.fillStyle = "#a4713b"; g.fillRect(0, 0, 64, 64);
    g.strokeStyle = "#5c3a18"; g.lineWidth = 5;
    g.strokeRect(2, 2, 60, 60);
    g.beginPath(); g.moveTo(0, 0); g.lineTo(64, 64); g.moveTo(64, 0); g.lineTo(0, 64); g.stroke();
  });

  // 3: Yashil harbiy konteyner
  textures[3] = makeTex((g) => {
    g.fillStyle = "#365314"; g.fillRect(0, 0, 64, 64);
    g.fillStyle = "#1a2e05";
    for (let x = 4; x < 64; x += 8) g.fillRect(x, 0, 3, 64);
  });

  // 4: Dust 2 yog'och darvoza (Double Doors)
  textures[4] = makeTex((g) => {
    g.fillStyle = "#6b4423"; g.fillRect(0, 0, 64, 64);
    g.fillStyle = "#3f2611";
    g.fillRect(30, 0, 4, 64);
    g.fillRect(0, 14, 64, 4);
    g.fillRect(0, 46, 64, 4);
  });
}

// Ovoz sintezatori (Volume sozlamasi bilan)
function playSound(type) {
  if (settings.volume <= 0.01) return;
  if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  if (audioCtx.state === "suspended") audioCtx.resume();

  const vol = settings.volume;
  const now = audioCtx.currentTime;
  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();

  if (type === "shoot") {
    osc.type = "sawtooth";
    osc.frequency.setValueAtTime(185, now);
    osc.frequency.exponentialRampToValueAtTime(35, now + 0.14);
    gain.gain.setValueAtTime(0.32 * vol, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.start(now); osc.stop(now + 0.15);
  } else if (type === "awp") {
    osc.type = "sawtooth";
    osc.frequency.setValueAtTime(140, now);
    osc.frequency.exponentialRampToValueAtTime(24, now + 0.35);
    gain.gain.setValueAtTime(0.45 * vol, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.36);
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.start(now); osc.stop(now + 0.36);
  } else if (type === "reload") {
    osc.type = "triangle";
    osc.frequency.setValueAtTime(480, now);
    osc.frequency.setValueAtTime(780, now + 0.12);
    gain.gain.setValueAtTime(0.18 * vol, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.24);
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.start(now); osc.stop(now + 0.24);
  } else if (type === "headshot") {
    osc.type = "sine";
    osc.frequency.setValueAtTime(1350, now);
    osc.frequency.exponentialRampToValueAtTime(620, now + 0.14);
    gain.gain.setValueAtTime(0.35 * vol, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.start(now); osc.stop(now + 0.15);
  } else if (type === "hit") {
    osc.type = "sine";
    osc.frequency.setValueAtTime(880, now);
    gain.gain.setValueAtTime(0.2 * vol, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.08);
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.start(now); osc.stop(now + 0.08);
  } else if (type === "explode") {
    osc.type = "square";
    osc.frequency.setValueAtTime(95, now);
    osc.frequency.exponentialRampToValueAtTime(18, now + 0.55);
    gain.gain.setValueAtTime(0.5 * vol, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.58);
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.start(now); osc.stop(now + 0.58);
  } else if (type === "flash") {
    osc.type = "sine";
    osc.frequency.setValueAtTime(2600, now);
    gain.gain.setValueAtTime(0.28 * vol, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 1.8);
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.start(now); osc.stop(now + 1.8);
  } else if (type === "step") {
    osc.type = "triangle";
    osc.frequency.setValueAtTime(110, now);
    gain.gain.setValueAtTime(0.07 * vol, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.05);
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.start(now); osc.stop(now + 0.05);
  }
}

// LAN WebSocket ulanishi
function initNetwork() {
  const statusEl = document.getElementById("netStatus");
  try {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    ws = new WebSocket(`${proto}://${location.host}/ws`);
    ws.onopen = () => { statusEl.textContent = "✅ LAN Serverga ulandi! Do'stlar tayyor."; };
    ws.onclose = () => { statusEl.textContent = "⚠️ Offline rejim (Botlar bilan o'yin)"; };
    ws.onerror = () => { statusEl.textContent = "⚠️ Offline rejim (Botlar bilan o'yin)"; };
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.type === "welcome") {
        myId = msg.id;
        (msg.players || []).forEach(p => { if (p.id !== myId) remotePlayers[p.id] = p; });
      } else if (msg.type === "state" && msg.id !== myId) {
        remotePlayers[msg.id] = msg;
      } else if (msg.type === "leave") {
        delete remotePlayers[msg.id];
      } else if (msg.type === "hit" && msg.targetId === myId) {
        takeDamage(msg.damage, msg.attackerName, msg.attackerTeam, msg.headshot);
      } else if (msg.type === "kill") {
        addKillFeed(msg.killer, msg.victim, msg.team, msg.headshot);
      } else if (msg.type === "grenade") {
        spawnGrenadeEntity(msg.gType, msg.x, msg.y, msg.vx, msg.vy, msg.ownerTeam, msg.ownerName, false);
      } else if (msg.type === "round_win") {
        handleRoundWin(msg.winner, false);
      }
    };
  } catch (e) {
    statusEl.textContent = "⚠️ Offline rejim";
  }
}

function sendNet(obj) {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(obj));
  }
}

function getSpawnPoint(team) {
  const base = SPAWNS[team];
  for (let i = 0; i < 12; i++) {
    const rx = base.x + (Math.random() - 0.5) * 2.6;
    const ry = base.y + (Math.random() - 0.5) * 2.6;
    if (!isWall(rx, ry)) return { x: rx, y: ry, angle: base.angle };
  }
  return { x: base.x, y: base.y, angle: base.angle };
}

function isInBuyZone() {
  const base = SPAWNS[player.team];
  return Math.hypot(player.x - base.x, player.y - base.y) <= base.radius;
}

function spawnBots(perTeam) {
  bots = [];
  const namesSF = ["Alpha", "Bravo", "Ghost", "Viper"];
  const namesT  = ["Cobra", "Shadow", "Raptor", "Titan"];
  for (let i = 0; i < perTeam; i++) {
    const s1 = getSpawnPoint("SF");
    bots.push({
      id: "bot_sf_" + i, name: namesSF[i % 4] + " (Bot)", team: "SF",
      x: s1.x, y: s1.y, angle: s1.angle, hp: 100, cooldown: 0, walkPhase: Math.random() * 6
    });
    const s2 = getSpawnPoint("T");
    bots.push({
      id: "bot_t_" + i, name: namesT[i % 4] + " (Bot)", team: "T",
      x: s2.x, y: s2.y, angle: s2.angle, hp: 100, cooldown: 0, walkPhase: Math.random() * 6
    });
  }
}

function startGame(team) {
  const inputName = document.getElementById("playerName").value.trim();
  player.name = inputName || (team === "SF" ? "Soldier" : "Fighter");
  player.team = team;
  player.money = 800;
  player.inventory = ["knife", team === "SF" ? "usp" : "glock"];
  player.currentIdx = 1;
  player.grenades = [];
  player.armor = 0;
  player.helmet = false;
  resetAllAmmo();

  const botNum = parseInt(document.getElementById("botCount").value, 10);
  spawnBots(botNum);
  resetRoundPositions();

  document.getElementById("lobby").style.display = "none";
  document.getElementById("hud").style.display = "block";
  document.getElementById("touchZone").style.display = "block";
  gameStarted = true;
  loadButtonLayout();
  resizeCanvas();
  updateHUD();
  requestAnimationFrame(gameLoop);
}

function resetRoundPositions() {
  const sp = getSpawnPoint(player.team);
  player.x = sp.x; player.y = sp.y; player.angle = sp.angle;
  player.z = 0; player.vz = 0; player.crouching = false; player.scoped = false;
  player.hp = 100;
  buyTimeLeft = 30;
  roundEnding = false;
  activeGrenades = [];
  smokeClouds = [];

  for (const b of bots) {
    const bsp = getSpawnPoint(b.team);
    b.x = bsp.x; b.y = bsp.y; b.angle = bsp.angle; b.hp = 100;
  }
  updateHUD();
}

function checkRoundEnd() {
  if (roundEnding) return;
  const aliveSF = (player.team === "SF" && player.hp > 0 ? 1 : 0)
    + bots.filter(b => b.team === "SF" && b.hp > 0).length
    + Object.values(remotePlayers).filter(p => p.team === "SF" && p.hp > 0).length;

  const aliveT = (player.team === "T" && player.hp > 0 ? 1 : 0)
    + bots.filter(b => b.team === "T" && b.hp > 0).length
    + Object.values(remotePlayers).filter(p => p.team === "T" && p.hp > 0).length;

  const totalSF = (player.team === "SF" ? 1 : 0) + bots.filter(b => b.team === "SF").length + Object.values(remotePlayers).filter(p => p.team === "SF").length;
  const totalT  = (player.team === "T" ? 1 : 0) + bots.filter(b => b.team === "T").length + Object.values(remotePlayers).filter(p => p.team === "T").length;

  if (totalSF > 0 && totalT > 0) {
    if (aliveT === 0) handleRoundWin("SF", true);
    else if (aliveSF === 0) handleRoundWin("T", true);
  }
}

function handleRoundWin(winnerTeam, broadcastFlag) {
  if (roundEnding) return;
  roundEnding = true;
  if (winnerTeam === "SF") scores.SF++; else scores.T++;
  if (broadcastFlag) sendNet({ type: "round_win", winner: winnerTeam });

  player.money += (player.team === winnerTeam) ? 1500 : 800;
  updateHUD();

  const banner = document.getElementById("roundBanner");
  banner.style.display = "block";
  banner.style.borderColor = winnerTeam === "SF" ? "#60a5fa" : "#f87171";
  banner.textContent = winnerTeam === "SF"
    ? "🛡️ SPECIAL FORCES G'ALABA QOZONDI!"
    : "🔥 TERRORISTS G'ALABA QOZONDI!";

  setTimeout(() => {
    banner.style.display = "none";
    resetRoundPositions();
  }, 3200);
}

function resizeCanvas() {
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
}
window.addEventListener("resize", resizeCanvas);

// Boshqaruv va klaviatura
const keys = {};
let joyVec = { x: 0, y: 0 };
let firing = false;

window.addEventListener("keydown", (e) => {
  keys[e.code] = true;
  if (e.code === "KeyR") reloadWeapon();
  if (e.code === "KeyB") toggleBuyMenu();
  if (e.code === "KeyG") throwGrenade();
  if (e.code === "Space") doJump();
  if (e.code === "KeyC" || e.code === "ControlLeft") toggleCrouch();
  if (e.code === "Digit1") switchWeapon(0);
  if (e.code === "Digit2") switchWeapon(1);
  if (e.code === "Digit3" && player.inventory[2]) switchWeapon(2);
});
window.addEventListener("keyup", (e) => { keys[e.code] = false; });

canvas.addEventListener("click", () => {
  if (gameStarted && !layoutEditMode && document.pointerLockElement !== canvas && !("ontouchstart" in window)) {
    canvas.requestPointerLock?.();
  }
});
window.addEventListener("mousemove", (e) => {
  if (document.pointerLockElement === canvas) {
    const w = WEAPONS[player.inventory[player.currentIdx]];
    const zoomFactor = player.scoped ? (1 / w.zoom) : 1;
    player.angle += e.movementX * 0.0026 * settings.sens * zoomFactor;
  }
});
window.addEventListener("mousedown", (e) => {
  if (document.pointerLockElement === canvas) {
    if (e.button === 0) firing = true;
    if (e.button === 2) toggleScope();
  }
});
window.addEventListener("mouseup", (e) => { if (e.button === 0) firing = false; });
window.addEventListener("contextmenu", (e) => e.preventDefault());

// Joystik
const joyBase = document.getElementById("joyBase");
const joyStick = document.getElementById("joyStick");
let joyTouchId = null;

joyBase.addEventListener("touchstart", (e) => {
  if (layoutEditMode) return;
  e.preventDefault();
  const t = e.changedTouches[0];
  joyTouchId = t.identifier;
  updateJoystick(t);
});
joyBase.addEventListener("touchmove", (e) => {
  if (layoutEditMode) return;
  e.preventDefault();
  for (const t of e.changedTouches) {
    if (t.identifier === joyTouchId) updateJoystick(t);
  }
});
const resetJoy = (e) => {
  for (const t of e.changedTouches) {
    if (t.identifier === joyTouchId) {
      joyTouchId = null;
      joyVec = { x: 0, y: 0 };
      joyStick.style.transform = "translate(0px, 0px)";
    }
  }
};
joyBase.addEventListener("touchend", resetJoy);
joyBase.addEventListener("touchcancel", resetJoy);

function updateJoystick(t) {
  const rect = joyBase.getBoundingClientRect();
  const cx = rect.left + rect.width / 2;
  const cy = rect.top + rect.height / 2;
  let dx = t.clientX - cx;
  let dy = t.clientY - cy;
  const dist = Math.hypot(dx, dy);
  const maxR = 36;
  if (dist > maxR) { dx = (dx / dist) * maxR; dy = (dy / dist) * maxR; }
  joyStick.style.transform = `translate(${dx}px, ${dy}px)`;
  joyVec = { x: dx / maxR, y: dy / maxR };
}

// Ekranni surib burilish
let lookTouchId = null, lastLookX = 0;
canvas.addEventListener("touchstart", (e) => {
  if (layoutEditMode) return;
  for (const t of e.changedTouches) {
    if (lookTouchId === null) { lookTouchId = t.identifier; lastLookX = t.clientX; }
  }
});
canvas.addEventListener("touchmove", (e) => {
  if (layoutEditMode) return;
  for (const t of e.changedTouches) {
    if (t.identifier === lookTouchId) {
      const dx = t.clientX - lastLookX;
      lastLookX = t.clientX;
      const w = WEAPONS[player.inventory[player.currentIdx]];
      const zoomFactor = player.scoped ? (1 / w.zoom) : 1;
      player.angle += dx * 0.0052 * settings.sens * zoomFactor;
    }
  }
});
canvas.addEventListener("touchend", (e) => {
  for (const t of e.changedTouches) { if (t.identifier === lookTouchId) lookTouchId = null; }
});

// Mobil tugmalar hodisalari
document.getElementById("btnFire").addEventListener("touchstart", (e) => {
  if (layoutEditMode) return;
  e.preventDefault(); firing = true;
});
document.getElementById("btnFire").addEventListener("touchend", () => { firing = false; });
document.getElementById("btnReload").addEventListener("click", () => { if (!layoutEditMode) reloadWeapon(); });
document.getElementById("btnScope").addEventListener("click", () => { if (!layoutEditMode) toggleScope(); });
document.getElementById("btnJump").addEventListener("click", () => { if (!layoutEditMode) doJump(); });
document.getElementById("btnCrouch").addEventListener("click", () => { if (!layoutEditMode) toggleCrouch(); });
document.getElementById("btnGrenade").addEventListener("click", () => { if (!layoutEditMode) throwGrenade(); });
document.getElementById("btnBuy").addEventListener("click", () => { if (!layoutEditMode) toggleBuyMenu(); });
document.getElementById("btnSwitch").addEventListener("click", () => {
  if (!layoutEditMode) switchWeapon((player.currentIdx + 1) % player.inventory.length);
});

function doJump() {
  if (player.grounded && player.hp > 0) {
    player.vz = 3.2;
    player.grounded = false;
    player.crouching = false;
  }
}

function toggleCrouch() {
  if (player.grounded) {
    player.crouching = !player.crouching;
  }
}

function switchWeapon(idx) {
  if (idx >= 0 && idx < player.inventory.length) {
    player.currentIdx = idx;
    player.scoped = false;
    updateHUD();
  }
}

function toggleScope() {
  const wKey = player.inventory[player.currentIdx];
  if (wKey === "knife") { player.scoped = false; return; }
  player.scoped = !player.scoped;
}

// Bozorlik (Faqat bazada va 30 soniya ichida)
function canBuyNow() {
  if (buyTimeLeft <= 0) return { ok: false, msg: "⏳ 30 soniyalik bozorlik vaqti tugadi!" };
  if (!isInBuyZone()) return { ok: false, msg: "📍 Bozorlik qilish uchun o'z bazangizga (uyingizga) qayting!" };
  return { ok: true, msg: `✅ Bazadasiz — bozorlik ochiq (${Math.ceil(buyTimeLeft)}s)` };
}

function toggleBuyMenu(force) {
  const el = document.getElementById("buyMenu");
  const show = force !== undefined ? force : el.style.display !== "flex";
  if (show) {
    const check = canBuyNow();
    const st = document.getElementById("buyStatusText");
    st.textContent = check.msg;
    st.style.color = check.ok ? "#4ade80" : "#f87171";
    document.getElementById("buyWallet").textContent = player.money;
  }
  el.style.display = show ? "flex" : "none";
  if (show && document.pointerLockElement) document.exitPointerLock?.();
}

function buyWeapon(wKey) {
  const check = canBuyNow();
  if (!check.ok) { alert(check.msg); return; }
  const w = WEAPONS[wKey];
  const prices = { glock: 200, deagle: 650, mp5: 1500, p90: 2350, m3: 1700, ak47: 2700, m4a1: 3100, awp: 4750 };
  const price = prices[wKey] || 500;
  if (player.money < price) { alert("Mablag' yetarli emas!"); return; }

  player.money -= price;
  const isPistol = (wKey === "glock" || wKey === "deagle" || wKey === "usp");
  if (isPistol) {
    player.inventory[1] = wKey;
    player.currentIdx = 1;
  } else {
    player.inventory[2] = wKey;
    player.currentIdx = 2;
  }
  player.ammo[wKey] = [w.clip, w.reserve];
  player.scoped = false;
  playSound("reload");
  updateHUD();
  toggleBuyMenu(false);
}

function buyGear(type) {
  const check = canBuyNow();
  if (!check.ok) { alert(check.msg); return; }
  const cost = type === "helmet" ? 1000 : 650;
  if (player.money < cost) { alert("Mablag' yetarli emas!"); return; }
  player.money -= cost;
  player.armor = 100;
  if (type === "helmet") player.helmet = true;
  playSound("reload");
  updateHUD();
  document.getElementById("buyWallet").textContent = player.money;
}

function buyGrenade(gType) {
  const check = canBuyNow();
  if (!check.ok) { alert(check.msg); return; }
  const costs = { he: 300, flash: 200, smoke: 300 };
  const cost = costs[gType];
  if (player.money < cost) { alert("Mablag' yetarli emas!"); return; }
  if (player.grenades.length >= 3) { alert("Eng ko'pi 3 ta granata olish mumkin!"); return; }
  player.money -= cost;
  player.grenades.push(gType);
  playSound("reload");
  updateHUD();
  document.getElementById("buyWallet").textContent = player.money;
}

function throwGrenade() {
  if (player.hp <= 0 || player.grenades.length === 0) return;
  const gType = player.grenades.shift();
  updateHUD();
  const speed = 7.5;
  const vx = Math.cos(player.angle) * speed;
  const vy = Math.sin(player.angle) * speed;
  spawnGrenadeEntity(gType, player.x + Math.cos(player.angle) * 0.4, player.y + Math.sin(player.angle) * 0.4, vx, vy, player.team, player.name, true);
  sendNet({ type: "grenade", gType, x: player.x, y: player.y, vx, vy, ownerTeam: player.team, ownerName: player.name });
}

function spawnGrenadeEntity(gType, x, y, vx, vy, ownerTeam, ownerName, isMine) {
  activeGrenades.push({ gType, x, y, vx, vy, timer: 1.8, ownerTeam, ownerName, isMine });
}

function reloadWeapon() {
  const wKey = player.inventory[player.currentIdx];
  const w = WEAPONS[wKey];
  if (wKey === "knife") return;
  const [cur, res] = player.ammo[wKey];
  if (cur < w.clip && res > 0) {
    const take = Math.min(w.clip - cur, res);
    player.ammo[wKey] = [cur + take, res - take];
    player.reloadAnim = 1.0;
    player.scoped = false;
    playSound("reload");
    updateHUD();
  }
}

function shoot() {
  const now = performance.now();
  const wKey = player.inventory[player.currentIdx];
  const w = WEAPONS[wKey];
  if (now - player.lastShot < w.rate) return;

  if (wKey !== "knife") {
    if (player.ammo[wKey][0] <= 0) { reloadWeapon(); return; }
    player.ammo[wKey][0]--;
  }

  player.lastShot = now;
  player.recoil = wKey === "awp" ? 22 : 12;
  playSound(wKey === "awp" ? "awp" : "shoot");
  updateHUD();
  if (!w.auto) firing = false;

  const targets = [
    ...bots.filter(b => b.hp > 0 && b.team !== player.team).map(b => ({ ...b, isBot: true })),
    ...Object.values(remotePlayers).filter(p => p.hp > 0 && p.team !== player.team).map(p => ({ ...p, isBot: false }))
  ];

  // Har bir o'q yoki sochma (Shotgun) uchun tekshirish
  for (let p = 0; p < w.pellets; p++) {
    const spreadAng = player.angle + (Math.random() - 0.5) * w.spread * (player.crouching ? 0.6 : 1);

    // Devorga uchqun qo'shish
    let wDist = 0;
    while (wDist < w.range) {
      wDist += 0.2;
      const wx = player.x + Math.cos(spreadAng) * wDist;
      const wy = player.y + Math.sin(spreadAng) * wDist;
      if (isWall(wx, wy)) {
        sparks.push({ x: wx - Math.cos(spreadAng) * 0.15, y: wy - Math.sin(spreadAng) * 0.15, life: 0.25 });
        break;
      }
    }

    let bestTarget = null;
    let bestDist = w.range;

    for (const t of targets) {
      const dx = t.x - player.x;
      const dy = t.y - player.y;
      const dist = Math.hypot(dx, dy);
      if (dist > bestDist) continue;

      let diffAngle = Math.atan2(dy, dx) - spreadAng;
      while (diffAngle > Math.PI) diffAngle -= Math.PI * 2;
      while (diffAngle < -Math.PI) diffAngle += Math.PI * 2;

      const hitCone = Math.atan2(0.36, dist);
      if (Math.abs(diffAngle) <= hitCone && hasLineOfSight(player.x, player.y, t.x, t.y)) {
        bestDist = dist;
        bestTarget = t;
      }
    }

    if (bestTarget) {
      // Nishon markazga juda yaqin bo'lsa Headshot
      const dx = bestTarget.x - player.x;
      const dy = bestTarget.y - player.y;
      const dist = Math.hypot(dx, dy);
      let diff = Math.abs(Math.atan2(dy, dx) - spreadAng);
      if (diff > Math.PI) diff = Math.PI * 2 - diff;
      const isHeadshot = (wKey !== "knife" && diff < Math.atan2(0.11, dist));
      const finalDmg = Math.round(w.dmg * (isHeadshot ? 2.4 : 1));

      hitmarkerTimer = 0.22;
      hitmarkerHead = isHeadshot;
      playSound(isHeadshot ? "headshot" : "hit");

      if (bestTarget.isBot) {
        const bot = bots.find(b => b.id === bestTarget.id);
        if (bot && bot.hp > 0) {
          bot.hp -= finalDmg;
          if (bot.hp <= 0) {
            onEnemyKilled(bot.name, isHeadshot);
            checkRoundEnd();
          }
        }
      } else {
        sendNet({ type: "hit", targetId: bestTarget.id, damage: finalDmg, attackerName: player.name, attackerTeam: player.team, headshot: isHeadshot });
        if (bestTarget.hp - finalDmg <= 0) {
          onEnemyKilled(bestTarget.name, isHeadshot);
        }
      }
    }
  }
}

function onEnemyKilled(victimName, headshot) {
  player.money += headshot ? 450 : 300;
  addKillFeed(player.name, victimName, player.team, headshot);
  sendNet({ type: "kill", killer: player.name, victim: victimName, team: player.team, headshot });
  updateHUD();
}

function takeDamage(dmg, attackerName, attackerTeam, headshot) {
  if (player.hp <= 0 || roundEnding) return;
  let actualDmg = dmg;
  if (headshot && player.helmet) actualDmg = Math.round(dmg * 0.55);
  else if (!headshot && player.armor > 0) actualDmg = Math.round(dmg * 0.65);

  if (player.armor > 0) {
    player.armor = Math.max(0, player.armor - Math.round(dmg * 0.4));
    if (player.armor === 0) player.helmet = false;
  }

  player.hp = Math.max(0, player.hp - actualDmg);
  const flash = document.getElementById("damageFlash");
  flash.style.opacity = "1";
  setTimeout(() => { flash.style.opacity = "0"; }, 150);
  updateHUD();

  if (player.hp <= 0) {
    player.scoped = false;
    addKillFeed(attackerName, player.name, attackerTeam, headshot);
    checkRoundEnd();
  }
}

function addKillFeed(killer, victim, team, headshot) {
  const feed = document.getElementById("killFeed");
  const div = document.createElement("div");
  div.className = "kill-msg";
  div.style.borderRightColor = team === "SF" ? "#60a5fa" : "#f87171";
  div.textContent = `${killer} ${headshot ? "🎯" : "🔫"} ${victim}`;
  feed.prepend(div);
  if (feed.children.length > 4) feed.lastChild.remove();
  setTimeout(() => div.remove(), 4500);
}

function updateHUD() {
  const wKey = player.inventory[player.currentIdx];
  const w = WEAPONS[wKey];
  document.getElementById("hpText").textContent = player.hp;
  document.getElementById("armorText").textContent = player.armor + (player.helmet ? "+" : "");
  document.getElementById("moneyText").textContent = player.money;
  document.getElementById("weaponName").textContent = w.name;
  document.getElementById("ammoText").textContent = wKey === "knife" ? "∞" : `${player.ammo[wKey][0]}/${player.ammo[wKey][1]}`;
  document.getElementById("scoreSF").textContent = scores.SF;
  document.getElementById("scoreT").textContent = scores.T;

  const gNames = { he: "HE", flash: "FLS", smoke: "SMK" };
  const nextNade = player.grenades.length > 0 ? gNames[player.grenades[0]] : "GRN";
  document.getElementById("nadeBtnText").textContent = `${nextNade} (${player.grenades.length})`;

  const buyBtn = document.getElementById("btnBuy");
  const timerBadge = document.getElementById("buyTimerBadge");
  if (buyTimeLeft > 0 && isInBuyZone()) {
    buyBtn.classList.remove("btn-locked");
    timerBadge.textContent = `🛒 Bozorlik: ${Math.ceil(buyTimeLeft)}s`;
    timerBadge.style.background = "rgba(22, 163, 74, 0.9)";
  } else if (buyTimeLeft > 0) {
    buyBtn.classList.add("btn-locked");
    timerBadge.textContent = `📍 Bazaga qayting (${Math.ceil(buyTimeLeft)}s)`;
    timerBadge.style.background = "rgba(217, 119, 6, 0.9)";
  } else {
    buyBtn.classList.add("btn-locked");
    timerBadge.textContent = "🔒 Bozorlik yopiq";
    timerBadge.style.background = "rgba(71, 85, 105, 0.85)";
  }
}

function isWall(x, y) {
  const gx = Math.floor(x), gy = Math.floor(y);
  if (gy < 0 || gy >= MAP.length || gx < 0 || gx >= MAP[0].length) return true;
  return MAP[gy][gx] !== 0;
}

function hasLineOfSight(x1, y1, x2, y2) {
  const dist = Math.hypot(x2 - x1, y2 - y1);
  const steps = Math.ceil(dist * 5);
  for (let i = 1; i < steps; i++) {
    const t = i / steps;
    const px = x1 + (x2 - x1) * t;
    const py = y1 + (y2 - y1) * t;
    if (isWall(px, py)) return false;
    for (const sm of smokeClouds) {
      if (Math.hypot(px - sm.x, py - sm.y) < 1.3) return false;
    }
  }
  return true;
}

function moveEntity(ent, dx, dy) {
  const pad = 0.28;
  if (!isWall(ent.x + dx + Math.sign(dx) * pad, ent.y)) ent.x += dx;
  if (!isWall(ent.x, ent.y + dy + Math.sign(dy) * pad)) ent.y += dy;
}

// Granatalar fizikasi va portlashi
function updateGrenades(dt) {
  for (let i = activeGrenades.length - 1; i >= 0; i--) {
    const g = activeGrenades[i];
    g.timer -= dt;
    const nx = g.x + g.vx * dt;
    const ny = g.y + g.vy * dt;
    if (isWall(nx, g.y)) g.vx *= -0.6; else g.x = nx;
    if (isWall(g.x, ny)) g.vy *= -0.6; else g.y = ny;
    g.vx *= 0.96; g.vy *= 0.96;

    if (g.timer <= 0) {
      activeGrenades.splice(i, 1);
      if (g.gType === "he") {
        playSound("explode");
        sparks.push({ x: g.x, y: g.y, life: 0.45, big: true });
        const dMe = Math.hypot(player.x - g.x, player.y - g.y);
        if (dMe < 3.5 && player.hp > 0) {
          takeDamage(Math.round((1 - dMe / 3.5) * 90), g.ownerName, g.ownerTeam, false);
        }
        if (g.isMine) {
          for (const b of bots) {
            if (b.hp > 0 && b.team !== player.team) {
              const db = Math.hypot(b.x - g.x, b.y - g.y);
              if (db < 3.6) {
                b.hp -= Math.round((1 - db / 3.6) * 95);
                if (b.hp <= 0) { onEnemyKilled(b.name, false); checkRoundEnd(); }
              }
            }
          }
          for (const rp of Object.values(remotePlayers)) {
            if (rp.hp > 0 && rp.team !== player.team) {
              const dr = Math.hypot(rp.x - g.x, rp.y - g.y);
              if (dr < 3.6) {
                sendNet({ type: "hit", targetId: rp.id, damage: Math.round((1 - dr / 3.6) * 95), attackerName: player.name, attackerTeam: player.team, headshot: false });
              }
            }
          }
        }
      } else if (g.gType === "flash") {
        playSound("flash");
        const dMe = Math.hypot(player.x - g.x, player.y - g.y);
        if (dMe < 7.0 && hasLineOfSight(player.x, player.y, g.x, g.y)) {
          flashBlindAlpha = 1.0;
        }
      } else if (g.gType === "smoke") {
        playSound("explode");
        smokeClouds.push({ x: g.x, y: g.y, life: 11.0 });
      }
    }
  }

  for (let i = smokeClouds.length - 1; i >= 0; i--) {
    smokeClouds[i].life -= dt;
    if (smokeClouds[i].life <= 0) smokeClouds.splice(i, 1);
  }
  for (let i = sparks.length - 1; i >= 0; i--) {
    sparks[i].life -= dt;
    if (sparks[i].life <= 0) sparks.splice(i, 1);
  }
  if (flashBlindAlpha > 0) {
    flashBlindAlpha = Math.max(0, flashBlindAlpha - dt * 0.32);
    document.getElementById("flashOverlay").style.opacity = flashBlindAlpha.toFixed(2);
  }
}

// Botlar AI
function updateBots(dt) {
  if (roundEnding) return;
  const allTargets = [
    ...(player.hp > 0 ? [{ x: player.x, y: player.y, team: player.team, isMe: true }] : []),
    ...bots.filter(b => b.hp > 0),
    ...Object.values(remotePlayers).filter(p => p.hp > 0)
  ];

  for (const bot of bots) {
    if (bot.hp <= 0) continue;
    bot.cooldown = Math.max(0, bot.cooldown - dt);

    let nearest = null, minD = 999;
    for (const t of allTargets) {
      if (t.team === bot.team) continue;
      const d = Math.hypot(t.x - bot.x, t.y - bot.y);
      if (d < minD) { minD = d; nearest = t; }
    }

    if (nearest) {
      bot.angle = Math.atan2(nearest.y - bot.y, nearest.x - bot.x);
      const visible = hasLineOfSight(bot.x, bot.y, nearest.x, nearest.y);

      if (!visible || minD > 5.8) {
        const sp = 2.3 * dt;
        moveEntity(bot, Math.cos(bot.angle) * sp, Math.sin(bot.angle) * sp);
        bot.walkPhase += dt * 9;
        if (isWall(bot.x + Math.cos(bot.angle) * 0.65, bot.y + Math.sin(bot.angle) * 0.65)) {
          bot.angle += 1.25;
        }
      } else if (bot.cooldown <= 0 && minD < 15) {
        bot.cooldown = 0.95 + Math.random() * 0.65;
        if (Math.random() < 0.42) {
          if (nearest.isMe) takeDamage(15, bot.name, bot.team, false);
          else if (nearest.hp !== undefined) {
            nearest.hp -= 18;
            if (nearest.hp <= 0 && nearest.id && nearest.id.startsWith("bot_")) {
              addKillFeed(bot.name, nearest.name, bot.team, false);
              checkRoundEnd();
            }
          }
        }
      }
    }
  }
}

// Haqiqiy askar modelini chizish
function drawRealisticSoldier(s, screenX, floorY, spH) {
  const isSF = s.team === "SF";
  const w = spH * 0.44;
  const topY = floorY - spH;
  const stride = Math.sin(s.walkPhase || 0) * (w * 0.14);

  // Yerdagi soya
  ctx.fillStyle = "rgba(0,0,0,0.35)";
  ctx.beginPath();
  ctx.ellipse(screenX, floorY, w * 0.45, spH * 0.06, 0, 0, Math.PI * 2);
  ctx.fill();

  // Oyoqlar (harakatlanuvchi shim va etiklar)
  const pantColor = isSF ? "#1e293b" : "#57534e";
  ctx.fillStyle = pantColor;
  ctx.fillRect(screenX - w * 0.30, topY + spH * 0.54 + stride, w * 0.22, spH * 0.40);
  ctx.fillRect(screenX + w * 0.08, topY + spH * 0.54 - stride, w * 0.22, spH * 0.40);

  // Qora harbiy etiklar
  ctx.fillStyle = "#090d16";
  ctx.fillRect(screenX - w * 0.32, floorY - spH * 0.08 + stride, w * 0.25, spH * 0.08);
  ctx.fillRect(screenX + w * 0.07, floorY - spH * 0.08 - stride, w * 0.25, spH * 0.08);

  // Tana (Kurtka / Ko'ylak)
  ctx.fillStyle = isSF ? "#1d
