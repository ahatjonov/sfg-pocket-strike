const canvas = document.getElementById("gameCanvas");
const ctx = canvas.getContext("2d");
const miniCanvas = document.getElementById("minimap");
const miniCtx = miniCanvas.getContext("2d");

// 20x20 Dust2 / PoolDay ruhidagi arena (1=G'isht, 2=Yog'och quti, 3=Temir konteyner)
const MAP = [
  [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
  [1,0,0,0,0,0,1,0,0,0,0,0,0,1,0,0,0,0,0,1],
  [1,0,0,0,0,0,1,0,0,2,2,0,0,1,0,0,0,0,0,1],
  [1,0,0,2,0,0,0,0,0,0,0,0,0,0,0,0,2,0,0,1],
  [1,0,0,2,0,0,0,0,3,0,0,3,0,0,0,0,2,0,0,1],
  [1,0,0,0,0,1,1,0,0,0,0,0,0,1,1,0,0,0,0,1],
  [1,1,0,0,0,1,0,0,0,2,2,0,0,0,1,0,0,0,1,1],
  [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
  [1,0,0,3,0,0,2,0,0,1,1,0,0,2,0,0,3,0,0,1],
  [1,0,0,3,0,0,0,0,0,1,1,0,0,0,0,0,3,0,0,1],
  [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
  [1,0,0,0,2,0,0,3,0,0,0,0,3,0,0,2,0,0,0,1],
  [1,1,0,0,2,0,0,3,0,0,0,0,3,0,0,2,0,0,1,1],
  [1,0,0,0,0,1,1,0,0,2,2,0,0,1,1,0,0,0,0,1],
  [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
  [1,0,0,2,0,0,0,0,3,0,0,3,0,0,0,0,2,0,0,1],
  [1,0,0,2,0,0,1,0,0,0,0,0,0,1,0,0,2,0,0,1],
  [1,0,0,0,0,0,1,0,0,2,2,0,0,1,0,0,0,0,0,1],
  [1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
  [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
];

const WEAPONS = {
  knife:  { name: "Pichoq", dmg: 55, rate: 400, range: 1.9, clip: 1, reserve: 1, auto: false, price: 0, color: "#94a3b8" },
  deagle: { name: "Deagle", dmg: 45, rate: 320, range: 18,  clip: 7, reserve: 35, auto: false, price: 500, color: "#e2e8f0" },
  mp5:    { name: "MP5",    dmg: 22, rate: 110, range: 16,  clip: 30, reserve: 90, auto: true, price: 1500, color: "#475569" },
  ak47:   { name: "AK-47",  dmg: 35, rate: 135, range: 22,  clip: 30, reserve: 90, auto: true, price: 2700, color: "#b45309" },
  awp:    { name: "AWP",    dmg: 100, rate: 1100, range: 30, clip: 5, reserve: 20, auto: false, price: 4500, color: "#15803d" }
};

let ws = null;
let myId = "local_" + Math.floor(Math.random() * 9999);
let gameStarted = false;
let audioCtx = null;

const player = {
  name: "O'yinchi",
  team: "SF",
  x: 2.5, y: 2.5, angle: 0.5,
  hp: 100, money: 800,
  inventory: ["knife", "deagle"],
  currentIdx: 1,
  ammo: { knife: [1, 1], deagle: [7, 35], mp5: [30, 90], ak47: [30, 90], awp: [5, 20] },
  lastShot: 0,
  recoil: 0,
  scoped: false
};

const scores = { SF: 0, T: 0 };
const remotePlayers = {}; // id -> state
let bots = [];
const textures = {};

// Protsessual 64x64 teksturalar yaratish
function generateTextures() {
  const makeTex = (drawFn) => {
    const c = document.createElement("canvas");
    c.width = 64; c.height = 64;
    drawFn(c.getContext("2d"));
    return c;
  };

  // 1: G'isht devor
  textures[1] = makeTex((g) => {
    g.fillStyle = "#8c4a32"; g.fillRect(0, 0, 64, 64);
    g.fillStyle = "#6e3723";
    for (let y = 0; y < 64; y += 16) {
      g.fillRect(0, y, 64, 2);
      const offset = (y / 16) % 2 === 0 ? 0 : 16;
      for (let x = offset; x < 64; x += 32) g.fillRect(x, y, 2, 16);
    }
  });

  // 2: Yog'och quti
  textures[2] = makeTex((g) => {
    g.fillStyle = "#b8864b"; g.fillRect(0, 0, 64, 64);
    g.strokeStyle = "#5c3d1e"; g.lineWidth = 4;
    g.strokeRect(2, 2, 60, 60);
    g.beginPath(); g.moveTo(0, 0); g.lineTo(64, 64); g.stroke();
  });

  // 3: Temir konteyner
  textures[3] = makeTex((g) => {
    g.fillStyle = "#334155"; g.fillRect(0, 0, 64, 64);
    g.fillStyle = "#1e293b";
    for (let x = 4; x < 64; x += 8) g.fillRect(x, 0, 3, 64);
  });
}

// Web Audio API orqali ovoz sintezatori
function playSound(type) {
  if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  if (audioCtx.state === "suspended") audioCtx.resume();

  const now = audioCtx.currentTime;
  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();

  if (type === "shoot") {
    osc.type = "sawtooth";
    osc.frequency.setValueAtTime(190, now);
    osc.frequency.exponentialRampToValueAtTime(38, now + 0.14);
    gain.gain.setValueAtTime(0.28, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.start(now); osc.stop(now + 0.15);
  } else if (type === "reload") {
    osc.type = "triangle";
    osc.frequency.setValueAtTime(520, now);
    osc.frequency.setValueAtTime(760, now + 0.1);
    gain.gain.setValueAtTime(0.15, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.start(now); osc.stop(now + 0.22);
  } else if (type === "hit") {
    osc.type = "sine";
    osc.frequency.setValueAtTime(950, now);
    gain.gain.setValueAtTime(0.2, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.08);
    osc.connect(gain); gain.connect(audioCtx.destination);
    osc.start(now); osc.stop(now + 0.08);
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
        takeDamage(msg.damage, msg.attackerName, msg.attackerTeam);
      } else if (msg.type === "kill") {
        addKillFeed(msg.killer, msg.victim, msg.team);
        if (msg.team === "SF") scores.SF++; else scores.T++;
        updateHUD();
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

function getSpawn(team) {
  return team === "SF"
    ? { x: 2.2 + Math.random() * 2, y: 2.2 + Math.random() * 2, angle: 0.6 }
    : { x: 16.5 + Math.random() * 2, y: 16.5 + Math.random() * 2, angle: -2.4 };
}

function spawnBots(perTeam) {
  bots = [];
  const namesSF = ["Alpha", "Bravo", "Ghost", "Viper"];
  const namesT  = ["Cobra", "Shadow", "Raptor", "Titan"];
  for (let i = 0; i < perTeam; i++) {
    const s1 = getSpawn("SF");
    bots.push({ id: "bot_sf_" + i, name: namesSF[i % 4] + " (Bot)", team: "SF", x: s1.x, y: s1.y, angle: s1.angle, hp: 100, cooldown: 0 });
    const s2 = getSpawn("T");
    bots.push({ id: "bot_t_" + i, name: namesT[i % 4] + " (Bot)", team: "T", x: s2.x, y: s2.y, angle: s2.angle, hp: 100, cooldown: 0 });
  }
}

function startGame(team) {
  const inputName = document.getElementById("playerName").value.trim();
  player.name = inputName || (team === "SF" ? "Soldier" : "Fighter");
  player.team = team;
  const sp = getSpawn(team);
  player.x = sp.x; player.y = sp.y; player.angle = sp.angle;
  player.hp = 100;

  const botNum = parseInt(document.getElementById("botCount").value, 10);
  spawnBots(botNum);

  document.getElementById("lobby").style.display = "none";
  document.getElementById("hud").style.display = "block";
  document.getElementById("touchZone").style.display = "block";
  gameStarted = true;
  resizeCanvas();
  updateHUD();
  requestAnimationFrame(gameLoop);
}

function resizeCanvas() {
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;
}
window.addEventListener("resize", resizeCanvas);

// Boshqaruv o'zgaruvchilari
const keys = {};
let joyVec = { x: 0, y: 0 };
let firing = false;

window.addEventListener("keydown", (e) => {
  keys[e.code] = true;
  if (e.code === "KeyR") reloadWeapon();
  if (e.code === "KeyB") toggleBuyMenu();
  if (e.code === "Digit1") switchWeapon(0);
  if (e.code === "Digit2") switchWeapon(1);
  if (e.code === "Digit3" && player.inventory[2]) switchWeapon(2);
});
window.addEventListener("keyup", (e) => { keys[e.code] = false; });

canvas.addEventListener("click", () => {
  if (gameStarted && document.pointerLockElement !== canvas && !("ontouchstart" in window)) {
    canvas.requestPointerLock?.();
  }
});
window.addEventListener("mousemove", (e) => {
  if (document.pointerLockElement === canvas) {
    const sens = player.scoped ? 0.0012 : 0.0028;
    player.angle += e.movementX * sens;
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

// Mobil sensorli boshqaruv
const joyBase = document.getElementById("joyBase");
const joyStick = document.getElementById("joyStick");
let joyTouchId = null;

joyBase.addEventListener("touchstart", (e) => {
  e.preventDefault();
  const t = e.changedTouches[0];
  joyTouchId = t.identifier;
  updateJoystick(t);
});
joyBase.addEventListener("touchmove", (e) => {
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
  const maxR = 38;
  if (dist > maxR) { dx = (dx / dist) * maxR; dy = (dy / dist) * maxR; }
  joyStick.style.transform = `translate(${dx}px, ${dy}px)`;
  joyVec = { x: dx / maxR, y: dy / maxR };
}

// Ekranni surib nishonga olish
let lookTouchId = null, lastLookX = 0;
canvas.addEventListener("touchstart", (e) => {
  for (const t of e.changedTouches) {
    if (lookTouchId === null) { lookTouchId = t.identifier; lastLookX = t.clientX; }
  }
});
canvas.addEventListener("touchmove", (e) => {
  for (const t of e.changedTouches) {
    if (t.identifier === lookTouchId) {
      const dx = t.clientX - lastLookX;
      lastLookX = t.clientX;
      const sens = player.scoped ? 0.0025 : 0.0055;
      player.angle += dx * sens;
    }
  }
});
canvas.addEventListener("touchend", (e) => {
  for (const t of e.changedTouches) { if (t.identifier === lookTouchId) lookTouchId = null; }
});

document.getElementById("btnFire").addEventListener("touchstart", (e) => { e.preventDefault(); firing = true; });
document.getElementById("btnFire").addEventListener("touchend", () => { firing = false; });
document.getElementById("btnReload").addEventListener("click", reloadWeapon);
document.getElementById("btnScope").addEventListener("click", toggleScope);
document.getElementById("btnBuy").addEventListener("click", () => toggleBuyMenu());
document.getElementById("btnSwitch").addEventListener("click", () => {
  switchWeapon((player.currentIdx + 1) % player.inventory.length);
});

function switchWeapon(idx) {
  if (idx >= 0 && idx < player.inventory.length) {
    player.currentIdx = idx;
    player.scoped = false;
    updateHUD();
  }
}

function toggleScope() {
  const wKey = player.inventory[player.currentIdx];
  if (wKey === "awp") player.scoped = !player.scoped;
  else player.scoped = false;
}

function toggleBuyMenu(force) {
  const el = document.getElementById("buyMenu");
  const show = force !== undefined ? force : el.style.display !== "flex";
  el.style.display = show ? "flex" : "none";
  if (show && document.pointerLockElement) document.exitPointerLock?.();
}

function buyWeapon(wKey) {
  const w = WEAPONS[wKey];
  if (!w) return;
  if (player.money < w.price) { alert("Mablag' yetarli emas!"); return; }
  player.money -= w.price;
  if (!player.inventory.includes(wKey)) {
    if (player.inventory.length >= 3) player.inventory[2] = wKey;
    else player.inventory.push(wKey);
  }
  player.ammo[wKey] = [w.clip, w.reserve];
  player.currentIdx = player.inventory.indexOf(wKey);
  playSound("reload");
  updateHUD();
  toggleBuyMenu(false);
}

function reloadWeapon() {
  const wKey = player.inventory[player.currentIdx];
  const w = WEAPONS[wKey];
  if (wKey === "knife") return;
  const [cur, res] = player.ammo[wKey];
  if (cur < w.clip && res > 0) {
    const need = w.clip - cur;
    const take = Math.min(need, res);
    player.ammo[wKey] = [cur + take, res - take];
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
  player.recoil = 14;
  playSound("shoot");
  updateHUD();
  if (!w.auto) firing = false;

  // Nishondagi raqiblarni tekshirish (Hitscan)
  const targets = [
    ...bots.filter(b => b.hp > 0 && b.team !== player.team).map(b => ({ ...b, isBot: true })),
    ...Object.values(remotePlayers).filter(p => p.hp > 0 && p.team !== player.team).map(p => ({ ...p, isBot: false }))
  ];

  let bestTarget = null;
  let bestDist = w.range;

  for (const t of targets) {
    const dx = t.x - player.x;
    const dy = t.y - player.y;
    const dist = Math.hypot(dx, dy);
    if (dist > bestDist) continue;

    let diffAngle = Math.atan2(dy, dx) - player.angle;
    while (diffAngle > Math.PI) diffAngle -= Math.PI * 2;
    while (diffAngle < -Math.PI) diffAngle += Math.PI * 2;

    const hitCone = Math.atan2(0.38, dist);
    if (Math.abs(diffAngle) <= hitCone && hasLineOfSight(player.x, player.y, t.x, t.y)) {
      bestDist = dist;
      bestTarget = t;
    }
  }

  if (bestTarget) {
    playSound("hit");
    if (bestTarget.isBot) {
      const bot = bots.find(b => b.id === bestTarget.id);
      if (bot) {
        bot.hp -= w.dmg;
        if (bot.hp <= 0) {
          onEnemyKilled(bot.name);
          setTimeout(() => {
            const sp = getSpawn(bot.team);
            bot.x = sp.x; bot.y = sp.y; bot.hp = 100;
          }, 3000);
        }
      }
    } else {
      sendNet({ type: "hit", targetId: bestTarget.id, damage: w.dmg, attackerName: player.name, attackerTeam: player.team });
      if (bestTarget.hp - w.dmg <= 0) onEnemyKilled(bestTarget.name);
    }
  }
}

function onEnemyKilled(victimName) {
  player.money += 300;
  if (player.team === "SF") scores.SF++; else scores.T++;
  addKillFeed(player.name, victimName, player.team);
  sendNet({ type: "kill", killer: player.name, victim: victimName, team: player.team });
  updateHUD();
}

function takeDamage(dmg, attackerName, attackerTeam) {
  if (player.hp <= 0) return;
  player.hp = Math.max(0, player.hp - dmg);
  const flash = document.getElementById("damageFlash");
  flash.style.opacity = "1";
  setTimeout(() => { flash.style.opacity = "0"; }, 140);
  updateHUD();

  if (player.hp <= 0) {
    addKillFeed(attackerName, player.name, attackerTeam);
    setTimeout(() => {
      const sp = getSpawn(player.team);
      player.x = sp.x; player.y = sp.y; player.hp = 100;
      updateHUD();
    }, 2500);
  }
}

function addKillFeed(killer, victim, team) {
  const feed = document.getElementById("killFeed");
  const div = document.createElement("div");
  div.className = "kill-msg";
  div.style.borderRightColor = team === "SF" ? "#60a5fa" : "#f87171";
  div.textContent = `${killer} 🔫 ${victim}`;
  feed.prepend(div);
  if (feed.children.length > 4) feed.lastChild.remove();
  setTimeout(() => div.remove(), 4500);
}

function updateHUD() {
  const wKey = player.inventory[player.currentIdx];
  const w = WEAPONS[wKey];
  document.getElementById("hpText").textContent = player.hp;
  document.getElementById("moneyText").textContent = player.money;
  document.getElementById("weaponName").textContent = w.name;
  document.getElementById("ammoText").textContent = wKey === "knife" ? "∞" : `${player.ammo[wKey][0]}/${player.ammo[wKey][1]}`;
  document.getElementById("scoreSF").textContent = scores.SF;
  document.getElementById("scoreT").textContent = scores.T;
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
    if (isWall(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t)) return false;
  }
  return true;
}

function moveEntity(ent, dx, dy) {
  const pad = 0.28;
  if (!isWall(ent.x + dx + Math.sign(dx) * pad, ent.y)) ent.x += dx;
  if (!isWall(ent.x, ent.y + dy + Math.sign(dy) * pad)) ent.y += dy;
}

// Botlar AI harakati
function updateBots(dt) {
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
      const targetAngle = Math.atan2(nearest.y - bot.y, nearest.x - bot.x);
      bot.angle = targetAngle;
      const visible = hasLineOfSight(bot.x, bot.y, nearest.x, nearest.y);

      if (!visible || minD > 5.5) {
        const sp = 2.4 * dt;
        moveEntity(bot, Math.cos(bot.angle) * sp, Math.sin(bot.angle) * sp);
        if (isWall(bot.x + Math.cos(bot.angle) * 0.6, bot.y + Math.sin(bot.angle) * 0.6)) {
          bot.angle += 1.2;
        }
      } else if (bot.cooldown <= 0 && minD < 14) {
        bot.cooldown = 0.9 + Math.random() * 0.6;
        if (Math.random() < 0.45) {
          if (nearest.isMe) takeDamage(14, bot.name, bot.team);
          else if (nearest.hp !== undefined) {
            nearest.hp -= 18;
            if (nearest.hp <= 0 && nearest.id && nearest.id.startsWith("bot_")) {
              if (bot.team === "SF") scores.SF++; else scores.T++;
              addKillFeed(bot.name, nearest.name, bot.team);
              updateHUD();
              setTimeout(() => {
                const sp = getSpawn(nearest.team);
                nearest.x = sp.x; nearest.y = sp.y; nearest.hp = 100;
              }, 3000);
            }
          }
        }
      }
    }
  }
}

// 3D Raycasting va Sprite chizish
function render3D() {
  const W = canvas.width, H = canvas.height;
  const fov = player.scoped ? 0.35 : Math.PI / 3;
  const halfH = H / 2;

  // Osmon va yer
  ctx.fillStyle = "#1e293b";
  ctx.fillRect(0, 0, W, halfH);
  ctx.fillStyle = "#334155";
  ctx.fillRect(0, halfH, W, halfH);

  const numRays = Math.min(W, 320);
  const colW = W / numRays;
  const zBuffer = new Array(numRays);

  for (let i = 0; i < numRays; i++) {
    const rayAngle = player.angle - fov / 2 + (i / numRays) * fov;
    const sin = Math.sin(rayAngle), cos = Math.cos(rayAngle);

    let dist = 0, hitWall = 0, wallX = 0, side = 0;
    while (dist < 26) {
      dist += 0.03;
      const rx = player.x + cos * dist;
      const ry = player.y + sin * dist;
      const gx = Math.floor(rx), gy = Math.floor(ry);
      if (MAP[gy] && MAP[gy][gx] > 0) {
        hitWall = MAP[gy][gx];
        const fx = rx - gx, fy = ry - gy;
        if (Math.min(fx, 1 - fx) < Math.min(fy, 1 - fy)) { side = 1; wallX = fy; }
        else { side = 0; wallX = fx; }
        break;
      }
    }

    const perpDist = Math.max(0.1, dist * Math.cos(rayAngle - player.angle));
    zBuffer[i] = perpDist;
    const wallH = H / perpDist;
    const tex = textures[hitWall] || textures[1];
    const texX = Math.floor(wallX * 64) % 64;

    ctx.drawImage(tex, texX, 0, 1, 64, i * colW, halfH - wallH / 2, colW + 1, wallH);
    if (side === 1) {
      ctx.fillStyle = "rgba(0,0,0,0.28)";
      ctx.fillRect(i * colW, halfH - wallH / 2, colW + 1, wallH);
    }
  }

  // Barcha askarlarni (Botlar + Do'stlar) masofa bo'yicha saralash
  const sprites = [
    ...bots.filter(b => b.hp > 0),
    ...Object.values(remotePlayers).filter(p => p.hp > 0)
  ].map(s => ({
    ...s,
    dist: Math.hypot(s.x - player.x, s.y - player.y)
  })).sort((a, b) => b.dist - a.dist);

  for (const s of sprites) {
    if (s.dist < 0.3) continue;
    let relAngle = Math.atan2(s.y - player.y, s.x - player.x) - player.angle;
    while (relAngle > Math.PI) relAngle -= Math.PI * 2;
    while (relAngle < -Math.PI) relAngle += Math.PI * 2;

    if (Math.abs(relAngle) > fov * 0.7) continue;

    const screenX = (0.5 + relAngle / fov) * W;
    const rayIdx = Math.floor((screenX / W) * numRays);
    if (rayIdx >= 0 && rayIdx < numRays && zBuffer[rayIdx] < s.dist) continue;

    const spH = (H / s.dist) * 0.85;
    const spW = spH * 0.45;
    const topY = halfH - spH * 0.42;

    // Tana va forma rangi
    ctx.fillStyle = s.team === "SF" ? "#2563eb" : "#dc2626";
    ctx.fillRect(screenX - spW / 2, topY + spH * 0.2, spW, spH * 0.65);

    // Bosh / dubulg'a
    ctx.fillStyle = s.team === "SF" ? "#1e3a8a" : "#7f1d1d";
    ctx.beginPath();
    ctx.arc(screenX, topY + spH * 0.14, spW * 0.34, 0, Math.PI * 2);
    ctx.fill();

    // Nik va jon chizig'i
    ctx.fillStyle = "#fff";
    ctx.font = "bold 12px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(s.name, screenX, topY - 12);

    ctx.fillStyle = "#111";
    ctx.fillRect(screenX - 22, topY - 8, 44, 5);
    ctx.fillStyle = s.team === player.team ? "#4ade80" : "#f87171";
    ctx.fillRect(screenX - 22, topY - 8, 44 * (s.hp / 100), 5);
  }

  // Qurol ko'rinishi va nishon (Crosshair)
  drawWeaponAndCrosshair(W, H);
  drawMinimap();
}

function drawWeaponAndCrosshair(W, H) {
  const cx = W / 2, cy = H / 2;

  if (player.scoped) {
    // AWP Snayper optik nishoni
    ctx.fillStyle = "rgba(0,0,0,0.85)";
    ctx.beginPath();
    ctx.rect(0, 0, W, H);
    ctx.arc(cx, cy, Math.min(W, H) * 0.36, 0, Math.PI * 2, true);
    ctx.fill();

    ctx.strokeStyle = "#000"; ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(0, cy); ctx.lineTo(W, cy);
    ctx.moveTo(cx, 0); ctx.lineTo(cx, H);
    ctx.stroke();
    return;
  }

  // Birinchi shaxs qo'ldagi qurol
  const wKey = player.inventory[player.currentIdx];
  const w = WEAPONS[wKey];
  const kick = player.recoil;
  player.recoil = Math.max(0, player.recoil - 1.5);

  ctx.save();
  ctx.translate(W * 0.72, H - 10 + kick);
  ctx.fillStyle = w.color;
  ctx.fillRect(-26, -130, 46, 140);
  ctx.fillStyle = "#1e293b";
  ctx.fillRect(-16, -150, 26, 40);
  if (kick > 8) {
    ctx.fillStyle = "#facc15";
    ctx.beginPath();
    ctx.arc(-3, -162, 22, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.restore();

  // Yashil CS/SFG nishoni
  ctx.strokeStyle = "#4ade80";
  ctx.lineWidth = 2;
  const gap = 5 + kick * 0.5;
  ctx.beginPath();
  ctx.moveTo(cx - gap - 9, cy); ctx.lineTo(cx - gap, cy);
  ctx.moveTo(cx + gap, cy); ctx.lineTo(cx + gap + 9, cy);
  ctx.moveTo(cx, cy - gap - 9); ctx.lineTo(cx, cy - gap);
  ctx.moveTo(cx, cy + gap); ctx.lineTo(cx, cy + gap + 9);
  ctx.stroke();
}

function drawMinimap() {
  const s = 110 / MAP.length;
  miniCtx.clearRect(0, 0, 110, 110);
  for (let y = 0; y < MAP.length; y++) {
    for (let x = 0; x < MAP[0].length; x++) {
      if (MAP[y][x] > 0) {
        miniCtx.fillStyle = "#64748b";
        miniCtx.fillRect(x * s, y * s, s, s);
      }
    }
  }
  // Jamoadoshlar va botlar
  for (const b of bots) {
    if (b.hp <= 0) continue;
    miniCtx.fillStyle = b.team === "SF" ? "#3b82f6" : "#ef4444";
    miniCtx.fillRect(b.x * s - 2, b.y * s - 2, 4, 4);
  }
  for (const p of Object.values(remotePlayers)) {
    if (p.hp <= 0) continue;
    miniCtx.fillStyle = p.team === "SF" ? "#3b82f6" : "#ef4444";
    miniCtx.fillRect(p.x * s - 2.5, p.y * s - 2.5, 5, 5);
  }
  // O'zim
  miniCtx.fillStyle = "#4ade80";
  miniCtx.beginPath();
  miniCtx.arc(player.x * s, player.y * s, 3, 0, Math.PI * 2);
  miniCtx.fill();
}

let lastTime = performance.now();
let netSyncTimer = 0;

function gameLoop(now) {
  const dt = Math.min(0.05, (now - lastTime) / 1000);
  lastTime = now;

  if (gameStarted && player.hp > 0) {
    const speed = (player.scoped ? 2.1 : 4.2) * dt;
    let forward = 0, strafe = 0;

    if (keys["KeyW"] || keys["ArrowUp"]) forward += 1;
    if (keys["KeyS"] || keys["ArrowDown"]) forward -= 1;
    if (keys["KeyA"]) strafe -= 1;
    if (keys["KeyD"]) strafe += 1;
    if (keys["ArrowLeft"]) player.angle -= 2.4 * dt;
    if (keys["ArrowRight"]) player.angle += 2.4 * dt;

    forward -= joyVec.y;
    strafe += joyVec.x;

    const dx = (Math.cos(player.angle) * forward - Math.sin(player.angle) * strafe) * speed;
    const dy = (Math.sin(player.angle) * forward + Math.cos(player.angle) * strafe) * speed;
    moveEntity(player, dx, dy);

    if (firing) shoot();
  }

  updateBots(dt);
  render3D();

  netSyncTimer += dt;
  if (netSyncTimer >= 0.05) {
    netSyncTimer = 0;
    sendNet({
      type: "state",
      name: player.name,
      team: player.team,
      x: Number(player.x.toFixed(2)),
      y: Number(player.y.toFixed(2)),
      angle: Number(player.angle.toFixed(2)),
      hp: player.hp
    });
  }

  requestAnimationFrame(gameLoop);
}

generateTextures();
initNetwork();

