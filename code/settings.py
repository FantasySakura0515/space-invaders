"""遊戲所有可調整的數值都集中在這裡。

改難度、改武器、加關卡，原則上只需要動這個檔案。
時間單位一律是毫秒（ms），速度單位是「像素 / 秒」。
"""
import os

# 專案根目錄（code/ 的上一層），讓遊戲從任何資料夾啟動都找得到素材
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def asset(*parts):
	return os.path.join(BASE_DIR, *parts)


# ---------- 畫面 ----------
SCREEN_WIDTH = 600
SCREEN_HEIGHT = 600
FPS = 60
MAX_DT = 50            # 單幀最多推進 50ms，避免拖動視窗後物件瞬移
HUD_HEIGHT = 60        # 頂端 HUD 區域高度（兩列）
BG_COLOR = (10, 10, 24)

# ---------- 玩家 ----------
PLAYER_MAX_HP = 100
PLAYER_SPEED = 300           # px/s
PLAYER_BOTTOM = SCREEN_HEIGHT - 18   # 船底位置，下方留給貼身子彈條
INVINCIBLE_TIME = 1000       # 受擊後無敵時間
BLINK_INTERVAL = 100         # 無敵閃爍切換間隔
COUNTDOWN_TIME = 3000        # 每關開始前的倒數
STAGE_CLEAR_HEAL = 20        # 通過第 1、2 關回復的血量

# ---------- 傷害 ----------
DAMAGE_ENEMY_LASER = 20
DAMAGE_COLLISION = 20
DAMAGE_BREACH = 20
DAMAGE_BOSS_LASER = 20

# ---------- 子彈條 ----------
# 停火 AMMO_REGEN_DELAY 後才開始回復；打到不夠射下一發會進入「過熱」，
# 必須回到 AMMO_OVERHEAT_EXIT 才能再開火。留一點不打空，會比打空再等更划算。
AMMO_MAX = 100
AMMO_REGEN_DELAY = 1550       # 停火多久後開始回復（ms）
AMMO_REGEN = 50              # 每秒回復量
AMMO_OVERHEAT_PENALTY = 500  # 過熱時額外多等的時間
AMMO_OVERHEAT_EXIT = 50      # 過熱後要回到多少才解除
AMMO_LOW = 25                # 低於這個值開始警示

# ---------- 衝刺 ----------
DASH_TIME = 150              # 位移時間
DASH_SPEED = 950             # px/s，約移動 140px
DASH_GRACE = 90              # 衝刺結束後多給的無敵時間
DASH_COOLDOWN = 900

# ---------- 大招（無敵星星）----------
# 期間無敵、子彈無限、射速與移速提升，還能直接撞毀敵機
ULT_MAX = 100
ULT_TIME = 5000
ULT_ENDING = 1200            # 剩這麼久時開始閃爍提醒
ULT_FIRE_FACTOR = 0.5        # 射擊冷卻倍率
ULT_SPEED_FACTOR = 1.35
ULT_GAIN = {'normal': 2.5, 'tough': 3, 'armored': 5}
ULT_GAIN_BOSS_HIT = 1.5      # 每次打中母艦
ULT_GAIN_DODGE = 8           # 衝刺穿過敵彈

# ---------- 連擊 ----------
COMBO_STEP = 8               # 每連殺幾隻，倍率 +1
COMBO_MAX_MULTIPLIER = 5

# ---------- 道具 ----------
DROP_CHANCE = {'normal': 0.08, 'tough': 0.10, 'armored': 0.18}
PICKUP_SPEED = 130
PICKUP_HEAL = PLAYER_MAX_HP  # 直接補滿；改成數字就是固定補多少
BUFF_TIME = 6000             # 連射、穿透的持續時間
RAPID_FACTOR = 0.5           # 連射時冷卻與耗彈的倍率
PICKUPS = {                  # weight：抽中的相對機率
	'SHIELD': {'color': (90, 200, 255), 'weight': 2},
	'REPAIR': {'color': (90, 230, 120), 'weight': 5},
	'RAPID': {'color': (255, 220, 70), 'weight': 3},
	'PIERCE': {'color': (220, 110, 255), 'weight': 2},
	'AMMO': {'color': (255, 150, 60), 'weight': 3},
}

