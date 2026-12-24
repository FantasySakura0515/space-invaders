// 載入 Pyodide 與遊戲，並提供 Python 端需要的瀏覽器功能（window.bridge）。
import { loadPyodide } from './pyodide/pyodide.mjs';

const $ = id => document.getElementById(id);
const canvas = $('canvas');
const SOUNDS = ['music', 'laser', 'explosion', 'dash', 'pickup', 'ultimate', 'overheat', 'hurt', 'ready', 'warning'];

// ---------- 音效 ----------
const audio = new (window.AudioContext || window.webkitAudioContext)();
const master = audio.createGain();
master.connect(audio.destination);
const buffers = {};

function start(name, volume, loop = false) {
  if (!buffers[name]) return;
  const source = audio.createBufferSource();
  const gain = audio.createGain();
  source.buffer = buffers[name];
  source.loop = loop;
  gain.gain.value = volume;
  source.connect(gain).connect(master);
  source.start();
}

// ---------- 搖桿 ----------
// 瀏覽器標準配置的按鍵順序 → SDL 的按鍵編號（-1 為扳機，另外處理）
const TO_SDL = [0, 1, 2, 3, 9, 10, -1, -1, 4, 6, 7, 8, 11, 12, 13, 14, 5];

function findPad() {
  const pads = [...(navigator.getGamepads?.() ?? [])].filter(p => p?.connected);
  // 藍牙重連後可能留下舊的項目，選最近有更新的那支
  return pads.filter(p => p.mapping === 'standard').sort((a, b) => b.timestamp - a.timestamp)[0] ?? null;
}

function readPad() {
  const pad = findPad();
  let bits = 0;
  pad?.buttons.forEach((button, i) => {
    if (button.pressed && TO_SDL[i] >= 0) bits |= 1 << TO_SDL[i];
  });
  return [bits, pad?.axes[0] ?? 0, pad?.axes[1] ?? 0, pad?.buttons[7]?.value ?? 0, !!pad];
}

window.bridge = {
  playSound: (name, volume) => start(name, volume),
  playMusic: volume => start('music', volume, true),
  setMuted: muted => { master.gain.value = muted ? 0 : 1; },
  isFullscreen: () => !!(document.fullscreenElement || document.webkitFullscreenElement),
  toggleFullscreen() {
    const root = document.documentElement;
    const result = bridge.isFullscreen()
      ? (document.exitFullscreen ?? document.webkitExitFullscreen).call(document)
      : (root.requestFullscreen ?? root.webkitRequestFullscreen)?.call(root);
    result?.catch?.(() => {});     // 瀏覽器只允許鍵盤或滑鼠觸發全螢幕
  },
  stopRumble() { findPad()?.vibrationActuator?.reset?.()?.catch?.(() => {}); },
  rumble(low, high, duration) {
    findPad()?.vibrationActuator?.playEffect?.('dual-rumble',
      { duration, strongMagnitude: low, weakMagnitude: high })?.catch?.(() => {});
  },
};

// ---------- 載入 ----------
const progress = value => { $('fill').style.width = `${value}%`; };

async function fetchBytes(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response.arrayBuffer();
}

async function load() {
  progress(8);
  const sounds = Promise.all(SOUNDS.map(async name => {
    try {
      buffers[name] = await audio.decodeAudioData(await fetchBytes(`audio/${name}.mp3`));
    } catch (error) {
      console.warn('sound unavailable', name, error);   // 少了聲音也能玩
    }
  }));
  const archive = fetchBytes('game.zip');
  const pyodide = await loadPyodide({ indexURL: new URL('pyodide/', location.href).href });
  progress(55);
  pyodide._api._skip_unwind_fatal_error = true;         // SDL 需要
  pyodide.canvas.setCanvas2D(canvas);
  await pyodide.loadPackage('pygame-ce');
  progress(80);
  pyodide.unpackArchive(await archive, 'zip', { extractDir: '/game' });
  await sounds;
  progress(100);
  return pyodide;
}

function run(pyodide) {
  pyodide.runPython("import sys; sys.path.insert(0, '/game'); import app");
  const app = pyodide.pyimport('app');
  const frame = app.frame;
  let last = performance.now();
  const loop = now => {
    requestAnimationFrame(loop);        // 先排下一幀，單一幀出錯也不會讓遊戲停住
    // 高更新率螢幕也只跑約 60 FPS，省電且和桌面版一致
    if (now - last <= 14) return;
    const dt = now - last;
    last = now;
    try {
      frame(dt, document.hasFocus(), ...readPad());
    } catch (error) {
      console.error('frame failed', error);
    }
  };
  requestAnimationFrame(loop);
  const pause = () => { app.pause(); };
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { pause(); audio.suspend(); } else audio.resume();
  });
}

try {
  const pyodide = await load();
  $('bar').hidden = true;
  $('play').hidden = false;
  $('status').textContent = '支援鍵盤與 PS／Xbox 搖桿';
  $('play').focus();
  $('play').addEventListener('click', async () => {     // 瀏覽器要先有一次點擊才准播放聲音
    $('play').disabled = true;
    await audio.resume();
    run(pyodide);
    $('cover').hidden = true;
    canvas.focus();
  }, { once: true });
} catch (error) {
  console.error(error);
  $('bar').hidden = true;
  $('status').textContent = '載入失敗，請重新整理，或改用最新版的 Chrome、Edge、Firefox 或 Safari。';
}
