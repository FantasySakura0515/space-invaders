# Space Invaders: Mothership Assault

用 Python 和 pygame 做的太空侵略者。共三關，最後要擊破母艦。支援鍵盤、滑鼠與 PS / Xbox 搖桿，可以在桌面執行，也可以打包成網頁版。

| 主選單 | 第二關 |
|:---:|:---:|
| ![主選單](docs/screenshots/menu.png) | ![第二關遊戲畫面](docs/screenshots/gameplay.png) |
| **無敵星星大招** | **母艦戰** |
| ![無敵星星大招](docs/screenshots/star.png) | ![母艦戰](docs/screenshots/boss.png) |

## 快速開始

需要 Python 3 和 [pygame-ce](https://pyga.me/)。

```bash
git clone https://github.com/FantasySakura0515/space-invaders.git
cd space-invaders
python3 -m venv .venv
source .venv/bin/activate      # Windows：.venv\Scripts\activate
pip install pygame-ce
python code/main.py
```

請安裝 `pygame-ce`，不要裝 `pygame`：原版在較新的 Python（例如 3.15）上可能沒有預編譯版本而安裝失敗。兩者不能同時安裝，如果環境裡已經有 `pygame`，請先 `pip uninstall pygame`。

## 操作方式

| 動作 | 鍵盤 | PS 搖桿 | Xbox 搖桿 |
|---|---|---|---|
| 移動 | `A` `D` / `←` `→` | 左類比 / 十字鍵左右 | 左類比 / 十字鍵左右 |
| 射擊（可按住） | `Space` | ✕ / R2 | A / RT |
| 衝刺 | `S` / `↓` / `Shift` | ○ / 十字鍵下 | B / 十字鍵下 |
| 大招 | `W` / `↑` / `E` | □ / △ / 十字鍵上 | X / Y / 十字鍵上 |
| 切換武器 | `1` `2` `3` | L1 / R1 | LB / RB |
| 暫停 | `Esc` | OPTIONS | Menu |
| 全螢幕 | `F` / `F11` | 從主選單切換 | 從主選單切換 |

選單可以用方向鍵加 `Enter`、滑鼠或搖桿操作。視窗失去焦點或搖桿斷線時，遊戲會自動暫停。

## 玩法

清完每一關的所有波次就能過關，血量歸零則任務失敗。敵機撞到你或突破底線也會扣血。遊戲內的 HOW TO PLAY 有圖解說明。

### 關卡

| 關卡 | 名稱 | 波次 | 可用武器 |
|---|---|---|---|
| 1 | OUTER PERIMETER | 2 | STANDARD |
| 2 | COMET LINE | 3 | 新增 SPREAD |
| 3 | MOTHERSHIP | 2，之後母艦登場 | 新增 HEAVY |

母艦血量剩一半時會進入狂暴狀態，移動和射擊都會變快。

### 武器與子彈

| 武器 | 特性 | 每發傷害 | 每次耗彈 |
|---|---|---|---|
| STANDARD | 省彈、射速快 | 10 | 5 |
| SPREAD | 一次射出五發扇形子彈 | 10 | 12 |
| HEAVY | 穿透敵人並造成範圍爆炸 | 40 | 16 |

子彈上限是 100，停火約 1.5 秒後開始回復。打到不夠射下一發時會過熱，要回復到 50 才能再開火。

### 衝刺、大招與連擊

- **衝刺**：短距離位移，期間無敵。穿過敵彈可以額外累積大招。
- **大招**：打敗敵人累積能量，集滿後發動 5 秒無敵星星。期間子彈無限、射速和移速提升，還能直接撞毀敵機。
- **連擊**：每擊落 8 隻，分數倍率加 1，最高 5 倍。被擊中扣血就會歸零。
- **俯衝的敵人**：發紅光代表即將俯衝，在俯衝途中擊落，分數加倍。

### 道具

敵人有機率掉落道具，母艦每損失 25% 血量也會掉一個。

| 道具 | 效果 |
|---|---|
| SHIELD | 抵擋一次攻擊 |
| REPAIR | 血量全滿 |
| RAPID | 6 秒內射速加快、耗彈減半 |
| PIERCE | 6 秒內子彈可穿透敵人 |
| AMMO | 子彈全滿並解除過熱 |

## 網頁版

網頁版透過 [Pyodide](https://pyodide.org/) 在瀏覽器裡執行同一份遊戲程式。建置需要 [ffmpeg](https://ffmpeg.org/)，第一次建置還要連網下載 Pyodide。

```bash
python3 web/build.py
python3 -m http.server 8000 --directory web/dist
```

接著開啟 <http://localhost:8000>。直接雙擊 `index.html` 無法執行，必須透過 HTTP 伺服器。

`web/dist/` 是純靜態檔案，可以放到任何靜態網站空間。它是建置產物，不會進版本控制。

## 專案結構

```text
space-invaders/
├── code/
│   ├── main.py        # 程式進入點、遊戲狀態與碰撞判定
│   ├── settings.py    # 所有可調整的數值與關卡設計
│   ├── player.py      # 玩家移動、武器、衝刺與大招
│   ├── alien.py       # 敵人與母艦
│   ├── laser.py       # 子彈
│   ├── pickup.py      # 掉落道具
│   ├── controls.py    # 鍵盤與搖桿輸入
│   ├── display.py     # 視窗縮放與全螢幕
│   ├── effects.py     # 粒子、震動等特效
│   ├── hud.py         # 遊戲中的狀態列
│   ├── howto.py       # 遊戲內的圖解說明
│   └── resources.py   # 圖片、字型等共用繪圖工具
├── web/               # 網頁版入口、頁面與建置腳本
├── audio/  font/  graphics/
└── docs/screenshots/
```

想調整難度、武器或關卡，改 `code/settings.py` 就好。關卡的敵人排列是用字元畫的：`r`、`g`、`a` 代表三種敵人，`.` 是空位。

## 素材來源

- 背景音樂：wyver9，[Arcade Boss Tracks (8-bit/Chiptune)](https://opengameart.org/content/arcade-boss-tracks-8-bitchiptune)
- 遊戲音效：SubspaceAudio，[512 Sound Effects (8-bit style)](https://opengameart.org/content/512-sound-effects-8-bit-style)
- 其他音效（衝刺、道具、大招、過熱、受擊、就緒、警告）：為本專案合成

本專案 fork 自 [hanstchi/space-invaders](https://github.com/hanstchi/space-invaders)。
