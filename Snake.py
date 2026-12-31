import base64
import json
import os
from pathlib import Path
import sys
import webbrowser

SPEED_MAP = {
    "1": ("Normal", 135),
    "2": ("Rabbit", 95),
    "3": ("Turtle", 200),
    "4": ("Cheetah", 40),
    "5": ("Pronghorn Antelope", 60),
    "6": ("Sloth", 250),
    "7": ("Garden Snail", 300),
}

FOOD_MAP = {
    "1": ("Apple", "apple.png", "#e53935"),
    "2": ("Pineapple", "pineapple.png", "#fbc02d"),
    "3": ("Durian", "durian.png", "#8d6e63"),
    "4": ("Jackfruit", "jackfruit.png", "#fdd835"),
    "5": ("Watermelon", "watermelon.png", "#43a047"),
    "6": ("Mango", "mango.png", "#fb8c00"),
    "7": ("Starfruit", "starfruit.png", "#cddc39"),
    "8": ("Crab", "crab.png", "#d84315"),
    "9": ("Mouse", "mouse.png", "#90a4ae"),
    "10": ("Lobster", "lobster.png", "#c62828"),
}

SONG_MAP = {
    "1": ("Golden", "Huntr/x", "Golden - KPop Demon Hunters.ogg"),
    "2": ("Golden", "BABYMONSTER", "Golden - BABYMONSTER VER.ogg"),
    "3": ("We Go Up", "BABYMONSTER", "We Go Up.ogg"),
    "4": ("Wild", "BABYMONSTER", "Wild.ogg"),
    "5": ("Music Mix", "Huntr/x & BABYMONSTER", "Mix.ogg"),
    "6": ("Champion", "BLACKPINK", "Champion.ogg"),
}

PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Snake</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      display: grid;
      place-items: center;
      background: #141911;
      color: #f2f7ea;
      font-family: system-ui, -apple-system, sans-serif;
      padding: 16px;
    }
    .wrap { display: flex; flex-direction: column; align-items: center; gap: 12px; }
    .hud {
      width: 100%;
      max-width: 800px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 8px;
      background: #222c1b;
      border: 1px solid #3c4d30;
      border-radius: 10px;
      padding: 10px 14px;
      font-size: 14px;
    }
    canvas {
      background: #afd746;
      border: 3px solid #384a0c;
      border-radius: 10px;
      max-width: 92vw;
      max-height: 78vh;
      touch-action: none;
    }
    .controls { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    button, select {
      background: #2b3822;
      color: #f2f7ea;
      border: 1px solid #556d44;
      border-radius: 6px;
      padding: 6px 10px;
      cursor: pointer;
      font-size: 13px;
    }
    .hint { font-size: 12px; color: #c5d4b6; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hud">
      <div id="title"></div>
      <div>Score: <strong id="score">0</strong> | Best: <strong id="best">0</strong></div>
    </div>
    <canvas id="game" width="800" height="800"></canvas>
    <div class="controls">
      <select id="modeSelect"></select>
      <select id="foodSelect"></select>
      <select id="songSelect"></select>
      <audio id="audio" autoplay loop playsinline></audio>
      <button id="toggleAudio">Play/Mute Audio</button>
      <button id="restart">Restart</button>
    </div>
    <div class="hint">Arrow keys / WASD or swipe to move</div>
  </div>
  <script>
    const FACTS = __FACTS__;
    const PACKED_B64 = "__PACKED__";
    const packedBytes = Uint8Array.from(atob(PACKED_B64), c => c.charCodeAt(0));
    const packedConfig = JSON.parse(new TextDecoder().decode(packedBytes));

    const PREFS_KEY = "snake_prefs_v1";

    function readStorage(key) {
      try { return localStorage.getItem(key); } catch { return null; }
    }
    function writeStorage(key, val) {
      try { localStorage.setItem(key, val); } catch {}
    }

    function loadPrefs() {
      try {
        const raw = readStorage(PREFS_KEY);
        return raw ? JSON.parse(raw) : null;
      } catch {
        return null;
      }
    }

    function savePrefs() {
      writeStorage(PREFS_KEY, JSON.stringify({
        mode: speedInfo.name,
        food: foodInfo.name,
        songFile: songInfo.file,
      }));
    }

    const savedPrefs = loadPrefs();
    const isFirstOpen = !savedPrefs;
    const prefs = savedPrefs || {};

    const canvas = document.getElementById("game");
    const ctx = canvas.getContext("2d");
    const cells = FACTS.cell_number;
    const cellSize = canvas.width / cells;

    let speedInfo =
      packedConfig.speeds.find(s => s.name === prefs.mode) ||
      packedConfig.speeds.find(s => s.name === FACTS.mode) ||
      packedConfig.speeds[0];
    let speedMs = speedInfo.ms;

    let foodInfo =
      packedConfig.foods.find(f => f.name === prefs.food) ||
      packedConfig.foods.find(f => f.name === FACTS.food) ||
      packedConfig.foods[0];

    let songInfo =
      packedConfig.songs.find(s => s.file === prefs.songFile) ||
      packedConfig.songs.find(s => s.file === FACTS.music_file) ||
      packedConfig.songs[0];

    const sprites = {};
    const spriteFiles = [
      "head_up.png", "head_down.png", "head_right.png", "head_left.png",
      "tail_up.png", "tail_down.png", "tail_right.png", "tail_left.png",
      "body_vertical.png", "body_horizontal.png",
      "body_tr.png", "body_tl.png", "body_br.png", "body_bl.png",
    ];
    spriteFiles.forEach(file => {
      const img = new Image();
      img.onload = () => { sprites[file] = img; };
      img.src = file;
    });

    let foodSprite = null;
    function loadFoodSprite(file) {
      foodSprite = null;
      const img = new Image();
      img.onload = () => { foodSprite = img; draw(); };
      img.src = file;
    }
    loadFoodSprite(foodInfo.file);

    const audio = document.getElementById("audio");
    audio.volume = 0.1;

    function buildTitle() {
      return `Snake: ${speedInfo.name} Edition | ${foodInfo.name} Hunt | OST: ${songInfo.name} by ${songInfo.artist}`;
    }

    function applyAudio(shouldPlay = true) {
      const t = buildTitle();
      document.title = t;
      document.getElementById("title").textContent = t;
      if (audio.getAttribute("src") !== songInfo.file) {
        audio.src = songInfo.file;
      }
      if (shouldPlay) {
        audio.play().catch(() => {});
      }
    }

    function bestStorageKey() {
      return `snake_best_v1:${speedInfo.name}`;
    }

    function loadBest() {
      const n = Number(readStorage(bestStorageKey()));
      return Number.isFinite(n) && n >= 0 ? Math.floor(n) : 0;
    }

    function saveBest(val) {
      writeStorage(bestStorageKey(), String(val));
    }

    const modeSelect = document.getElementById("modeSelect");
    packedConfig.speeds.forEach(s => {
      const opt = document.createElement("option");
      opt.value = s.name;
      opt.textContent = `${s.name} (${s.ms}ms)`;
      if (s.name === speedInfo.name) opt.selected = true;
      modeSelect.appendChild(opt);
    });

    const foodSelect = document.getElementById("foodSelect");
    packedConfig.foods.forEach(f => {
      const opt = document.createElement("option");
      opt.value = f.name;
      opt.textContent = f.name;
      if (f.name === foodInfo.name) opt.selected = true;
      foodSelect.appendChild(opt);
    });

    const songSelect = document.getElementById("songSelect");
    packedConfig.songs.forEach(s => {
      const opt = document.createElement("option");
      opt.value = s.file;
      opt.textContent = `${s.name} (${s.artist})`;
      if (s.file === songInfo.file) opt.selected = true;
      songSelect.appendChild(opt);
    });

    let snake, dir, nextDir, food, score, best = 0, timerId = null, swipeStart = null;

    function syncHudScores() {
      document.getElementById("score").textContent = String(score);
      document.getElementById("best").textContent = String(best);
    }

    function placeFood(initialInFront = false) {
      if (initialInFront) {
        const startDir = (dir.x !== 0 || dir.y !== 0) ? dir : { x: 1, y: 0 };
        const candidate = { x: snake[0].x + startDir.x * 3, y: snake[0].y + startDir.y * 3 };
        const inBounds = candidate.x >= 0 && candidate.x < cells && candidate.y >= 0 && candidate.y < cells;
        const onSnake = snake.some(seg => seg.x === candidate.x && seg.y === candidate.y);
        if (inBounds && !onSnake) {
          food = candidate;
          return;
        }
      }
      do {
        food = {
          x: Math.floor(Math.random() * cells),
          y: Math.floor(Math.random() * cells),
        };
      } while (snake.some(seg => seg.x === food.x && seg.y === food.y));
    }

    function resetGame() {
      snake = [{ x: 5, y: 10 }, { x: 4, y: 10 }, { x: 3, y: 10 }];
      dir = { x: 0, y: 0 };
      nextDir = { x: 0, y: 0 };
      score = 0;
      best = loadBest();
      syncHudScores();
      placeFood(true);
      restartLoop();
    }

    function restartLoop() {
      if (timerId !== null) clearInterval(timerId);
      timerId = setInterval(tick, speedMs);
    }

    function tick() {
      if (nextDir.x === 0 && nextDir.y === 0) {
        draw();
        return;
      }
      dir = { ...nextDir };
      const head = { x: snake[0].x + dir.x, y: snake[0].y + dir.y };

      if (head.x < 0 || head.x >= cells || head.y < 0 || head.y >= cells) {
        resetGame();
        return;
      }
      if (snake.some(seg => seg.x === head.x && seg.y === head.y)) {
        resetGame();
        return;
      }

      snake.unshift(head);
      if (head.x === food.x && head.y === food.y) {
        score += 1;
        if (score > best) {
          best = score;
          saveBest(best);
        }
        syncHudScores();
        placeFood(false);
      } else {
        snake.pop();
      }
      draw();
    }

    function headSpriteName() {
      const relX = snake[1].x - snake[0].x;
      const relY = snake[1].y - snake[0].y;
      if (relX === 1 && relY === 0) return "head_left.png";
      if (relX === -1 && relY === 0) return "head_right.png";
      if (relX === 0 && relY === 1) return "head_up.png";
      if (relX === 0 && relY === -1) return "head_down.png";
      return "head_right.png";
    }

    function tailSpriteName() {
      const last = snake.length - 1;
      const relX = snake[last - 1].x - snake[last].x;
      const relY = snake[last - 1].y - snake[last].y;
      if (relX === 1 && relY === 0) return "tail_left.png";
      if (relX === -1 && relY === 0) return "tail_right.png";
      if (relX === 0 && relY === 1) return "tail_up.png";
      if (relX === 0 && relY === -1) return "tail_down.png";
      return "tail_left.png";
    }

    function bodySpriteName(idx) {
      const seg = snake[idx];
      const prev = { x: snake[idx + 1].x - seg.x, y: snake[idx + 1].y - seg.y };
      const next = { x: snake[idx - 1].x - seg.x, y: snake[idx - 1].y - seg.y };
      if (prev.x === next.x) return "body_vertical.png";
      if (prev.y === next.y) return "body_horizontal.png";
      if ((prev.x === -1 && next.y === -1) || (prev.y === -1 && next.x === -1)) return "body_tl.png";
      if ((prev.x === -1 && next.y === 1) || (prev.y === 1 && next.x === -1)) return "body_bl.png";
      if ((prev.x === 1 && next.y === -1) || (prev.y === -1 && next.x === 1)) return "body_tr.png";
      return "body_br.png";
    }

    function drawHeadFallback(x, y) {
      const cx = (x + 0.5) * cellSize;
      const cy = (y + 0.5) * cellSize;
      const relX = snake[1].x - snake[0].x;
      const relY = snake[1].y - snake[0].y;
      let angle = 0;
      if (relX === 1) angle = Math.PI;
      else if (relY === 1) angle = -Math.PI / 2;
      else if (relY === -1) angle = Math.PI / 2;

      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(angle);
      ctx.fillStyle = "#2457a8";
      ctx.beginPath();
      ctx.roundRect(-cellSize * 0.48, -cellSize * 0.46, cellSize * 0.96, cellSize * 0.92, 10);
      ctx.fill();

      ctx.fillStyle = "#ffffff";
      ctx.beginPath();
      ctx.arc(cellSize * 0.16, -cellSize * 0.2, 4.5, 0, Math.PI * 2);
      ctx.arc(cellSize * 0.16, cellSize * 0.2, 4.5, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = "#111827";
      ctx.beginPath();
      ctx.arc(cellSize * 0.22, -cellSize * 0.2, 2.2, 0, Math.PI * 2);
      ctx.arc(cellSize * 0.22, cellSize * 0.2, 2.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    function drawSnake() {
      for (let i = 0; i < snake.length; i++) {
        const seg = snake[i];
        const px = seg.x * cellSize;
        const py = seg.y * cellSize;

        if (i === 0) {
          const name = headSpriteName();
          if (sprites[name]) {
            ctx.drawImage(sprites[name], px, py, cellSize, cellSize);
          } else {
            drawHeadFallback(seg.x, seg.y);
          }
        } else if (i === snake.length - 1) {
          const name = tailSpriteName();
          if (sprites[name]) {
            ctx.drawImage(sprites[name], px, py, cellSize, cellSize);
          } else {
            ctx.fillStyle = "#4d8be6";
            ctx.beginPath();
            ctx.arc(px + cellSize / 2, py + cellSize / 2, cellSize * 0.36, 0, Math.PI * 2);
            ctx.fill();
          }
        } else {
          const name = bodySpriteName(i);
          if (sprites[name]) {
            ctx.drawImage(sprites[name], px, py, cellSize, cellSize);
          } else {
            ctx.fillStyle = "#3a78d8";
            ctx.fillRect(px + 2, py + 2, cellSize - 4, cellSize - 4);
          }
        }
      }
    }

    function draw() {
      ctx.fillStyle = "#afd746";
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      ctx.fillStyle = "#a7d13d";
      for (let r = 0; r < cells; r++) {
        for (let c = 0; c < cells; c++) {
          if ((r + c) % 2 === 0) {
            ctx.fillRect(c * cellSize, r * cellSize, cellSize, cellSize);
          }
        }
      }

      if (foodSprite) {
        ctx.drawImage(foodSprite, food.x * cellSize, food.y * cellSize, cellSize, cellSize);
      } else {
        ctx.fillStyle = foodInfo.color;
        ctx.beginPath();
        ctx.arc(
          (food.x + 0.5) * cellSize,
          (food.y + 0.5) * cellSize,
          cellSize * 0.38,
          0,
          Math.PI * 2
        );
        ctx.fill();
      }

      drawSnake();
    }

    function trySetDir(x, y) {
      if (dir.x === -x && dir.y === -y && (dir.x !== 0 || dir.y !== 0)) return;
      nextDir = { x, y };
    }

    function unlockAudioOnce() {
      if (audio.paused) {
        audio.play().catch(() => {});
      }
      window.removeEventListener("pointerdown", unlockAudioOnce);
      window.removeEventListener("keydown", unlockAudioOnce);
    }
    window.addEventListener("pointerdown", unlockAudioOnce, { once: true });
    window.addEventListener("keydown", unlockAudioOnce, { once: true });

    window.addEventListener("keydown", e => {
      if (e.key === "ArrowUp" || e.key === "w" || e.key === "W") trySetDir(0, -1);
      if (e.key === "ArrowDown" || e.key === "s" || e.key === "S") trySetDir(0, 1);
      if (e.key === "ArrowLeft" || e.key === "a" || e.key === "A") trySetDir(-1, 0);
      if (e.key === "ArrowRight" || e.key === "d" || e.key === "D") trySetDir(1, 0);
    });

    canvas.addEventListener("pointerdown", e => {
      swipeStart = { x: e.clientX, y: e.clientY };
    });
    canvas.addEventListener("pointerup", e => {
      if (!swipeStart) return;
      const dx = e.clientX - swipeStart.x;
      const dy = e.clientY - swipeStart.y;
      if (Math.max(Math.abs(dx), Math.abs(dy)) > 30) {
        if (Math.abs(dx) > Math.abs(dy)) trySetDir(dx > 0 ? 1 : -1, 0);
        else trySetDir(0, dy > 0 ? 1 : -1);
      }
      swipeStart = null;
    });

    modeSelect.addEventListener("change", () => {
      speedInfo = packedConfig.speeds.find(s => s.name === modeSelect.value) || speedInfo;
      speedMs = speedInfo.ms;
      savePrefs();
      best = loadBest();
      syncHudScores();
      applyAudio(!audio.paused);
      restartLoop();
    });

    foodSelect.addEventListener("change", () => {
      foodInfo = packedConfig.foods.find(f => f.name === foodSelect.value) || foodInfo;
      savePrefs();
      loadFoodSprite(foodInfo.file);
      best = loadBest();
      syncHudScores();
      applyAudio(!audio.paused);
      draw();
    });

    songSelect.addEventListener("change", () => {
      songInfo = packedConfig.songs.find(s => s.file === songSelect.value) || songInfo;
      savePrefs();
      applyAudio(true);
    });

    document.getElementById("restart").addEventListener("click", resetGame);
    document.getElementById("toggleAudio").addEventListener("click", () => {
      if (audio.paused) audio.play().catch(() => {});
      else audio.pause();
    });

    if (isFirstOpen) {
      savePrefs();
    }
    applyAudio(true);
    resetGame();
    draw();
  </script>
</body>
</html>
"""


def output_dir() -> Path:
    if "__file__" in globals():
        return Path(__file__).resolve().parent
    return Path(os.getcwd()).resolve()


def film(facts: dict):
    payload = {
        "speeds": [{"name": name, "ms": ms} for name, ms in SPEED_MAP.values()],
        "foods": [{"name": name, "file": fname, "color": color} for name, fname, color in FOOD_MAP.values()],
        "songs": [{"name": name, "artist": artist, "file": fname} for name, artist, fname in SONG_MAP.values()],
    }
    return facts, json.dumps(payload).encode("utf-8")


def browser(facts: dict, open_tab: bool = True) -> Path:
    facts_out, packed = film(facts)
    page = output_dir() / "Snake.html"

    safe_facts = json.dumps(facts_out).replace("</", "<\\/")
    safe_title = facts_out["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    packed_b64 = base64.b64encode(packed).decode("ascii")

    html = (
        PAGE.replace("__TITLE__", safe_title)
        .replace("__FACTS__", safe_facts)
        .replace("__PACKED__", packed_b64)
    )
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_bytes(html.encode("utf-8"))
    print(f"wrote {page}")
    if open_tab:
        try:
            webbrowser.open(page.as_uri())
        except Exception as exc:
            print(f"browser open skipped: {exc}")
    return page


def main():
    convspeed, actual_speed = SPEED_MAP["1"]
    convchoice, food_file, _ = FOOD_MAP["1"]
    convsongname, convsongaut, music_file = SONG_MAP["1"]
    title = f"Snake: {convspeed} Edition | {convchoice} Hunt | OST: {convsongname} by {convsongaut}"

    browser(
        {
            "title": title,
            "mode": convspeed,
            "actual_speed": actual_speed,
            "food": convchoice,
            "food_file": food_file,
            "song": convsongname,
            "artist": convsongaut,
            "music_file": music_file,
            "cell_number": 20,
        },
        open_tab=True,
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
