import math
import os
import struct
import urllib.request
import zlib

os.makedirs("android_app/app/src/main/java/com/sfg/pocketstrike", exist_ok=True)
os.makedirs("android_app/app/src/main/assets", exist_ok=True)

# 1. Three.js 3D dvigatelini yuklab APK ichiga oflayn joylash
three_path = "android_app/app/src/main/assets/three.min.js"
three_urls = [
    "https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js",
    "https://unpkg.com/three@0.128.0/build/three.min.js",
]
downloaded = False
for url in three_urls:
    try:
        urllib.request.urlretrieve(url, three_path)
        if os.path.exists(three_path) and os.path.getsize(three_path) > 100000:
            downloaded = True
            print("Three.js 3D dvigatel yuklandi:", url)
            break
    except Exception as e:
        print("URL xatosi:", url, e)

if not downloaded:
    raise RuntimeError("Three.js yuklanmadi!")


# 2. Maxsus harbiy nishonli PNG ilova ikonkasi yaratish
def create_custom_icon_png(size):
    raw = bytearray()
    cx = size / 2.0
    cy = size / 2.0
    r_outer = size * 0.42
    r_inner = size * 0.24

    for y in range(size):
        raw.append(0)
        for x in range(size):
            dx = x - cx
            dy = y - cy
            dist = math.hypot(dx, dy)
            r, g, b, a = 15, 23, 42, 255

            if abs(dist - r_outer) < size * 0.035:
                r, g, b = 245, 158, 11
            elif abs(dist - r_inner) < size * 0.024:
                r, g, b = 56, 189, 248
            elif (abs(dx) < size * 0.02 and size * 0.10 < abs(dy) < size * 0.37) or (
                abs(dy) < size * 0.02 and size * 0.10 < abs(dx) < size * 0.37
            ):
                r, g, b = 245, 158, 11
            elif dist < size * 0.06:
                r, g, b = 239, 68, 68

            raw.extend((r, g, b, a))

    def chunk(tag, data):
        return (
            struct.pack("!I", len(data))
            + tag
            + data
            + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack("!IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


for density, px in [("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)]:
    d_path = f"android_app/app/src/main/res/mipmap-{density}"
    os.makedirs(d_path, exist_ok=True)
    with open(f"{d_path}/ic_launcher.png", "wb") as f:
        f.write(create_custom_icon_png(px))


# 3. O'yinning HTML interfeysi (HUD, Bozorlik, Nastroyka, Tugmalar muharriri)
INDEX_HTML = r"""<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <title>SFG: Pocket Strike 3D</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; user-select: none; -webkit-user-select: none; }
    body, html { width: 100%; height: 100%; overflow: hidden; background: #090c10; font-family: 'Segoe UI', system-ui, sans-serif; color: #fff; }
    #glCanvas { display: block; width: 100vw; height: 100vh; touch-action: none; }

    /* Kirish menyusi */
    #lobby {
      position: fixed; inset: 0; background: radial-gradient(circle at center, #2c2115 0%, #090c10 100%);
      display: flex; flex-direction: column; align-items: center; justify-content: center; z-index: 50; padding: 14px;
    }
    #lobby h1 { font-size: 1.7rem; letter-spacing: 2px; color: #f59e0b; text-transform: uppercase; margin-bottom: 4px; text-align: center; }
    #lobby p.sub { color: #cbd5e1; font-size: 0.85rem; margin-bottom: 12px; text-align: center; }
    .card {
      background: rgba(24, 31, 44, 0.94); border: 1px solid #475569; border-radius: 14px;
      padding: 16px; width: 100%; max-width: 410px; display: flex; flex-direction: column; gap: 10px;
    }
    .row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    label { font-size: 0.8rem; color: #cbd5e1; font-weight: 600; display: block; margin-bottom: 4px; }
    input, select {
      width: 100%; padding: 9px 10px; border-radius: 8px; border: 1px solid #475569;
      background: #0f172a; color: #fff; font-size: 0.92rem; outline: none;
    }
    .team-btns { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    .btn-team {
      padding: 12px 8px; border: none; border-radius: 10px; font-weight: 700; font-size: 0.9rem;
      cursor: pointer; color: #fff;
    }
    .btn-sf { background: linear-gradient(135deg, #1d4ed8, #2563eb); border: 2px solid #60a5fa; }
    .btn-t { background: linear-gradient(135deg, #b91c1c, #dc2626); border: 2px solid #f87171; }
    #netStatus { font-size: 0.78rem; text-align: center; color: #38bdf8; }

    /* O'yin ichidagi HUD */
    #hud { position: fixed; inset: 0; pointer-events: none; display: none; z-index: 10; }
    .top-bar {
      position: absolute; top: 8px; left: 8px; right: 8px;
      display: flex; justify-content: space-between; align-items: flex-start;
    }
    #minimap {
      width: 104px; height: 104px; border-radius: 10px; border: 2px solid rgba(255,255,255,0.35);
      background: rgba(0,0,0,0.65);
    }
    .center-top { display: flex; flex-direction: column; align-items: center; gap: 4px; margin-top: 26px; }
    .score-box {
      background: rgba(15, 23, 42, 0.82); padding: 5px 14px; border-radius: 10px;
      border: 1px solid rgba(255,255,255,0.2); font-weight: 700; font-size: 0.9rem;
    }
    .sf-score { color: #60a5fa; }
    .t-score { color: #f87171; }
    #buyTimerBadge {
      background: rgba(22, 163, 74, 0.9); color: #fff; padding: 3px 10px;
      border-radius: 8px; font-size: 0.78rem; font-weight: 700;
    }
    .top-right-box { display: flex; flex-direction: column; align-items: flex-end; gap: 6px; }
    #btnSettingsHud {
      pointer-events: auto; background: rgba(15, 23, 42, 0.85); color: #fff;
      border: 1px solid rgba(255,255,255,0.3); border-radius: 8px; padding: 6px 10px;
      font-size: 0.82rem; font-weight: 700; cursor: pointer;
    }
    #killFeed { display: flex; flex-direction: column; align-items: flex-end; gap: 3px; font-size: 0.74rem; max-width: 180px; }
    .kill-msg { background: rgba(0,0,0,0.75); padding: 3px 7px; border-radius: 6px; border-right: 3px solid #f59e0b; }

    /* Markaziy nishon (Crosshair) va Snayper optikasi */
    #crosshair {
      position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
      width: 24px; height: 24px; pointer-events: none; z-index: 12;
    }
    .ch-line { position: absolute; background: #4ade80; }
    #chTop { width: 2px; height: 7px; left: 11px; top: 0; }
    #chBot { width: 2px; height: 7px; left: 11px; bottom: 0; }
    #chLeft { height: 2px; width: 7px; top: 11px; left: 0; }
    #chRight { height: 2px; width: 7px; top: 11px; right: 0; }

    #hitmarker {
      position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%) rotate(45deg);
      width: 22px; height: 22px; pointer-events: none; z-index: 13; display: none;
    }
    #hitmarker::before, #hitmarker::after {
      content: ""; position: absolute; background: #ffffff;
    }
    #hitmarker::before { width: 2px; height: 22px; left: 10px; top: 0; }
    #hitmarker::after { height: 2px; width: 22px; top: 10px; left: 0; }
    #hitmarker.head::before, #hitmarker.head::after { background: #ef4444; }

    #sniperScope {
      position: fixed; inset: 0; pointer-events: none; z-index: 14; display: none;
      background: radial-gradient(circle at center, transparent 34%, rgba(0,0,0,0.96) 35%);
    }
    #sniperScope::before {
      content: ""; position: absolute; top: 50%; left: 0; right: 0; height: 2px; background: #000;
    }
    #sniperScope::after {
      content: ""; position: absolute; left: 50%; top: 0; bottom: 0; width: 2px; background: #000;
    }

    #roundBanner {
      position: fixed; top: 32%; left: 50%; transform: translate(-50%, -50%);
      background: rgba(15, 23, 42, 0.92); border: 2px solid #f59e0b; padding: 12px 24px;
      border-radius: 12px; font-size: 1.15rem; font-weight: 800; text-align: center;
      display: none; z-index: 30;
    }

    /* Pastki ko'rsatkichlar */
    .bottom-stats {
      position: absolute; bottom: 10px; left: 50%; transform: translateX(-50%);
      display: flex; gap: 12px; background: rgba(15, 23, 42, 0.85);
      padding: 6px 14px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.2);
      font-weight: 700; font-size: 0.86rem; white-space: nowrap;
    }
    .hp-val { color: #4ade80; }
    .arm-val { color: #60a5fa; }
    .money-val { color: #facc15; }
    .ammo-val { color: #38bdf8; }

    /* Erkin joylashtiriladigan mobil tugmalar */
    .touch-zone { position: fixed; inset: 0; pointer-events: none; z-index: 20; display: none; }
    .draggable-ctrl {
      position: absolute; pointer-events: auto; touch-action: none;
      transform-origin: center center;
    }
    .editing-layout .draggable-ctrl {
      outline: 2px dashed #facc15 !important;
      background-color: rgba(250, 204, 21, 0.25) !important;
    }
    #joyBase {
      width: 112px; height: 112px; border-radius: 50%;
      background: rgba(255,255,255,0.12); border: 2px solid rgba(255,255,255,0.28);
    }
    #joyStick {
      position: absolute; top: 32px; left: 32px; width: 44px; height: 44px;
      border-radius: 50%; background: rgba(255,255,255,0.68); pointer-events: none;
    }
    .act-btn {
      width: 58px; height: 52px; border-radius: 14px; border: 1px solid rgba(255,255,255,0.32);
      background: rgba(30, 41, 59, 0.78); color: #fff; font-weight: 700; font-size: 0.74rem;
      display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center;
    }
    .act-fire {
      width: 76px; height: 76px; border-radius: 50%;
      background: rgba(220, 38, 38, 0.85); border: 2px solid #fca5a5; font-size: 0.9rem;
    }
    .btn-locked { opacity: 0.45; }

    /* Tugmalarni tahrirlash paneli */
    #editLayoutBar {
      position: fixed; top: 12px; left: 50%; transform: translateX(-50%);
      background: rgba(15, 23, 42, 0.95); border: 2px solid #facc15; border-radius: 12px;
      padding: 8px 14px; display: none; gap: 10px; align-items: center; z-index: 60;
    }
    #editLayoutBar button {
      padding: 7px 12px; border: none; border-radius: 8px; font-weight: 700; cursor: pointer; color: #fff;
    }

    /* Bozorlik va Sozlamalar oynalari */
    #buyMenu, #settingsModal {
      position: fixed; inset: 0; background: rgba(9, 12, 16, 0.88); z-index: 55;
      display: none; align-items: center; justify-content: center; padding: 12px;
    }
    .modal-box {
      background: #1e293b; border: 1px solid #475569; border-radius: 14px;
      padding: 14px; width: 100%; max-width: 460px; max-height: 90vh; overflow-y: auto;
      display: flex; flex-direction: column; gap: 10px;
    }
    .buy-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .buy-item {
      display: flex; justify-content: space-between; align-items: center;
      padding: 9px 10px; background: #0f172a; border: 1px solid #334155; border-radius: 9px;
      color: #fff; font-weight: 600; font-size: 0.82rem; cursor: pointer;
    }
    .buy-item span.price { color: #facc15; }
    .sec-title { font-size: 0.78rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 1px; margin-top: 2px; }
    .close-btn {
      padding: 10px; background: #475569; border: none; border-radius: 8px;
      color: #fff; font-weight: 700; cursor: pointer;
    }

    .set-row { display: flex; flex-direction: column; gap: 4px; background: #0f172a; padding: 10px; border-radius: 10px; }
    .set-head { display: flex; justify-content: space-between; font-size: 0.85rem; font-weight: 600; }
    input[type=range] { width: 100%; accent-color: #f59e0b; }

    #damageFlash {
      position: fixed; inset: 0; background: rgba(220, 38, 38, 0.38);
      pointer-events: none; opacity: 0; transition: opacity 0.15s; z-index: 15;
    }
    #flashOverlay {
      position: fixed; inset: 0; background: #ffffff;
      pointer-events: none; opacity: 0; z-index: 16;
    }
  </style>
</head>
<body>

  <div id="lobby">
    <h1>SFG: Pocket Strike 3D</h1>
    <p class="sub">Dust 2 (2x2) • To'liq 3D LAN Hotspot FPS</p>
    <div class="card">
      <div class="row-2">
        <div>
          <label>O'yinchi ismi</label>
          <input type="text" id="playerName" maxlength="14" placeholder="Masalan: Sardor" />
        </div>
        <div>
          <label>Xarita</label>
          <select id="mapSelect">
            <option value="dust2" selected>Dust 2 (2x2) 3D</option>
          </select>
        </div>
      </div>
      <div>
        <label>Botlar soni (har bir jamoada)</label>
        <select id="botCount">
          <option value="2" selected>2 vs 2 Bot</option>
          <option value="3">3 vs 3 Bot</option>
          <option value="4">4 vs 4 Bot</option>
          <option value="0">Faqat do'stlar (Botsiz)</option>
        </select>
      </div>
      <label>Jamoani tanlang:</label>
      <div class="team-btns">
        <button class="btn-team btn-sf" onclick="startGame('SF')">🛡️ Special Forces</button>
        <button class="btn-team btn-t" onclick="startGame('T')">🔥 Terrorists</button>
      </div>
      <div id="netStatus">LAN Server tekshirilmoqda...</div>
    </div>
  </div>

  <div id="glCanvas"></div>
  <div id="damageFlash"></div>
  <div id="flashOverlay"></div>
  <div id="sniperScope"></div>
  <div id="roundBanner"></div>

  <div id="crosshair">
    <div class="ch-line" id="chTop"></div>
    <div class="ch-line" id="chBot"></div>
    <div class="ch-line" id="chLeft"></div>
    <div class="ch-line" id="chRight"></div>
  </div>
  <div id="hitmarker"></div>

  <div id="hud">
    <div class="top-bar">
      <canvas id="minimap" width="104" height="104"></canvas>
      <div class="center-top">
        <div class="score-box">
          <span class="sf-score">SF: <span id="scoreSF">0</span></span> |
          <span class="t-score">T: <span id="scoreT">0</span></span>
        </div>
        <div id="buyTimerBadge">🛒 Bozorlik: 30s</div>
      </div>
      <div class="top-right-box">
        <button id="btnSettingsHud" onclick="toggleSettings(true)">⚙️ Nastroyka</button>
        <div id="killFeed"></div>
      </div>
    </div>

    <div class="bottom-stats">
      <span class="hp-val">❤️ <span id="hpText">100</span></span>
      <span class="arm-val">🛡️ <span id="armorText">0</span></span>
      <span class="money-val">$<span id="moneyText">800</span></span>
      <span class="ammo-val">🔫 <span id="weaponName">USP-S</span>: <span id="ammoText">12/48</span></span>
    </div>
  </div>

  <div id="editLayoutBar">
    <span style="font-size:0.82rem; font-weight:700; color:#facc15;">Tugmalarni sudrab joylashtiring:</span>
    <button style="background:#16a34a;" onclick="finishLayoutEdit(true)">✅ Saqlash</button>
    <button style="background:#dc2626;" onclick="resetButtonLayout()">↺ Asl holi</button>
  </div>

  <div class="touch-zone" id="touchZone">
    <div id="joyBase" class="draggable-ctrl"><div id="joyStick"></div></div>
    <button class="act-btn draggable-ctrl" id="btnBuy">🛒<br>BOZOR</button>
    <button class="act-btn draggable-ctrl" id="btnSwitch">🔁<br>QUROL</button>
    <button class="act-btn draggable-ctrl" id="btnGrenade">💣<br><span id="nadeBtnText">GRN (0)</span></button>
    <button class="act-btn draggable-ctrl" id="btnReload">🔄<br>ZARYAD</button>
    <button class="act-btn draggable-ctrl" id="btnScope">🎯<br>PRITSEL</button>
    <button class="act-btn draggable-ctrl" id="btnJump">⬆️<br>SAKRASH</button>
    <button class="act-btn draggable-ctrl" id="btnCrouch">⬇️<br>O'TIRISH</button>
    <button class="act-btn act-fire draggable-ctrl" id="btnFire">🔥<br>OTISH</button>
  </div>

  <!-- Bozorlik (Buy Menu) -->
  <div id="buyMenu">
    <div class="modal-box">
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <h3>🛒 Bozorlik (Baza Do'koni)</h3>
        <span style="color:#facc15; font-weight:800;">$<span id="buyWallet">800</span></span>
      </div>
      <div id="buyStatusText" style="font-size:0.8rem; color:#4ade80;">Bazada turibsiz — xarid qilish ochiq!</div>

      <div class="sec-title">Himoya va Granatalar</div>
      <div class="buy-grid">
        <button class="buy-item" onclick="buyGear('armor')"><span>🛡️ Bronijilet</span><span class="price">$650</span></button>
        <button class="buy-item" onclick="buyGear('helmet')"><span>🪖 Broni + Shlem</span><span class="price">$1000</span></button>
        <button class="buy-item" onclick="buyGrenade('he')"><span>💣 HE Granata</span><span class="price">$300</span></button>
        <button class="buy-item" onclick="buyGrenade('flash')"><span>⚡ Flash (Ko'z oqart.)</span><span class="price">$200</span></button>
        <button class="buy-item" onclick="buyGrenade('smoke')"><span>💨 Smoke (Tutun)</span><span class="price">$300</span></button>
      </div>

      <div class="sec-title">To'pponchalar</div>
      <div class="buy-grid">
        <button class="buy-item" onclick="buyWeapon('glock')"><span>Glock-18</span><span class="price">$200</span></button>
        <button class="buy-item" onclick="buyWeapon('deagle')"><span>Desert Eagle</span><span class="price">$650</span></button>
      </div>

      <div class="sec-title">Avtomat va Snayperlar</div>
      <div class="buy-grid">
        <button class="buy-item" onclick="buyWeapon('mp5')"><span>MP5 SMG</span><span class="price">$1500</span></button>
        <button class="buy-item" onclick="buyWeapon('p90')"><span>P90 Rapid</span><span class="price">$2350</span></button>
        <button class="buy-item" onclick="buyWeapon('m3')"><span>M3 Shotgun</span><span class="price">$1700</span></button>
        <button class="buy-item" onclick="buyWeapon('ak47')"><span>AK-47</span><span class="price">$2700</span></button>
        <button class="buy-item" onclick="buyWeapon('m4a1')"><span>M4A1</span><span class="price">$3100</span></button>
        <button class="buy-item" onclick="buyWeapon('awp')"><span>AWP Snayper</span><span class="price">$4750</span></button>
      </div>

      <button class="close-btn" onclick="toggleBuyMenu(false)">Yopish</button>
    </div>
  </div>

  <!-- Nastroyka (Sozlamalar) -->
  <div id="settingsModal">
    <div class="modal-box">
      <h3>⚙️ O'yin Sozlamalari</h3>

      <div class="set-row">
        <div class="set-head"><span>🔊 Ovoz balandligi</span><span id="volVal">80%</span></div>
        <input type="range" id="volSlider" min="0" max="100" value="80" oninput="updateSettings()" />
      </div>

      <div class="set-row">
        <div class="set-head"><span>🎯 Nishon sezgirligi</span><span id="sensVal">1.0x</span></div>
        <input type="range" id="sensSlider" min="40" max="220" value="100" oninput="updateSettings()" />
      </div>

      <div class="set-row">
        <div class="set-head"><span>🔘 Tugmalar kattaligi</span><span id="scaleVal">100%</span></div>
        <input type="range" id="scaleSlider" min="75" max="135" value="100" oninput="updateSettings()" />
      </div>

      <button class="buy-item" style="justify-content:center; background:#2563eb; border-color:#60a5fa;" onclick="startLayoutEdit()">
        🎛️ Tugmalar joyini o'zgartirish (Sudrab qo'yish)
      </button>

      <button class="close-btn" onclick="toggleSettings(false)">Saqlash va Yopish</button>
    </div>
  </div>

  <script src="three.min.js"></script>
  <script src="game.js"></script>
</body>
</html>
"""


# 4. To'liq Three.js 3D o'yin mantiqi (game.js)
GAME_JS = r"""
// Dust 2 (2x2) 3D xaritasi: 22x22 (1 katak = 2.5 metr)
// 1 = Baland qumtosh devor, 2 = Yog'och quti (ustiga sakrash mumkin), 3 = Yashil konteyner, 4 = Dubl eshik
const TILE = 2.5;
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
  SF: { gx: 3.0, gz: 2.5, yaw: -0.5, radius: 3.8 * TILE },
  T:  { gx: 18.5, gz: 19.5, yaw: 2.6, radius: 3.8 * TILE }
};

const WEAPONS = {
  knife:  { name: "Pichoq",   dmg: 55,  rate: 380,  range: 3.2, clip: 1,  reserve: 1,   auto: false, zoom: 1.0,  pellets: 1, spread: 0 },
  glock:  { name: "Glock-18", dmg: 26,  rate: 220,  range: 42,  clip: 20, reserve: 80,  auto: false, zoom: 1.3,  pellets: 1, spread: 0.015 },
  usp:    { name: "USP-S",    dmg: 30,  rate: 240,  range: 45,  clip: 12, reserve: 48,  auto: false, zoom: 1.3,  pellets: 1, spread: 0.012 },
  deagle: { name: "Deagle",   dmg: 54,  rate: 340,  range: 50,  clip: 7,  reserve: 35,  auto: false, zoom: 1.4,  pellets: 1, spread: 0.012 },
  mp5:    { name: "MP5",      dmg: 23,  rate: 105,  range: 40,  clip: 30, reserve: 90,  auto: true,  zoom: 1.45, pellets: 1, spread: 0.025 },
  p90:    { name: "P90",      dmg: 21,  rate: 85,   range: 38,  clip: 50, reserve: 100, auto: true,  zoom: 1.4,  pellets: 1, spread: 0.032 },
  m3:     { name: "M3 Shot",  dmg: 20,  rate: 750,  range: 24,  clip: 8,  reserve: 32,  auto: false, zoom: 1.2,  pellets: 6, spread: 0.09 },
  ak47:   { name: "AK-47",    dmg: 36,  rate: 130,  range: 58,  clip: 30, reserve: 90,  auto: true,  zoom: 1.6,  pellets: 1, spread: 0.02 },
  m4a1:   { name: "M4A1",     dmg: 33,  rate: 115,  range: 58,  clip: 30, reserve: 90,  auto: true,  zoom: 1.65, pellets: 1, spread: 0.016 },
  awp:    { name: "AWP",      dmg: 115, rate: 1150, range: 80,  clip: 5,  reserve: 20,  auto: false, zoom: 3.5,  pellets: 1, spread: 0.001 }
};

let scene, camera, renderer;
let wallMeshes = [];
let boxTops = []; // Qutilar ustiga sakrash uchun
let weaponHolder, muzzleMesh;
let ws = null;
let myId = "local_" + Math.floor(Math.random() * 9999);
let gameStarted = false;
let audioCtx = null;

const settings = { volume: 0.8, sens: 1.0, scale: 1.0 };

const player = {
  name: "O'yinchi",
  team: "SF",
  x: 7.5, y: 0, z: 6.25,
  yaw: 0, pitch: 0,
  vy: 0, grounded: true, crouching: false,
  hp: 100, armor: 0, helmet: false, money: 800,
  inventory: ["knife", "usp"],
  currentIdx: 1,
  ammo: {},
  grenades: [],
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
let activeGrenades = [];
let smokeClouds = [];
let tracers = [];
let buyTimeLeft = 30;
let roundEnding = false;
let flashBlindAlpha = 0;

// Protsessual 3D teksturalar
function makeCanvasTex(drawFn, repeatX = 1, repeatY = 1) {
  const c = document.createElement("canvas");
  c.width = 256; c.height = 256;
  drawFn(c.getContext("2d"));
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  return tex;
}

function initThree() {
  scene = new THREE.Scene();
  scene.background = new THREE.Color(0x87ceeb);
  scene.fog = new THREE.Fog(0xd4b88c, 18, 65);

  camera = new THREE.PerspectiveCamera(72, window.innerWidth / window.innerHeight, 0.1, 120);
  camera.rotation.order = "YXZ";

  renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.setSize(window.innerWidth, window.innerHeight);
  document.getElementById("glCanvas").appendChild(renderer.domElement);

  // Yorug'lik (Quyosh + Atrof yorug'ligi)
  const amb = new THREE.AmbientLight(0xfff5e4, 0.72);
  scene.add(amb);
  const sun = new THREE.DirectionalLight(0xfff0d4, 0.85);
  sun.position.set(25, 45, 20);
  scene.add(sun);

  // Dust 2 Qumli yer
  const groundTex = makeCanvasTex((g) => {
    g.fillStyle = "#c8a46e"; g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 900; i++) {
      g.fillStyle = i % 2 === 0 ? "rgba(140,100,50,0.22)" : "rgba(245,220,180,0.2)";
      g.fillRect(Math.random() * 256, Math.random() * 256, 4, 4);
    }
  }, 22, 22);
  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(MAP[0].length * TILE, MAP.length * TILE),
    new THREE.MeshLambertMaterial({ map: groundTex })
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.set((MAP[0].length * TILE) / 2, 0, (MAP.length * TILE) / 2);
  scene.add(ground);

  // Teksturalar
  const sandWallTex = makeCanvasTex((g) => {
    g.fillStyle = "#d2b079"; g.fillRect(0, 0, 256, 256);
    g.fillStyle = "#b58d52";
    for (let y = 0; y < 256; y += 32) {
      g.fillRect(0, y, 256, 3);
      const off = (y / 32) % 2 === 0 ? 0 : 32;
      for (let x = off; x < 256; x += 64) g.fillRect(x, y, 3, 32);
    }
    g.fillStyle = "rgba(85, 58, 24, 0.28)";
    g.fillRect(0, 210, 256, 46);
  }, 1, 1);

  const crateTex = makeCanvasTex((g) => {
    g.fillStyle = "#9c6631"; g.fillRect(0, 0, 256, 256);
    g.strokeStyle = "#4a2c11"; g.lineWidth = 14;
    g.strokeRect(7, 7, 242, 242);
    g.beginPath(); g.moveTo(0, 0); g.lineTo(256, 256); g.moveTo(256, 0); g.lineTo(0, 256); g.stroke();
  });

  const containerTex = makeCanvasTex((g) => {
    g.fillStyle = "#2f4f2f"; g.fillRect(0, 0, 256, 256);
    g.fillStyle = "#1b331b";
    for (let x = 8; x < 256; x += 18) g.fillRect(x, 0, 6, 256);
  });

  const doorTex = makeCanvasTex((g) => {
    g.fillStyle = "#6b4226"; g.fillRect(0, 0, 256, 256);
    g.fillStyle = "#3b210e";
    g.fillRect(122, 0, 12, 256);
    g.fillRect(0, 48, 256, 12);
    g.fillRect(0, 196, 256, 12);
  });

  const matWall = new THREE.MeshLambertMaterial({ map: sandWallTex });
  const matCrate = new THREE.MeshLambertMaterial({ map: crateTex });
  const matCont = new THREE.MeshLambertMaterial({ map: containerTex });
  const matDoor = new THREE.MeshLambertMaterial({ map: doorTex });

  // Xarita 3D bloklarini qurish
  for (let gz = 0; gz < MAP.length; gz++) {
    for (let gx = 0; gx < MAP[0].length; gx++) {
      const cell = MAP[gz][gx];
      if (cell === 0) continue;
      const wx = (gx + 0.5) * TILE;
      const wz = (gz + 0.5) * TILE;

      if (cell === 1) {
        const h = 4.2;
        const m = new THREE.Mesh(new THREE.BoxGeometry(TILE, h, TILE), matWall);
        m.position.set(wx, h / 2, wz);
        scene.add(m);
        wallMeshes.push(m);
      } else if (cell === 2) {
        // Yog'och quti (balandligi 1.35m — ustiga sakrab chiqish mumkin!)
        const h = 1.35;
        const m = new THREE.Mesh(new THREE.BoxGeometry(TILE * 0.88, h, TILE * 0.88), matCrate);
        m.position.set(wx, h / 2, wz);
        scene.add(m);
        wallMeshes.push(m);
        boxTops.push({ minX: wx - TILE * 0.44, maxX: wx + TILE * 0.44, minZ: wz - TILE * 0.44, maxZ: wz + TILE * 0.44, topY: h });
      } else if (cell === 3) {
        const h = 2.8;
        const m = new THREE.Mesh(new THREE.BoxGeometry(TILE, h, TILE), matCont);
        m.position.set(wx, h / 2, wz);
        scene.add(m);
        wallMeshes.push(m);
      } else if (cell === 4) {
        const h = 3.6;
        const m = new THREE.Mesh(new THREE.BoxGeometry(TILE, h, TILE * 0.35), matDoor);
        m.position.set(wx, h / 2, wz);
        scene.add(m);
        wallMeshes.push(m);
      }
    }
  }

  // Baza (Bozorlik hududi) halqalari
  const addBaseRing = (team, colorHex) => {
    const sp = SPAWNS[team];
    const ring = new THREE.Mesh(
      new THREE.RingGeometry(sp.radius - 0.25, sp.radius, 36),
      new THREE.MeshBasicMaterial({ color: colorHex, side: THREE.DoubleSide })
    );
    ring.rotation.x = -Math.PI / 2;
    ring.position.set(sp.gx * TILE, 0.03, sp.gz * TILE);
    scene.add(ring);
  };
  addBaseRing("SF", 0x3b82f6);
  addBaseRing("T", 0xef4444);

  // 1-shaxs qo'ldagi 3D qurol ushlagichi
  weaponHolder = new THREE.Group();
  weaponHolder.position.set(0.28, -0.24, -0.45);
  camera.add(weaponHolder);
  scene.add(camera);
  buildFirstPersonWeaponMesh("usp");
}

// Qo'ldagi haqiqiy 3D qurol modelini yasash
function buildFirstPersonWeaponMesh(wKey) {
  while (weaponHolder.children.length > 0) {
    weaponHolder.remove(weaponHolder.children[0]);
  }

  const matDark = new THREE.MeshLambertMaterial({ color: 0x1e293b });
  const matMetal = new THREE.MeshLambertMaterial({ color: 0x64748b });
  const matWood = new THREE.MeshLambertMaterial({ color: 0x78350f });
  const matGreen = new THREE.MeshLambertMaterial({ color: 0x166534 });
  const matChrome = new THREE.MeshLambertMaterial({ color: 0xe2e8f0 });
  const matSkin = new THREE.MeshLambertMaterial({ color: 0xd99b66 });

  // O'ng qo'l
  const hand = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.08, 0.22), matSkin);
  hand.position.set(0.02, -0.06, 0.14);
  weaponHolder.add(hand);

  if (wKey === "knife") {
    const hilt = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.04, 0.12), matDark);
    const blade = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.035, 0.22), matChrome);
    blade.position.set(0, 0.005, -0.16);
    weaponHolder.add(hilt, blade);
  } else if (wKey === "glock" || wKey === "usp" || wKey === "deagle") {
    const slideMat = wKey === "deagle" ? matChrome : matDark;
    const slide = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.055, 0.24), slideMat);
    const grip = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.11, 0.055), matDark);
    grip.position.set(0, -0.06, 0.07);
    grip.rotation.x = 0.22;
    weaponHolder.add(slide, grip);
    if (wKey === "usp") {
      const silencer = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.16, 10), matMetal);
      silencer.rotation.x = Math.PI / 2;
      silencer.position.set(0, 0.005, -0.19);
      weaponHolder.add(silencer);
    }
  } else if (wKey === "ak47") {
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.055, 0.075, 0.36), matDark);
    const wood = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.06, 0.20), matWood);
    wood.position.set(0, 0, -0.24);
    const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.24, 8), matMetal);
    barrel.rotation.x = Math.PI / 2;
    barrel.position.set(0, 0.015, -0.42);
    const mag = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.16, 0.065), matWood);
    mag.position.set(0, -0.10, -0.06);
    mag.rotation.x = -0.28;
    weaponHolder.add(body, wood, barrel, mag);
  } else if (wKey === "awp") {
    const chassis = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.08, 0.45), matGreen);
    const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.016, 0.45, 10), matDark);
    barrel.rotation.x = Math.PI / 2;
    barrel.position.set(0, 0.02, -0.42);
    const scope = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.026, 0.26, 12), matDark);
    scope.rotation.x = Math.PI / 2;
    scope.position.set(0, 0.075, -0.05);
    weaponHolder.add(chassis, barrel, scope);
  } else {
    // M4A1, MP5, P90, M3
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.058, 0.08, 0.42), matDark);
    const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.013, 0.013, 0.28, 8), matMetal);
    barrel.rotation.x = Math.PI / 2;
    barrel.position.set(0, 0.015, -0.32);
    const sight = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.045, 0.09), matMetal);
    sight.position.set(0, 0.06, -0.02);
    weaponHolder.add(body, barrel, sight);
  }

  // O'q chaqnashi (Muzzle Flash)
  muzzleMesh = new THREE.Mesh(
    new THREE.SphereGeometry(0.09, 8, 8),
    new THREE.MeshBasicMaterial({ color: 0xfacc15, transparent: true, opacity: 0.9 })
  );
  muzzleMesh.position.set(0, 0.02, -0.55);
  muzzleMesh.visible = false;
  weaponHolder.add(muzzleMesh);
}

// Haqiqiy 3D askar modeli yaratish (Botlar va Do'stlar uchun)
function createSoldier3D(name, team) {
  const isSF = team === "SF";
  const group = new THREE.Group();

  const matCloth = new THREE.MeshLambertMaterial({ color: isSF ? 0x1d4ed8 : 0x92400e });
  const matVest = new THREE.MeshLambertMaterial({ color: isSF ? 0x0f172a : 0x292524 });
  const matPants = new THREE.MeshLambertMaterial({ color: isSF ? 0x1e293b : 0x57534e });
  const matSkin = new THREE.MeshLambertMaterial({ color: 0xe0a976 });
  const matGun = new THREE.MeshLambertMaterial({ color: 0x111827 });

  // Oyoqlar
  const legGeo = new THREE.BoxGeometry(0.18, 0.72, 0.20);
  const leftLeg = new THREE.Mesh(legGeo, matPants);
  leftLeg.position.set(-0.14, 0.36, 0);
  const rightLeg = new THREE.Mesh(legGeo, matPants);
  rightLeg.position.set(0.14, 0.36, 0);
  group.add(leftLeg, rightLeg);

  // Tana va Bronijilet
  const bodyGroup = new THREE.Group();
  bodyGroup.position.set(0, 1.05, 0);
  const torso = new THREE.Mesh(new THREE.BoxGeometry(0.50, 0.66, 0.28), matCloth);
  const vest = new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.54, 0.32), matVest);
  vest.position.set(0, 0.02, 0);
  bodyGroup.add(torso, vest);

  // Qo'llar va 3D avtomat
  const armGeo = new THREE.BoxGeometry(0.15, 0.52, 0.16);
  const leftArm = new THREE.Mesh(armGeo, matCloth);
  leftArm.position.set(-0.34, 0.05, 0.12);
  leftArm.rotation.x = -0.8;
  const rightArm = new THREE.Mesh(armGeo, matCloth);
  rightArm.position.set(0.34, 0.05, 0.12);
  rightArm.rotation.x = -0.8;

  const rifle = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.12, 0.75), matGun);
  rifle.position.set(0.12, -0.05, 0.38);
  bodyGroup.add(leftArm, rightArm, rifle);

  // Bosh (Headshot hitboxi uchun alohida mesh)
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.18, 12, 12), isSF ? matSkin : matVest);
  head.position.set(0, 0.50, 0);
  head.userData.isHead = true;

  if (isSF) {
    const helmet = new THREE.Mesh(new THREE.SphereGeometry(0.20, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.55), matVest);
    helmet.position.set(0, 0.52, 0);
    const visor = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.08, 0.12), new THREE.MeshBasicMaterial({ color: 0x38bdf8 }));
    visor.position.set(0, 0.51, 0.15);
    bodyGroup.add(helmet, visor);
  } else {
    const band = new THREE.Mesh(new THREE.CylinderGeometry(0.19, 0.19, 0.06, 12), new THREE.MeshBasicMaterial({ color: 0xdc2626 }));
    band.position.set(0, 0.56, 0);
    bodyGroup.add(band);
  }
  bodyGroup.add(head);
  group.add(bodyGroup);

  // Tepasidagi ism va jon yozuvi (Sprite)
  const labelCanvas = document.createElement("canvas");
  labelCanvas.width = 256; labelCanvas.height = 64;
  const lctx = labelCanvas.getContext("2d");
  const labelTex = new THREE.CanvasTexture(labelCanvas);
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: labelTex, transparent: true }));
  sprite.position.set(0, 2.05, 0);
  sprite.scale.set(1.6, 0.4, 1);
  group.add(sprite);

  const updateLabel = (hp) => {
    lctx.clearRect(0, 0, 256, 64);
    lctx.fillStyle = "rgba(0,0,0,0.6)";
    lctx.fillRect(28, 6, 200, 44);
    lctx.fillStyle = "#fff";
    lctx.font = "bold 20px sans-serif";
    lctx.textAlign = "center";
    lctx.fillText(name, 128, 28);
    lctx.fillStyle = isSF ? "#3b82f6" : "#ef4444";
    lctx.fillRect(48, 36, 160 * Math.max(0, hp / 100), 8);
    labelTex.needsUpdate = true;
  };
  updateLabel(100);

  scene.add(group);
  return { group, leftLeg, rightLeg, bodyGroup, head, torso, vest, updateLabel };
}

// Ovoz sintezatori
function playSound(type) {
  if (settings.volume <= 0.01) return;
  if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  if (audioCtx.state === "suspended") audioCtx.resume();

  const vol = settings.volume;
  const now = audioCtx.currentTime;
  const osc = audioCtx.createOscillator();
  const gain = audioCtx.createGain();

  const cfg = {
    shoot:    { t: "sawtooth", f1: 185, f2: 35,  d: 0.14, v: 0.32 },
    awp:      { t: "sawtooth", f1: 140, f2: 24,  d: 0.35, v: 0.45 },
    reload:   { t: "triangle", f1: 520, f2: 780, d: 0.22, v: 0.18 },
    headshot: { t: "sine",     f1: 1350,f2: 620, d: 0.15, v: 0.35 },
    hit:      { t: "sine",     f1: 880, f2: 880, d: 0.08, v: 0.20 },
    explode:  { t: "square",   f1: 95,  f2: 18,  d: 0.55, v: 0.50 },
    flash:    { t: "sine",     f1: 2600,f2: 2400,d: 1.60, v: 0.26 },
    step:     { t: "triangle", f1: 110, f2: 90,  d: 0.05, v: 0.07 }
  }[type] || { t: "sine", f1: 440, f2: 440, d: 0.1, v: 0.2 };

  osc.type = cfg.t;
  osc.frequency.setValueAtTime(cfg.f1, now);
  osc.frequency.exponentialRampToValueAtTime(cfg.f2, now + cfg.d);
  gain.gain.setValueAtTime(cfg.v * vol, now);
  gain.gain.exponentialRampToValueAtTime(0.001, now + cfg.d + 0.01);
  osc.connect(gain); gain.connect(audioCtx.destination);
  osc.start(now); osc.stop(now + cfg.d + 0.02);
}

// LAN WebSocket tarmog'i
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
        (msg.players || []).forEach(p => { if (p.id !== myId) upsertRemotePlayer(p); });
      } else if (msg.type === "state" && msg.id !== myId) {
        upsertRemotePlayer(msg);
      } else if (msg.type === "leave") {
        if (remotePlayers[msg.id]) {
          scene.remove(remotePlayers[msg.id].mesh.group);
          delete remotePlayers[msg.id];
        }
      } else if (msg.type === "hit" && msg.targetId === myId) {
        takeDamage(msg.damage, msg.attackerName, msg.attackerTeam, msg.headshot);
      } else if (msg.type === "kill") {
        addKillFeed(msg.killer, msg.victim, msg.team, msg.headshot);
      } else if (msg.type === "grenade") {
        spawnGrenade3D(msg.gType, msg.x, msg.y, msg.z, msg.vx, msg.vy, msg.vz, msg.ownerTeam, msg.ownerName, false);
      } else if (msg.type === "round_win") {
        handleRoundWin(msg.winner, false);
      }
    };
  } catch (e) {
    statusEl.textContent = "⚠️ Offline rejim";
  }
}

function upsertRemotePlayer(data) {
  let rp = remotePlayers[data.id];
  if (!rp) {
    rp = { ...data, mesh: createSoldier3D(data.name || "Do'st", data.team || "SF") };
    remotePlayers[data.id] = rp;
  } else {
    Object.assign(rp, data);
  }
  rp.mesh.group.visible = rp.hp > 0;
  rp.mesh.group.position.set(rp.x, rp.y || 0, rp.z);
  rp.mesh.group.rotation.y = rp.yaw || 0;
  rp.mesh.bodyGroup.position.y = rp.crouch ? 0.72 : 1.05;
  const st = Math.sin(rp.walkPhase || 0) * 0.5;
  rp.mesh.leftLeg.rotation.x = st;
  rp.mesh.rightLeg.rotation.x = -st;
  rp.mesh.updateLabel(rp.hp);
}

function sendNet(obj) {
  if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(obj));
}

function getSpawnPoint(team) {
  const sp = SPAWNS[team];
  for (let i = 0; i < 15; i++) {
    const x = (sp.gx + (Math.random() - 0.5) * 2.4) * TILE;
    const z = (sp.gz + (Math.random() - 0.5) * 2.4) * TILE;
    if (!collidesHorizontal(x, z, 0)) return { x, z, yaw: sp.yaw };
  }
  return { x: sp.gx * TILE, z: sp.gz * TILE, yaw: sp.yaw };
}

function isInBuyZone() {
  const sp = SPAWNS[player.team];
  return Math.hypot(player.x - sp.gx * TILE, player.z - sp.gz * TILE) <= sp.radius;
}

function spawnBots(perTeam) {
  for (const b of bots) scene.remove(b.mesh.group);
  bots = [];
  const namesSF = ["Alpha", "Bravo", "Ghost", "Viper"];
  const namesT  = ["Cobra", "Shadow", "Raptor", "Titan"];
  for (let i = 0; i < perTeam; i++) {
    const s1 = getSpawnPoint("SF");
    const n1 = namesSF[i % 4] + " (Bot)";
    bots.push({
      id: "bot_sf_" + i, name: n1, team: "SF",
      x: s1.x, y: 0, z: s1.z, yaw: s1.yaw, hp: 100, cooldown: 0, walkPhase: Math.random() * 6,
      mesh: createSoldier3D(n1, "SF")
    });
    const s2 = getSpawnPoint("T");
    const n2 = namesT[i % 4] + " (Bot)";
    bots.push({
      id: "bot_t_" + i, name: n2, team: "T",
      x: s2.x, y: 0, z: s2.z, yaw: s2.yaw, hp: 100, cooldown: 0, walkPhase: Math.random() * 6,
      mesh: createSoldier3D(n2, "T")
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
  buildFirstPersonWeaponMesh(player.inventory[1]);

  const botNum = parseInt(document.getElementById("botCount").value, 10);
  spawnBots(botNum);
  resetRoundPositions();

  document.getElementById("lobby").style.display = "none";
  document.getElementById("hud").style.display = "block";
  document.getElementById("touchZone").style.display = "block";
  gameStarted = true;
  loadButtonLayout();
  updateHUD();
  requestAnimationFrame(gameLoop);
}

function resetRoundPositions() {
  const sp = getSpawnPoint(player.team);
  player.x = sp.x; player.y = 0; player.z = sp.z;
  player.yaw = sp.yaw; player.pitch = 0;
  player.vy = 0; player.grounded = true; player.crouching = false; player.scoped = false;
  player.hp = 100;
  buyTimeLeft = 30;
  roundEnding = false;

  document.getElementById("sniperScope").style.display = "none";
  document.getElementById("crosshair").style.display = "block";
  weaponHolder.visible = true;

  for (const g of activeGrenades) scene.remove(g.mesh);
  activeGrenades = [];
  for (const sm of smokeClouds) scene.remove(sm.mesh);
  smokeClouds = [];

  for (const b of bots) {
    const bsp = getSpawnPoint(b.team);
    b.x = bsp.x; b.y = 0; b.z = bsp.z; b.yaw = bsp.yaw; b.hp = 100;
    b.mesh.group.visible = true;
    b.mesh.group.rotation.z = 0;
    b.mesh.group.position.set(b.x, 0, b.z);
    b.mesh.updateLabel(100);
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

window.addEventListener("resize", () => {
  if (!camera || !renderer) return;
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// Fizika va to'qnashuvlar (Qutilar ustiga sakrash bilan)
function getFloorHeightAt(x, z, currentY) {
  let floor = 0;
  for (const box of boxTops) {
    if (x >= box.minX - 0.3 && x <= box.maxX + 0.3 && z >= box.minZ - 0.3 && z <= box.maxZ + 0.3) {
      if (currentY >= box.topY - 0.25) {
        floor = Math.max(floor, box.topY);
      }
    }
  }
  return floor;
}

function collidesHorizontal(x, z, footY) {
  const pad = 0.42;
  const checkPts = [
    [x - pad, z - pad], [x + pad, z - pad],
    [x - pad, z + pad], [x + pad, z + pad]
  ];
  for (const [px, pz] of checkPts) {
    const gx = Math.floor(px / TILE);
    const gz = Math.floor(pz / TILE);
    if (gz < 0 || gz >= MAP.length || gx < 0 || gx >= MAP[0].length) return true;
    const cell = MAP[gz][gx];
    if (cell === 1 || cell === 3 || cell === 4) return true;
    if (cell === 2 && footY < 1.15) return true; // Qutidan baland sakrasa ustiga chiqadi
  }
  return false;
}

function moveBody3D(ent, dx, dz) {
  if (!collidesHorizontal(ent.x + dx, ent.z, ent.y || 0)) ent.x += dx;
  if (!collidesHorizontal(ent.x, ent.z + dz, ent.y || 0)) ent.z += dz;
}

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

document.getElementById("glCanvas").addEventListener("click", () => {
  if (gameStarted && !layoutEditMode && document.pointerLockElement !== renderer.domElement && !("ontouchstart" in window)) {
    renderer.domElement.requestPointerLock?.();
  }
});
window.addEventListener("mousemove", (e) => {
  if (document.pointerLockElement === renderer.domElement) {
    const w = WEAPONS[player.inventory[player.currentIdx]];
    const zf = player.scoped ? (1 / w.zoom) : 1;
    player.yaw -= e.movementX * 0.0025 * settings.sens * zf;
    player.pitch = Math.max(-1.2, Math.min(1.2, player.pitch - e.movementY * 0.0022 * settings.sens * zf));
  }
});
window.addEventListener("mousedown", (e) => {
  if (document.pointerLockElement === renderer.domElement) {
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
  joyTouchId = e.changedTouches[0].identifier;
  updateJoystick(e.changedTouches[0]);
});
joyBase.addEventListener("touchmove", (e) => {
  if (layoutEditMode) return;
  e.preventDefault();
  for (const t of e.changedTouches) if (t.identifier === joyTouchId) updateJoystick(t);
});
const resetJoy = (e) => {
  for (const t of e.changedTouches) {
    if (t.identifier === joyTouchId) {
      joyTouchId = null; joyVec = { x: 0, y: 0 };
      joyStick.style.transform = "translate(0px, 0px)";
    }
  }
};
joyBase.addEventListener("touchend", resetJoy);
joyBase.addEventListener("touchcancel", resetJoy);

function updateJoystick(t) {
  const rect = joyBase.getBoundingClientRect();
  let dx = t.clientX - (rect.left + rect.width / 2);
  let dy = t.clientY - (rect.top + rect.height / 2);
  const dist = Math.hypot(dx, dy);
  const maxR = 36;
  if (dist > maxR) { dx = (dx / dist) * maxR; dy = (dy / dist) * maxR; }
  joyStick.style.transform = `translate(${dx}px, ${dy}px)`;
  joyVec = { x: dx / maxR, y: dy / maxR };
}

// Ekranni surib atrofga qarash (3D Yaw + Pitch)
let lookTouchId = null, lastLookX = 0, lastLookY = 0;
const glEl = document.getElementById("glCanvas");
glEl.addEventListener("touchstart", (e) => {
  if (layoutEditMode) return;
  for (const t of e.changedTouches) {
    if (lookTouchId === null) {
      lookTouchId = t.identifier;
      lastLookX = t.clientX;
      lastLookY = t.clientY;
    }
  }
});
glEl.addEventListener("touchmove", (e) => {
  if (layoutEditMode) return;
  for (const t of e.changedTouches) {
    if (t.identifier === lookTouchId) {
      const dx = t.clientX - lastLookX;
      const dy = t.clientY - lastLookY;
      lastLookX = t.clientX;
      lastLookY = t.clientY;
      const w = WEAPONS[player.inventory[player.currentIdx]];
      const zf = player.scoped ? (1 / w.zoom) : 1;
      player.yaw -= dx * 0.0052 * settings.sens * zf;
      player.pitch = Math.max(-1.2, Math.min(1.2, player.pitch - dy * 0.0042 * settings.sens * zf));
    }
  }
});
glEl.addEventListener("touchend", (e) => {
  for (const t of e.changedTouches) if (t.identifier === lookTouchId) lookTouchId = null;
});

// Mobil tugmalar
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
    player.vy = 6.2;
    player.grounded = false;
    player.crouching = false;
  }
}

function toggleCrouch() {
  if (player.grounded) player.crouching = !player.crouching;
}

function switchWeapon(idx) {
  if (idx >= 0 && idx < player.inventory.length) {
    player.currentIdx = idx;
    setScopeState(false);
    buildFirstPersonWeaponMesh(player.inventory[idx]);
    updateHUD();
  }
}

function setScopeState(state) {
  const wKey = player.inventory[player.currentIdx];
  if (wKey === "knife") state = false;
  player.scoped = state;
  const w = WEAPONS[wKey];
  camera.fov = state ? (72 / w.zoom) : 72;
  camera.updateProjectionMatrix();

  const isAwp = state && wKey === "awp";
  document.getElementById("sniperScope").style.display = isAwp ? "block" : "none";
  document.getElementById("crosshair").style.display = isAwp ? "none" : "block";
  weaponHolder.visible = !isAwp;
  weaponHolder.position.x = state ? 0.0 : 0.28;
}

function toggleScope() {
  setScopeState(!player.scoped);
}

// Bozorlik
function canBuyNow() {
  if (buyTimeLeft <= 0) return { ok: false, msg: "⏳ 30 soniyalik bozorlik vaqti tugadi!" };
  if (!isInBuyZone()) return { ok: false, msg: "📍 Bozorlik qilish uchun o'z bazangizga (halqa ichiga) qayting!" };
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
  player.ammo[wKey] = [WEAPONS[wKey].clip, WEAPONS[wKey].reserve];
  setScopeState(false);
  buildFirstPersonWeaponMesh(wKey);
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
  const dir = new THREE.Vector3(0, 0, -1).applyEuler(camera.rotation);
  const vx = dir.x * 13;
  const vy = dir.y * 13 + 3.8;
  const vz = dir.z * 13;
  spawnGrenade3D(gType, camera.position.x, camera.position.y - 0.1, camera.position.z, vx, vy, vz, player.team, player.name, true);
  sendNet({ type: "grenade", gType, x: camera.position.x, y: camera.position.y, z: camera.position.z, vx, vy, vz, ownerTeam: player.team, ownerName: player.name });
}

function spawnGrenade3D(gType, x, y, z, vx, vy, vz, ownerTeam, ownerName, isMine) {
  const col = gType === "he" ? 0x166534 : (gType === "flash" ? 0xf8fafc : 0x64748b);
  const mesh = new THREE.Mesh(
    new THREE.CylinderGeometry(0.06, 0.06, 0.16, 10),
    new THREE.MeshLambertMaterial({ color: col })
  );
  mesh.position.set(x, y, z);
  scene.add(mesh);
  activeGrenades.push({ gType, mesh, vx, vy, vz, timer: 2.0, ownerTeam, ownerName, isMine });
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
    setScopeState(false);
    playSound("reload");
    updateHUD();
  }
}

// 3D Raycaster bilan otish va Headshot aniqlash
const raycaster = new THREE.Raycaster();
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
  player.recoil = wKey === "awp" ? 0.12 : 0.05;
  if (muzzleMesh && wKey !== "knife") {
    muzzleMesh.visible = true;
    setTimeout(() => { if (muzzleMesh) muzzleMesh.visible = false; }, 55);
  }
  playSound(wKey === "awp" ? "awp" : "shoot");
  updateHUD();
  if (!w.auto) firing = false;

  // Dushman 3D meshlarini yig'ish
  const enemyTargets = [];
  for (const b of bots) {
    if (b.hp > 0 && b.team !== player.team) {
      enemyTargets.push({ obj: b.mesh.head, ent: b, isBot: true, isHead: true });
      enemyTargets.push({ obj: b.mesh.torso, ent: b, isBot: true, isHead: false });
      enemyTargets.push({ obj: b.mesh.vest, ent: b, isBot: true, isHead: false });
    }
  }
  for (const rp of Object.values(remotePlayers)) {
    if (rp.hp > 0 && rp.team !== player.team) {
      enemyTargets.push({ obj: rp.mesh.head, ent: rp, isBot: false, isHead: true });
      enemyTargets.push({ obj: rp.mesh.torso, ent: rp, isBot: false, isHead: false });
    }
  }

  for (let p = 0; p < w.pellets; p++) {
    const spreadScale = player.crouching ? 0.5 : 1.0;
    const sx = (Math.random() - 0.5) * w.spread * spreadScale;
    const sy = (Math.random() - 0.5) * w.spread * spreadScale;
    raycaster.setFromCamera(new THREE.Vector2(sx, sy), camera);
    raycaster.far = w.range;

    const wallHits = raycaster.intersectObjects(wallMeshes, false);
    const maxDist = wallHits.length > 0 ? wallHits[0].distance : w.range;

    // Uchqun effekti
    if (wallHits.length > 0 && wKey !== "knife") {
      const sp = new THREE.Mesh(
        new THREE.SphereGeometry(0.06, 6, 6),
        new THREE.MeshBasicMaterial({ color: 0xfacc15 })
      );
      sp.position.copy(wallHits[0].point);
      scene.add(sp);
      tracers.push({ mesh: sp, life: 0.25 });
    }

    const meshesOnly = enemyTargets.map(t => t.obj);
    const hits = raycaster.intersectObjects(meshesOnly, false);
    if (hits.length > 0 && hits[0].distance <= maxDist) {
      const hitInfo = enemyTargets.find(t => t.obj === hits[0].object);
      if (hitInfo) {
        const isHeadshot = (wKey !== "knife" && hitInfo.isHead);
        const dmg = Math.round(w.dmg * (isHeadshot ? 2.5 : 1.0));
        showHitmarker(isHeadshot);
        playSound(isHeadshot ? "headshot" : "hit");

        if (hitInfo.isBot) {
          const bot = hitInfo.ent;
          if (bot.hp > 0) {
            bot.hp -= dmg;
            bot.mesh.updateLabel(bot.hp);
            if (bot.hp <= 0) {
              bot.mesh.group.rotation.z = Math.PI / 2;
              bot.mesh.group.position.y = 0.25;
              onEnemyKilled(bot.name, isHeadshot);
              checkRoundEnd();
            }
          }
        } else {
          sendNet({ type: "hit", targetId: hitInfo.ent.id, damage: dmg, attackerName: player.name, attackerTeam: player.team, headshot: isHeadshot });
          if (hitInfo.ent.hp - dmg <= 0) onEnemyKilled(hitInfo.ent.name, isHeadshot);
        }
      }
    }
  }
}

function showHitmarker(isHead) {
  const hm = document.getElementById("hitmarker");
  hm.className = isHead ? "head" : "";
  hm.style.display = "block";
  clearTimeout(hm._t);
  hm._t = setTimeout(() => { hm.style.display = "none"; }, 180);
}

function onEnemyKilled(victimName, headshot) {
  player.money += headshot ? 450 : 300;
  addKillFeed(player.name, victimName, player.team, headshot);
  sendNet({ type: "kill", killer: player.name, victim: victimName, team: player.team, headshot });
  updateHUD();
}

function takeDamage(dmg, attackerName, attackerTeam, headshot) {
  if (player.hp <= 0 || roundEnding) return;
  let actual = dmg;
  if (headshot && player.helmet) actual = Math.round(dmg * 0.55);
  else if (!headshot && player.armor > 0) actual = Math.round(dmg * 0.65);

  if (player.armor > 0) {
    player.armor = Math.max(0, player.armor - Math.round(dmg * 0.4));
    if (player.armor === 0) player.helmet = false;
  }

  player.hp = Math.max(0, player.hp - actual);
  const flash = document.getElementById("damageFlash");
  flash.style.opacity = "1";
  setTimeout(() => { flash.style.opacity = "0"; }, 150);
  updateHUD();

  if (player.hp <= 0) {
    setScopeState(false);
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

// Granatalar fizikasi
function updateGrenades(dt) {
  for (let i = activeGrenades.length - 1; i >= 0; i--) {
    const g = activeGrenades[i];
    g.timer -= dt;
    g.vy -= 14 * dt;
    const p = g.mesh.position;
    if (!collidesHorizontal(p.x + g.vx * dt, p.z, p.y)) p.x += g.vx * dt; else g.vx *= -0.5;
    if (!collidesHorizontal(p.x, p.z + g.vz * dt, p.y)) p.z += g.vz * dt; else g.vz *= -0.5;
    p.y += g.vy * dt;
    if (p.y < 0.12) { p.y = 0.12; g.vy *= -0.45; g.vx *= 0.75; g.vz *= 0.75; }

    if (g.timer <= 0) {
      scene.remove(g.mesh);
      activeGrenades.splice(i, 1);
      if (g.gType === "he") {
        playSound("explode");
        const boom = new THREE.Mesh(
          new THREE.SphereGeometry(2.2, 12, 12),
          new THREE.MeshBasicMaterial({ color: 0xf97316, transparent: true, opacity: 0.8 })
        );
        boom.position.copy(p);
        scene.add(boom);
        tracers.push({ mesh: boom, life: 0.35 });

        const dMe = Math.hypot(player.x - p.x, player.z - p.z);
        if (dMe < 6.5 && player.hp > 0) {
          takeDamage(Math.round((1 - dMe / 6.5) * 95), g.ownerName, g.ownerTeam, false);
        }
        if (g.isMine) {
          for (const b of bots) {
            if (b.hp > 0 && b.team !== player.team) {
              const db = Math.hypot(b.x - p.x, b.z - p.z);
              if (db < 6.5) {
                b.hp -= Math.round((1 - db / 6.5) * 100);
                b.mesh.updateLabel(b.hp);
                if (b.hp <= 0) {
                  b.mesh.group.rotation.z = Math.PI / 2;
                  b.mesh.group.position.y = 0.25;
                  onEnemyKilled(b.name, false);
                  checkRoundEnd();
                }
              }
            }
          }
        }
      } else if (g.gType === "flash") {
        playSound("flash");
        const dMe = Math.hypot(player.x - p.x, player.z - p.z);
        if (dMe < 15) flashBlindAlpha = 1.0;
      } else if (g.gType === "smoke") {
        playSound("explode");
        const smMesh = new THREE.Mesh(
          new THREE.SphereGeometry(2.6, 14, 14),
          new THREE.MeshLambertMaterial({ color: 0xe2e8f0, transparent: true, opacity: 0.88 })
        );
        smMesh.position.set(p.x, 1.5, p.z);
        scene.add(smMesh);
        smokeClouds.push({ mesh: smMesh, life: 12.0 });
      }
    }
  }

  for (let i = smokeClouds.length - 1; i >= 0; i--) {
    smokeClouds[i].life -= dt;
    if (smokeClouds[i].life <= 0) {
      scene.remove(smokeClouds[i].mesh);
      smokeClouds.splice(i, 1);
    }
  }
  for (let i = tracers.length - 1; i >= 0; i--) {
    tracers[i].life -= dt;
    if (tracers[i].life <= 0) {
      scene.remove(tracers[i].mesh);
      tracers.splice(i, 1);
    }
  }
  if (flashBlindAlpha > 0) {
    flashBlindAlpha = Math.max(0, flashBlindAlpha - dt * 0.3);
    document.getElementById("flashOverlay").style.opacity = flashBlindAlpha.toFixed(2);
  }
}

// Botlar AI (3D harakat va otish)
function hasLineOfSight3D(x1, z1, x2, z2) {
  const dist = Math.hypot(x2 - x1, z2 - z1);
  const steps = Math.ceil(dist * 2);
  for (let i = 1; i < steps; i++) {
    const t = i / steps;
    if (collidesHorizontal(x1 + (x2 - x1) * t, z1 + (z2 - z1) * t, 0.5)) return false;
  }
  return true;
}

function updateBots(dt) {
  if (roundEnding) return;
  const targets = [
    ...(player.hp > 0 ? [{ x: player.x, z: player.z, team: player.team, isMe: true }] : []),
    ...bots.filter(b => b.hp > 0),
    ...Object.values(remotePlayers).filter(p => p.hp > 0)
  ];

  for (const bot of bots) {
    if (bot.hp <= 0) continue;
    bot.cooldown = Math.max(0, bot.cooldown - dt);

    let nearest = null, minD = 999;
    for (const t of targets) {
      if (t.team === bot.team) continue;
      const d = Math.hypot(t.x - bot.x, t.z - bot.z);
      if (d < minD) { minD = d; nearest = t; }
    }

    if (nearest) {
      const dx = nearest.x - bot.x;
      const dz = nearest.z - bot.z;
      bot.yaw = Math.atan2(dx, dz);
      bot.mesh.group.rotation.y = bot.yaw;

      const visible = hasLineOfSight3D(bot.x, bot.z, nearest.x, nearest.z);
      if (!visible || minD > 11) {
        const sp = 4.6 * dt;
        const oldX = bot.x, oldZ = bot.z;
        moveBody3D(bot, Math.sin(bot.yaw) * sp, Math.cos(bot.yaw) * sp);
        if (Math.hypot(bot.x - oldX, bot.z - oldZ) < 0.01) {
          bot.yaw += 1.4;
          moveBody3D(bot, Math.sin(bot.yaw) * sp, Math.cos(bot.yaw) * sp);
        }
        bot.walkPhase += dt * 10;
        const swing = Math.sin(bot.walkPhase) * 0.55;
        bot.mesh.leftLeg.rotation.x = swing;
        bot.mesh.rightLeg.rotation.x = -swing;
      } else {
        bot.mesh.leftLeg.rotation.x = 0;
        bot.mesh.rightLeg.rotation.x = 0;
        if (bot.cooldown <= 0 && minD < 32) {
          bot.cooldown = 0.9 + Math.random() * 0.6;
          if (Math.random() < 0.42) {
            if (nearest.isMe) takeDamage(15, bot.name, bot.team, false);
            else if (nearest.hp !== undefined) {
              nearest.hp -= 18;
              nearest.mesh?.updateLabel(nearest.hp);
              if (nearest.hp <= 0 && nearest.id && nearest.id.startsWith("bot_")) {
                nearest.mesh.group.rotation.z = Math.PI / 2;
                nearest.mesh.group.position.y = 0.25;
                addKillFeed(bot.name, nearest.name, bot.team, false);
                checkRoundEnd();
              }
            }
          }
        }
      }
      bot.mesh.group.position.set(bot.x, 0, bot.z);
    }
  }
}

// Mini xarita
const miniCanvas = document.getElementById("minimap");
const miniCtx = miniCanvas.getContext("2d");
function drawMinimap() {
  const s = 104 / MAP.length;
  miniCtx.clearRect(0, 0, 104, 104);
  for (let z = 0; z < MAP.length; z++) {
    for (let x = 0; x < MAP[0].length; x++) {
      if (MAP[z][x] > 0) {
        miniCtx.fillStyle = MAP[z][x] === 4 ? "#b45309" : "#64748b";
        miniCtx.fillRect(x * s, z * s, s, s);
      }
    }
  }
  for (const b of bots) {
    if (b.hp <= 0) continue;
    miniCtx.fillStyle = b.team === "SF" ? "#3b82f6" : "#ef4444";
    miniCtx.fillRect((b.x / TILE) * s - 2, (b.z / TILE) * s - 2, 4, 4);
  }
  for (const p of Object.values(remotePlayers)) {
    if (p.hp <= 0) continue;
    miniCtx.fillStyle = p.team === "SF" ? "#3b82f6" : "#ef4444";
    miniCtx.fillRect((p.x / TILE) * s - 2.5, (p.z / TILE) * s - 2.5, 5, 5);
  }
  miniCtx.fillStyle = "#4ade80";
  miniCtx.beginPath();
  miniCtx.arc((player.x / TILE) * s, (player.z / TILE) * s, 3, 0, Math.PI * 2);
  miniCtx.fill();
}

// Nastroyka va tugmalarni joylashtirish
let layoutEditMode = false;
const DEFAULT_LAYOUT = {
  joyBase:    { left: "22px", top: "calc(100% - 135px)" },
  btnFire:    { left: "calc(100% - 96px)", top: "calc(100% - 102px)" },
  btnJump:    { left: "calc(100% - 166px)", top: "calc(100% - 76px)" },
  btnCrouch:  { left: "calc(100% - 232px)", top: "calc(100% - 76px)" },
  btnScope:   { left: "calc(100% - 92px)", top: "calc(100% - 166px)" },
  btnReload:  { left: "calc(100% - 166px)", top: "calc(100% - 138px)" },
  btnGrenade: { left: "calc(100% - 232px)", top: "calc(100% - 138px)" },
  btnSwitch:  { left: "calc(100% - 92px)", top: "calc(100% - 228px)" },
  btnBuy:     { left: "22px", top: "122px" }
};

function toggleSettings(show) {
  document.getElementById("settingsModal").style.display = show ? "flex" : "none";
}

function updateSettings() {
  const v = parseInt(document.getElementById("volSlider").value, 10);
  const s = parseInt(document.getElementById("sensSlider").value, 10);
  const sc = parseInt(document.getElementById("scaleSlider").value, 10);
  settings.volume = v / 100;
  settings.sens = s / 100;
  settings.scale = sc / 100;
  document.getElementById("volVal").textContent = v + "%";
  document.getElementById("sensVal").textContent = settings.sens.toFixed(1) + "x";
  document.getElementById("scaleVal").textContent = sc + "%";
  document.querySelectorAll(".draggable-ctrl").forEach(el => {
    el.style.transform = `scale(${settings.scale})`;
  });
  localStorage.setItem("sfg_settings_3d", JSON.stringify(settings));
}

function loadButtonLayout() {
  try {
    const savedSet = JSON.parse(localStorage.getItem("sfg_settings_3d") || "null");
    if (savedSet) {
      Object.assign(settings, savedSet);
      document.getElementById("volSlider").value = Math.round(settings.volume * 100);
      document.getElementById("sensSlider").value = Math.round(settings.sens * 100);
      document.getElementById("scaleSlider").value = Math.round(settings.scale * 100);
      updateSettings();
    }
  } catch (e) {}

  let layout = DEFAULT_LAYOUT;
  try {
    const saved = JSON.parse(localStorage.getItem("sfg_layout_3d") || "null");
    if (saved) layout = { ...DEFAULT_LAYOUT, ...saved };
  } catch (e) {}

  for (const [id, pos] of Object.entries(layout)) {
    const el = document.getElementById(id);
    if (el) { el.style.left = pos.left; el.style.top = pos.top; }
  }
}

function startLayoutEdit() {
  toggleSettings(false);
  layoutEditMode = true;
  document.getElementById("touchZone").classList.add("editing-layout");
  document.getElementById("editLayoutBar").style.display = "flex";
}

function finishLayoutEdit(save) {
  layoutEditMode = false;
  document.getElementById("touchZone").classList.remove("editing-layout");
  document.getElementById("editLayoutBar").style.display = "none";
  if (save) {
    const data = {};
    document.querySelectorAll(".draggable-ctrl").forEach(el => {
      data[el.id] = { left: el.style.left, top: el.style.top };
    });
    localStorage.setItem("sfg_layout_3d", JSON.stringify(data));
  }
}

function resetButtonLayout() {
  localStorage.removeItem("sfg_layout_3d");
  for (const [id, pos] of Object.entries(DEFAULT_LAYOUT)) {
    const el = document.getElementById(id);
    if (el) { el.style.left = pos.left; el.style.top = pos.top; }
  }
}

let dragTarget = null, dragOffX = 0, dragOffY = 0;
document.querySelectorAll(".draggable-ctrl").forEach(el => {
  el.addEventListener("touchstart", (e) => {
    if (!layoutEditMode) return;
    e.preventDefault(); e.stopPropagation();
    const t = e.touches[0];
    const rect = el.getBoundingClientRect();
    dragTarget = el;
    dragOffX = t.clientX - rect.left;
    dragOffY = t.clientY - rect.top;
  });
});
window.addEventListener("touchmove", (e) => {
  if (!layoutEditMode || !dragTarget) return;
  const t = e.touches[0];
  dragTarget.style.left = Math.max(0, Math.min(window.innerWidth - 50, t.clientX - dragOffX)) + "px";
  dragTarget.style.top = Math.max(0, Math.min(window.innerHeight - 50, t.clientY - dragOffY)) + "px";
});
window.addEventListener("touchend", () => { dragTarget = null; });

// Asosiy 3D o'yin sikli
let lastTime = performance.now();
let netSyncTimer = 0;
let hudTick = 0;

function gameLoop(now) {
  const dt = Math.min(0.05, (now - lastTime) / 1000);
  lastTime = now;

  if (gameStarted) {
    if (buyTimeLeft > 0) buyTimeLeft = Math.max(0, buyTimeLeft - dt);
    hudTick += dt;
    if (hudTick >= 0.4) { hudTick = 0; updateHUD(); }

    // Gravitatsiya va qutilar ustida turish
    const floorH = getFloorHeightAt(player.x, player.z, player.y);
    if (!player.grounded || player.y > floorH) {
      player.y += player.vy * dt;
      player.vy -= 16 * dt;
      if (player.y <= floorH) {
        player.y = floorH;
        player.vy = 0;
        player.grounded = true;
      }
    }

    if (player.hp > 0 && !layoutEditMode) {
      const speedMult = player.crouching ? 0.52 : (player.scoped ? 0.58 : 1.0);
      const speed = 7.8 * speedMult * dt;
      let forward = 0, strafe = 0;

      if (keys["KeyW"] || keys["ArrowUp"]) forward += 1;
      if (keys["KeyS"] || keys["ArrowDown"]) forward -= 1;
      if (keys["KeyA"]) strafe -= 1;
      if (keys["KeyD"]) strafe += 1;
      if (keys["ArrowLeft"]) player.yaw += 2.4 * settings.sens * dt;
      if (keys["ArrowRight"]) player.yaw -= 2.4 * settings.sens * dt;

      forward -= joyVec.y;
      strafe += joyVec.x;

      if (Math.hypot(forward, strafe) > 0.1) {
        player.walkPhase += dt * 11;
        player.stepTimer += dt;
        if (player.stepTimer >= 0.38 && player.grounded && !player.crouching) {
          player.stepTimer = 0;
          playSound("step");
        }
      }

      const sinY = Math.sin(player.yaw);
      const cosY = Math.cos(player.yaw);
      const dx = (-sinY * forward + cosY * strafe) * speed;
      const dz = (-cosY * forward - sinY * strafe) * speed;
      moveBody3D(player, dx, dz);

      if (firing) shoot();
    }

    // Kamera balandligi (o'tirish va sakrash)
    const eyeHeight = player.crouching ? 1.02 : 1.62;
    camera.position.set(player.x, player.y + eyeHeight, player.z);
    camera.rotation.y = player.yaw;
    camera.rotation.x = player.pitch + player.recoil;

    // Qo'ldagi qurol animatsiyasi
    player.recoil = Math.max(0, player.recoil - 0.35 * dt);
    player.reloadAnim = Math.max(0, player.reloadAnim - 1.3 * dt);
    weaponHolder.position.y = -0.24 + Math.abs(Math.sin(player.walkPhase)) * 0.015 - Math.sin(player.reloadAnim * Math.PI) * 0.16;
    weaponHolder.position.z = -0.45 + player.recoil * 1.1;
    weaponHolder.rotation.x = -Math.sin(player.reloadAnim * Math.PI) * 0.7;
  }

  updateGrenades(dt);
  updateBots(dt);
  drawMinimap();
  renderer.render(scene, camera);

  netSyncTimer += dt;
  if (netSyncTimer >= 0.05) {
    netSyncTimer = 0;
    sendNet({
      type: "state",
      name: player.name,
      team: player.team,
      x: Number(player.x.toFixed(2)),
      y: Number(player.y.toFixed(2)),
      z: Number(player.z.toFixed(2)),
      crouch: player.crouching,
      walkPhase: Number(player.walkPhase.toFixed(1)),
      yaw: Number(player.yaw.toFixed(2)),
      hp: player.hp
    });
  }

  requestAnimationFrame(gameLoop);
}

initThree();
initNetwork();
"""

with open("android_app/app/src/main/assets/index.html", "w", encoding="utf-8") as f:
    f.write(INDEX_HTML)

with open("android_app/app/src/main/assets/game.js", "w", encoding="utf-8") as f:
    f.write(GAME_JS)


# 5. Android loyiha konfiguratsiyasi va LAN Server (Java)
gradle_files = {
    "android_app/settings.gradle": r"""pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "SFGPocketStrike3D"
include ':app'
""",
    "android_app/build.gradle": r"""plugins {
    id 'com.android.application' version '8.3.2' apply false
}
""",
    "android_app/gradle.properties": r"""org.gradle.jvmargs=-Xmx2048m
android.useAndroidX=true
""",
    "android_app/app/build.gradle": r"""plugins {
    id 'com.android.application'
}
android {
    namespace 'com.sfg.pocketstrike'
    compileSdk 34
    defaultConfig {
        applicationId "com.sfg.pocketstrike"
        minSdk 26
        targetSdk 34
        versionCode 3
        versionName "3.0"
    }
    buildTypes {
        debug {
            minifyEnabled false
        }
    }
    compileOptions {
        sourceCompatibility JavaVersion.VERSION_17
        targetCompatibility JavaVersion.VERSION_17
    }
}
""",
    "android_app/app/src/main/AndroidManifest.xml": r"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
    <uses-permission android:name="android.permission.ACCESS_WIFI_STATE" />

    <application
        android:allowBackup="true"
        android:hardwareAccelerated="true"
        android:icon="@mipmap/ic_launcher"
        android:label="SFG: Pocket Strike 3D"
        android:usesCleartextTraffic="true"
        android:theme="@android:style/Theme.NoTitleBar.Fullscreen">
        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:screenOrientation="landscape"
            android:configChanges="orientation|screenSize|keyboardHidden">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
""",
    "android_app/app/src/main/java/com/sfg/pocketstrike/MainActivity.java": r"""package com.sfg.pocketstrike;

import android.app.Activity;
import android.app.AlertDialog;
import android.graphics.Color;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NetworkInterface;
import java.net.ServerSocket;
import java.net.Socket;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Base64;
import java.util.Enumeration;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

public class MainActivity extends Activity {
    private WebView webView;
    private LanServer lanServer;
    private Button lanBtn;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_FULLSCREEN
            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
            | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
        );

        lanServer = new LanServer();
        lanServer.start();
        try {
            lanServer.serverReady.await(2, TimeUnit.SECONDS);
        } catch (InterruptedException ignored) {}

        FrameLayout root = new FrameLayout(this);
        webView = new WebView(this);
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setCacheMode(WebSettings.LOAD_NO_CACHE);
        ws.setAllowFileAccess(true);
        ws.setMediaPlaybackRequiresUserGesture(false);
        webView.setLayerType(View.LAYER_TYPE_HARDWARE, null);
        webView.setNetworkAvailable(true);
        webView.setWebChromeClient(new WebChromeClient());
        webView.setWebViewClient(new WebViewClient());
        root.addView(webView, new FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.MATCH_PARENT,
            FrameLayout.LayoutParams.MATCH_PARENT
        ));

        lanBtn = new Button(this);
        lanBtn.setText("IP: " + getLocalIpAddress());
        lanBtn.setTextSize(10f);
        lanBtn.setTextColor(Color.WHITE);
        lanBtn.setBackgroundColor(Color.parseColor("#990F172A"));
        FrameLayout.LayoutParams btnParams = new FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.WRAP_CONTENT,
            FrameLayout.LayoutParams.WRAP_CONTENT
        );
        btnParams.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        btnParams.topMargin = 4;
        lanBtn.setOnClickListener(v -> showIpDialog());
        root.addView(lanBtn, btnParams);

        setContentView(root);
        webView.loadUrl("http://127.0.0.1:8080/");
    }

    private String getLocalIpAddress() {
        try {
            Enumeration<NetworkInterface> interfaces = NetworkInterface.getNetworkInterfaces();
            while (interfaces != null && interfaces.hasMoreElements()) {
                NetworkInterface iface = interfaces.nextElement();
                if (!iface.isUp() || iface.isLoopback()) continue;
                Enumeration<InetAddress> addrs = iface.getInetAddresses();
                while (addrs.hasMoreElements()) {
                    InetAddress addr = addrs.nextElement();
                    if (!addr.isLoopbackAddress() && addr instanceof Inet4Address) {
                        String ip = addr.getHostAddress();
                        if (ip != null && ip.startsWith("192.168.")) {
                            return ip;
                        }
                    }
                }
            }
        } catch (Exception ignored) {}
        return "192.168.43.1";
    }

    private void showIpDialog() {
        String myIp = getLocalIpAddress();
        lanBtn.setText("IP: " + myIp);

        EditText input = new EditText(this);
        String defaultHost = myIp.substring(0, myIp.lastIndexOf('.') + 1) + "1";
        input.setText(defaultHost);

        new AlertDialog.Builder(this)
            .setTitle("Sizning IP: " + myIp)
            .setMessage("Hotspot yoqqan bo'lsangiz, do'stlaringiz shu IP ni kiritsin (4G o'chiq bo'lsin):")
            .setView(input)
            .setPositiveButton("Do'stga ulanish", (d, w) -> {
                String ip = input.getText().toString().trim();
                if (!ip.isEmpty()) {
                    webView.setNetworkAvailable(true);
                    webView.loadUrl("http://" + ip + ":8080/");
                }
            })
            .setNeutralButton("O'zim Hostman", (d, w) -> {
                webView.setNetworkAvailable(true);
                webView.loadUrl("http://127.0.0.1:8080/");
            })
            .setNegativeButton("Yopish", null)
            .show();
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        if (lanServer != null) lanServer.stopServer();
    }

    private class LanServer extends Thread {
        private ServerSocket serverSocket;
        private volatile boolean running = true;
        private final List<ClientSession> sessions = new CopyOnWriteArrayList<>();
        private final AtomicInteger idCounter = new AtomicInteger(1);
        final CountDownLatch serverReady = new CountDownLatch(1);

        @Override
        public void run() {
            try {
                serverSocket = new ServerSocket();
                serverSocket.setReuseAddress(true);
                serverSocket.bind(new InetSocketAddress("0.0.0.0", 8080));
                serverReady.countDown();
                while (running) {
                    Socket client = serverSocket.accept();
                    new Thread(() -> handleClient(client)).start();
                }
            } catch (Exception e) {
                serverReady.countDown();
            }
        }

        public void stopServer() {
            running = false;
            try { if (serverSocket != null) serverSocket.close(); } catch (Exception ignored) {}
        }

        private void handleClient(Socket socket) {
            try {
                InputStream in = socket.getInputStream();
                OutputStream out = socket.getOutputStream();
                ByteArrayOutputStream headerBuf = new ByteArrayOutputStream();
                int curr;
                while ((curr = in.read()) != -1) {
                    headerBuf.write(curr);
                    String s = headerBuf.toString("UTF-8");
                    if (s.endsWith("\r\n\r\n")) break;
                }
                String raw = headerBuf.toString("UTF-8");
                if (raw.isEmpty()) { socket.close(); return; }

                String[] lines = raw.split("\r\n");
                String[] req = lines[0].split(" ");
                String path = req.length > 1 ? req[1].split("\\?")[0] : "/";
                String wsKey = null;
                boolean isWs = false;

                for (String line : lines) {
                    int idx = line.indexOf(':');
                    if (idx > 0) {
                        String k = line.substring(0, idx).trim().toLowerCase();
                        String v = line.substring(idx + 1).trim();
                        if (k.equals("upgrade") && v.equalsIgnoreCase("websocket")) isWs = true;
                        if (k.equals("sec-websocket-key")) wsKey = v;
                    }
                }

                if (isWs && wsKey != null) {
                    String accept = Base64.getEncoder().encodeToString(
                        MessageDigest.getInstance("SHA-1").digest(
                            (wsKey + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").getBytes(StandardCharsets.UTF_8)
                        )
                    );
                    String resp = "HTTP/1.1 101 Switching Protocols\r\n"
                        + "Upgrade: websocket\r\n"
                        + "Connection: Upgrade\r\n"
                        + "Sec-WebSocket-Accept: " + accept + "\r\n\r\n";
                    out.write(resp.getBytes(StandardCharsets.UTF_8));
                    out.flush();
                    handleWebSocket(socket, in, out);
                    return;
                }

                String assetName = null;
                String contentType = "text/plain";
                if (path.equals("/") || path.equals("/index.html")) {
                    assetName = "index.html";
                    contentType = "text/html; charset=utf-8";
                } else if (path.equals("/game.js")) {
                    assetName = "game.js";
                    contentType = "application/javascript; charset=utf-8";
                } else if (path.equals("/three.min.js")) {
                    assetName = "three.min.js";
                    contentType = "application/javascript; charset=utf-8";
                }

                if (assetName != null) {
                    byte[] body = readAsset(assetName);
                    String hdr = "HTTP/1.1 200 OK\r\n"
                        + "Content-Type: " + contentType + "\r\n"
                        + "Content-Length: " + body.length + "\r\n"
                        + "Cache-Control: no-cache\r\n\r\n";
                    out.write(hdr.getBytes(StandardCharsets.UTF_8));
                    out.write(body);
                    out.flush();
                } else {
                    out.write("HTTP/1.1 404 Not Found\r\nContent-Length: 9\r\n\r\nNot Found".getBytes(StandardCharsets.UTF_8));
                }
                socket.close();
            } catch (Exception e) {
                try { socket.close(); } catch (Exception ignored) {}
            }
        }

        private byte[] readAsset(String name) throws Exception {
            try (InputStream is = getAssets().open(name);
                 ByteArrayOutputStream bos = new ByteArrayOutputStream()) {
                byte[] buf = new byte[8192];
                int n;
                while ((n = is.read(buf)) != -1) bos.write(buf, 0, n);
                return bos.toByteArray();
            }
        }

        private void handleWebSocket(Socket socket, InputStream in, OutputStream out) {
            String playerId = "p_" + idCounter.getAndIncrement();
            ClientSession session = new ClientSession(playerId, out);
            sessions.add(session);

            try {
                JSONArray existing = new JSONArray();
                for (ClientSession s : sessions) {
                    if (s.lastState != null) existing.put(new JSONObject(s.lastState));
                }
                JSONObject welcome = new JSONObject();
                welcome.put("type", "welcome");
                welcome.put("id", playerId);
                welcome.put("players", existing);
                session.send(welcome.toString());

                DataInputStream dis = new DataInputStream(in);
                while (running) {
                    int b1 = dis.readUnsignedByte();
                    int b2 = dis.readUnsignedByte();
                    int opcode = b1 & 0x0F;
                    boolean masked = (b2 & 0x80) != 0;
                    long len = b2 & 0x7F;
                    if (len == 126) len = dis.readUnsignedShort();
                    else if (len == 127) len = dis.readLong();

                    byte[] mask = new byte[4];
                    if (masked) dis.readFully(mask);
                    byte[] payload = new byte[(int) len];
                    if (len > 0) dis.readFully(payload);
                    if (masked) {
                        for (int i = 0; i < payload.length; i++) {
                            payload[i] = (byte) (payload[i] ^ mask[i % 4]);
                        }
                    }

                    if (opcode == 8) break;
                    if (opcode == 9) {
                        synchronized (out) { out.write(new byte[]{(byte) 0x8A, 0x00}); out.flush(); }
                        continue;
                    }
                    if (opcode == 1) {
                        JSONObject data = new JSONObject(new String(payload, StandardCharsets.UTF_8));
                        data.put("id", playerId);
                        String type = data.optString("type", "");
                        String serialized = data.toString();
                        if ("state".equals(type)) session.lastState = serialized;
                        broadcast(serialized, session);
                    }
                }
            } catch (Exception ignored) {
            } finally {
                sessions.remove(session);
                try { socket.close(); } catch (Exception ignored) {}
                broadcast("{\"type\":\"leave\",\"id\":\"" + playerId + "\"}", null);
            }
        }

        private void broadcast(String msg, ClientSession exclude) {
            for (ClientSession s : sessions) {
                if (s != exclude) s.send(msg);
            }
        }
    }

    private static class ClientSession {
        final String id;
        final OutputStream out;
        volatile String lastState;

        ClientSession(String id, OutputStream out) {
            this.id = id;
            this.out = out;
        }

        void send(String msg) {
            try {
                byte[] data = msg.getBytes(StandardCharsets.UTF_8);
                ByteArrayOutputStream frame = new ByteArrayOutputStream();
                frame.write(0x81);
                if (data.length < 126) {
                    frame.write(data.length);
                } else if (data.length < 65536) {
                    frame.write(126);
                    frame.write((data.length >> 8) & 0xFF);
                    frame.write(data.length & 0xFF);
                } else {
                    frame.write(127);
                    for (int i = 7; i >= 0; i--) frame.write((int) ((data.length >> (8 * i)) & 0xFF));
                }
                frame.write(data);
                synchronized (out) {
                    out.write(frame.toByteArray());
                    out.flush();
                }
            } catch (Exception ignored) {}
        }
    }
}
"""

for path, content in gradle_files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

print("SFG: Pocket Strike 3D (Three.js) muvaffaqiyatli tayyorlandi!")