# ---------- 武器 ----------
# dx：每發子彈的水平速度，有幾個值就一次射幾發
# ammo：每次開火耗彈、pierce：穿透小兵、splash：命中時的爆炸半徑（傷害 splash_damage）
WEAPONS = {
	1: {'name': 'STANDARD', 'damage': 10, 'cooldown': 220, 'speed': 560, 'ammo': 5,
	    'dx': [0], 'size': (4, 20), 'color': (120, 255, 230)},
	2: {'name': 'SPREAD', 'damage': 10, 'cooldown': 450, 'speed': 440, 'ammo': 12,
	    'dx': [-180, -90, 0, 90, 180], 'size': (4, 14), 'color': (120, 190, 255)},
	3: {'name': 'HEAVY', 'damage': 40, 'cooldown': 800, 'speed': 400, 'ammo': 16,
	    'dx': [0], 'size': (10, 26), 'color': (255, 170, 60),
	    'pierce': True, 'splash': 55, 'splash_damage': 10},
}

# ---------- 敵人 ----------
ENEMY_TYPES = {
	'normal': {'hp': 10, 'score': 100},
	'tough': {'hp': 20, 'score': 150},
	'armored': {'hp': 40, 'score': 200},
}
# 波次排列用的字元 → (敵人種類, 圖片)；'.' 代表空位
ENEMY_CODES = {
	'r': ('normal', 'red'),
	'g': ('tough', 'green'),
	'a': ('armored', 'yellow'),
}
# 俯衝：先閃爍預警，再朝玩家衝下；沒撞到就從畫面上方飛回隊伍
DIVE_WARNING = 600
DIVE_SPEED = 270
DIVE_TURN_SPEED = 130        # 俯衝時橫向追蹤的最高速度
DIVE_RETURN_SPEED = 320
DIVE_SCORE_BONUS = 2         # 擊落俯衝中敵人的分數倍率

ALIEN_X_GAP = 60
ALIEN_Y_GAP = 44
ALIEN_TOP = HUD_HEIGHT + 30

# ---------- 頭目 ----------
BOSS_HP = 700
BOSS_SCORE = 1000
BOSS_ENRAGE_HP = 350          # 低於（含）這個血量進入狂暴
BOSS_SCALE = 3                # 用 extra.png 放大當母艦
BOSS_TOP = HUD_HEIGHT + 24
BOSS_SPEED = 120
BOSS_SPEED_ENRAGED = 180
BOSS_FIRE_INTERVAL = 1300
BOSS_FIRE_INTERVAL_ENRAGED = 850
BOSS_DROP_EVERY = 0.25        # 每打掉這個比例的血就掉一個道具
BOSS_LASER_SPEED = 300
BOSS_FAN_DX = [-200, -100, 0, 100, 200]
BOSS_PATTERNS = ['single', 'single', 'fan']   # 依序輪替

ENEMY_LASER_COLOR = (255, 90, 90)
BOSS_LASER_COLOR = (255, 60, 200)

# ---------- 關卡 ----------
# speed：敵人橫移速度、drop：碰到邊緣往下掉的距離、
# fire_interval：多久射一發、laser_speed：敵彈速度、
# dive_interval：多久有一隻俯衝、dive_max：同時最多幾隻俯衝
# weapons：本關可用的武器、boss：清完波次後是否出現母艦
STAGES = [
	{
		'name': 'OUTER PERIMETER',
		'speed': 40, 'drop': 14, 'fire_interval': 1100, 'laser_speed': 280,
		'dive_interval': 4500, 'dive_max': 1,
		'weapons': [1],
		'waves': [
			['rrrrrr',
			 'rrrrrr'],
			['gggggg',
			 'rrrrrr',
			 'rrrrrr'],
		],
		'boss': False,
	},
	{
		'name': 'COMET LINE',
		'speed': 60, 'drop': 16, 'fire_interval': 650, 'laser_speed': 340,
		'dive_interval': 3200, 'dive_max': 2,
		'weapons': [1, 2],
		'waves': [
			['.a.aa.a.',
			 'gggggggg',
			 'rrrrrrrr'],
			['aaaaaaa',
			 'ggggggg',
			 'ggggggg'],
			['aaaaaaaa',
			 'agggggga',
			 'rrrrrrrr'],
		],
		'boss': False,
	},
	{
		'name': 'MOTHERSHIP',
		'speed': 70, 'drop': 16, 'fire_interval': 700, 'laser_speed': 340,
		'dive_interval': 2800, 'dive_max': 2,
		'weapons': [1, 2, 3],
		'waves': [
			['agagaga',
			 'rrrrrrr'],
			['aaaaaaaa',
			 'gggggggg',
			 'g.g..g.g'],
		],
		'boss': True,
	},
]
