import math
import random
import sys

import pygame

import howto
from alien import Alien, Boss
from controls import Controls, Gamepad, configure_sdl, read_controls
from display import Display
from effects import Effects, Starfield
from hud import draw_combo, draw_hud, draw_ship_ammo, PAUSE_BUTTON_RECT, weapon_icon_rect
from laser import Laser
from pickup import Pickup, choose_kind
from player import Player
from resources import draw_pad_icon, draw_text, glow, load_image, rainbow, tinted
from settings import (asset, SCREEN_WIDTH, SCREEN_HEIGHT, FPS, MAX_DT, BG_COLOR,
                      PLAYER_BOTTOM, COUNTDOWN_TIME, STAGE_CLEAR_HEAL, DAMAGE_ENEMY_LASER,
                      DAMAGE_COLLISION, DAMAGE_BREACH, ENEMY_CODES, ALIEN_X_GAP,
                      ALIEN_Y_GAP, ALIEN_TOP, ENEMY_LASER_COLOR, STAGES, WEAPONS,
                      ULT_MAX, ULT_ENDING, ULT_GAIN,
                      ULT_GAIN_BOSS_HIT, ULT_GAIN_DODGE, COMBO_STEP, COMBO_MAX_MULTIPLIER,
                      DROP_CHANCE, PICKUPS, DIVE_SCORE_BONUS, BOSS_DROP_EVERY)

# ---------- 遊戲狀態 ----------
MENU = 'MENU'
HOW_TO_PLAY = 'HOW_TO_PLAY'
COUNTDOWN = 'COUNTDOWN'
PLAYING = 'PLAYING'
PAUSED = 'PAUSED'
RESULT = 'RESULT'

MENU_ITEMS = ['START', 'HOW TO PLAY', 'SOUND', 'SCREEN', 'QUIT']

# 說明頁翻頁用的搖桿按鍵
PAGE_BUTTONS = {
	pygame.CONTROLLER_BUTTON_DPAD_LEFT: -1, pygame.CONTROLLER_BUTTON_LEFTSHOULDER: -1,
	pygame.CONTROLLER_BUTTON_DPAD_RIGHT: 1, pygame.CONTROLLER_BUTTON_RIGHTSHOULDER: 1,
}

RESULT_INPUT_GUARD = 600      # 結算畫面先擋一下輸入，避免連打射擊鍵誤按重玩
FOCUS_GRACE = 250             # 失去焦點超過這麼久才算數，切換全螢幕時會瞬間閃斷
OUTRO_WIN = 2600              # 擊破母艦後的慢動作演出
OUTRO_LOSE = 1500
OUTRO_TIME_SCALE = 0.35

# ---------- 當次執行保留的設定（重玩時不重置）----------
high_score = 0
audio_enabled = True


class Audio:
	"""集中管理音效；audio_enabled 關閉時把所有音量設為 0。"""

	VOLUMES = {'music': 0.2, 'laser': 0.25, 'explosion': 0.3, 'dash': 0.3, 'pickup': 0.3,
	           'ultimate': 0.5, 'overheat': 0.35, 'hurt': 0.5, 'ready': 0.3, 'warning': 0.3}

	def __init__(self):
		self.sounds = {}
		try:
			if not pygame.mixer.get_init():
				pygame.mixer.init()
			for name in self.VOLUMES:
				self.sounds[name] = pygame.mixer.Sound(asset('audio', name + '.wav'))
		except pygame.error:
			self.sounds = {}   # 沒有音效裝置也能玩
		self.apply_volume()
		if 'music' in self.sounds:
			self.sounds['music'].play(loops=-1)

	def apply_volume(self):
		for name, sound in self.sounds.items():
			sound.set_volume(self.VOLUMES[name] if audio_enabled else 0)

	def play(self, name):
		if audio_enabled and name in self.sounds:
			self.sounds[name].play()


class Game:
	def __init__(self, screen, rng=None, display=None):
		self.screen = screen
		self.display = display         # 測試時可以不給，只畫到 screen
		self.rng = rng or random.Random()
		self.audio = Audio()
		self.gamepad = Gamepad()
		self.effects = Effects()
		self.stars = Starfield()
		self.world = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
		self.running = True
		self.input_guard = 0
		self.unfocused_time = 0
		self.last_move = 0
		self.howto_page = 0
		self.set_state(MENU)
		self.reset_run()

	# =============== 流程控制 ===============
	def set_state(self, state):
		self.game_state = state
		self.menu_index = 0

	def reset_run(self):
		"""完全重置一局（保留 high_score 與 audio_enabled）。"""
		self.player = pygame.sprite.GroupSingle(Player((SCREEN_WIDTH / 2, PLAYER_BOTTOM)))
		self.aliens = pygame.sprite.Group()
		self.alien_lasers = pygame.sprite.Group()
		self.boss = pygame.sprite.GroupSingle()
		self.pickups = pygame.sprite.Group()
		self.effects.clear()
		self.score = 0
		self.elapsed_time = 0          # 只在 PLAYING 時累加
		self.stage_index = 0
		self.wave_index = 0
		self.boss_spawned = False
		self.victory = False
		self.paused_from = None
		self.combo = 0
		self.best_combo = 0
		self.hitstop = 0               # 擊中時短暫停格
		self.outro_timer = 0           # 大於 0 代表勝負已定，正在播演出
		self.outro_pos = (0, 0)
		self.new_weapon = None
		self.start_stage(0)

	def start_run(self):
		self.reset_run()
		self.set_state(COUNTDOWN)

	@property
	def multiplier(self):
		return min(COMBO_MAX_MULTIPLIER, 1 + self.combo // COMBO_STEP)

	@property
	def stage(self):
		return STAGES[self.stage_index]

	def start_stage(self, index):
		self.stage_index = index
		self.wave_index = 0
		self.boss_spawned = False
		self.alien_lasers.empty()
		self.player.sprite.lasers.empty()
		self.boss.empty()

		player = self.player.sprite
		before = set(player.unlocked_weapons)
		player.unlock_weapons(self.stage['weapons'])
		player.refill_ammo()
		unlocked = sorted(set(player.unlocked_weapons) - before)
		self.new_weapon = unlocked[-1] if unlocked else None

		self.spawn_wave()
		self.countdown_timer = COUNTDOWN_TIME

## DS-16、DS-20
	def spawn_wave(self):
		self.aliens.empty()
		self.dive_timer = self.stage['dive_interval']
		self.alien_direction = 1
		self.enemy_fire_timer = self.stage['fire_interval']
		rows = self.stage['waves'][self.wave_index]
		cols = max(len(row) for row in rows)
		total_width = (cols - 1) * ALIEN_X_GAP + 40
		x_offset = (SCREEN_WIDTH - total_width) / 2
		for row_index, row in enumerate(rows):
			for col_index, code in enumerate(row):
				if code not in ENEMY_CODES:
					continue
				kind, image = ENEMY_CODES[code]
				x = x_offset + col_index * ALIEN_X_GAP
				y = ALIEN_TOP + row_index * ALIEN_Y_GAP
				self.aliens.add(Alien(kind, image, x, y))

	def spawn_boss(self):
		self.boss.add(Boss())
		self.boss_spawned = True
		self.effects.announce('WARNING', 'MOTHERSHIP APPROACHING', (255, 60, 90), 1900)
		self.effects.shake(0.6)
		self.audio.play('warning')
		self.gamepad.rumble(0.7, 0.3, 800)

	def end_run(self, victory):
		global high_score
		self.victory = victory
		high_score = max(high_score, self.score)
		self.input_guard = RESULT_INPUT_GUARD
		self.set_state(RESULT)

	def start_outro(self, victory):
		self.victory = victory
		self.outro_timer = OUTRO_WIN if victory else OUTRO_LOSE
		self.alien_lasers.empty()
		self.player.sprite.lasers.empty()
		self.player.sprite.ult_timer = 0
		if not victory:
			self.outro_pos = self.player.sprite.rect.center
			self.effects.explode(self.outro_pos, (90, 220, 255), 3)
			self.effects.shake(1)
			self.audio.play('explosion')

	def check_outcome(self):
		"""每幀碰撞後呼叫。失敗一定在勝利判定之前。"""
		if self.player.sprite.hp <= 0:
			self.start_outro(victory=False)
			return
		if self.aliens or self.boss:
			return

		if self.wave_index + 1 < len(self.stage['waves']):
			self.wave_index += 1
			self.spawn_wave()
			self.effects.announce(f'WAVE {self.wave_index + 1}', life=1000, color=(90, 200, 255))
		elif self.stage['boss'] and not self.boss_spawned:
			self.spawn_boss()
		elif self.stage_index + 1 < len(STAGES):
			self.player.sprite.heal(STAGE_CLEAR_HEAL)
			for pickup in self.pickups.sprites():   # 還在空中的道具直接送給玩家
				self.collect(pickup)
			self.start_stage(self.stage_index + 1)
			self.set_state(COUNTDOWN)
		else:
			self.start_outro(victory=True)

	# =============== 按鈕（滑鼠點擊）===============
	def buttons(self):
		
		cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2

		def button(action, label, center, width=240):
			return (action, label, pygame.Rect(0, 0, width, 40).move(center[0] - width // 2, center[1] - 20))

		if self.game_state == MENU:
			full = self.display and self.display.fullscreen
			labels = {'SOUND': f'SOUND: {"ON" if audio_enabled else "OFF"}',
			          'SCREEN': f'SCREEN: {"FULL" if full else "WINDOW"}'}
			return [button(item, labels.get(item, item), (cx, 262 + i * 46))
			        for i, item in enumerate(MENU_ITEMS)]
		if self.game_state == HOW_TO_PLAY:
			last = self.howto_page == len(howto.PAGES) - 1
			return [button('MENU', 'BACK', (cx - 95, 555), 170),
			        button('START', 'PLAY', (cx + 95, 555), 170) if last else
			        button('NEXT_PAGE', 'NEXT', (cx + 95, 555), 170)]
		if self.game_state == PAUSED:
			return [button('RESUME', 'RESUME', (cx, cy + 45)),
			        button('MENU', 'MAIN MENU', (cx, cy + 100))]
		if self.game_state == RESULT:
			return [button('RESTART', 'PLAY AGAIN', (cx, 460)),
			        button('MENU', 'MAIN MENU', (cx, 515))]
		if self.game_state in (COUNTDOWN, PLAYING):
			hud = [('PAUSE', '', PAUSE_BUTTON_RECT)]
			hud += [(f'WEAPON_{n}', '', weapon_icon_rect(i)) for i, n in enumerate(sorted(WEAPONS))]
			return hud
		return []

	def button_at(self, pos):
		for action, _, rect in self.buttons():
			if rect.collidepoint(pos):
				return action
		return None

	def menu_buttons(self):
		"""可以用鍵盤 / 搖桿上下選取的按鈕（HUD 按鈕沒有文字，不算）。"""
		return [b for b in self.buttons() if b[1]]

	def move_selection(self, step):
		count = len(self.menu_buttons())
		if count and step:
			self.menu_index = (self.menu_index + step) % count

	def turn_page(self, step):
		page = self.howto_page + step
		if step and 0 <= page < len(howto.PAGES):
			self.howto_page = page
			self.menu_index = 1       # 停在 NEXT / PLAY，連按確認就能一路看完

	def confirm_selection(self):
		buttons = self.menu_buttons()
		if buttons:
			self.do_action(buttons[self.menu_index][0])

	def do_action(self, action):
		"""鍵盤、滑鼠、搖桿最後都走這裡，行為一致。"""
		global audio_enabled
		if self.game_state == RESULT and self.input_guard > 0:
			return
		if action == 'START' or action == 'RESTART':
			self.start_run()
		elif action == 'HOW TO PLAY':
			self.set_state(HOW_TO_PLAY)
			self.howto_page = 0
			self.menu_index = 1
		elif action == 'NEXT_PAGE':
			self.turn_page(1)
		elif action == 'SOUND':
			audio_enabled = not audio_enabled
			self.audio.apply_volume()
		elif action == 'SCREEN':
			if self.display:
				self.display.toggle_fullscreen()
		elif action == 'QUIT':
			self.running = False
		elif action == 'MENU':
			self.set_state(MENU)
		elif action == 'PAUSE':
			self.paused_from = self.game_state
			self.set_state(PAUSED)
			self.gamepad.stop_rumble()
		elif action == 'RESUME':
			self.set_state(self.paused_from)
		elif action == 'DASH':
			self.dash()
		elif action == 'ULT':
			self.use_ult()
		elif action in ('NEXT_WEAPON', 'PREV_WEAPON'):
			self.player.sprite.cycle_weapon(1 if action == 'NEXT_WEAPON' else -1)
		elif action.startswith('WEAPON_'):
			self.player.sprite.switch_weapon(int(action[-1]))

	# =============== 輸入 ===============
	def handle_event(self, event):
		if event.type == pygame.QUIT:
			self.running = False
		elif event.type == pygame.MOUSEMOTION:
			# 滑鼠移到按鈕上就選取它
			for i, (_, _, rect) in enumerate(self.menu_buttons()):
				if rect.collidepoint(event.pos):
					self.menu_index = i
		elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
			action = self.button_at(event.pos)
			if action:
				self.do_action(action)
		elif event.type == pygame.KEYDOWN:
			self.handle_key(event.key)
		elif event.type == pygame.CONTROLLERBUTTONDOWN:
			if self.gamepad.active:
				self.handle_pad_button(event.button)
		elif event.type == pygame.CONTROLLERDEVICEADDED:
			self.gamepad.connect()
		elif event.type == pygame.CONTROLLERDEVICEREMOVED:
			# 玩到一半搖桿斷線就自動暫停
			if self.gamepad.refresh() and self.game_state in (COUNTDOWN, PLAYING):
				self.do_action('PAUSE')

	def handle_pad_button(self, button):
		if self.game_state in (COUNTDOWN, PLAYING):
			action = {
				pygame.CONTROLLER_BUTTON_B: 'DASH',
				pygame.CONTROLLER_BUTTON_DPAD_DOWN: 'DASH',
				pygame.CONTROLLER_BUTTON_DPAD_UP: 'ULT',
				pygame.CONTROLLER_BUTTON_X: 'ULT',
				pygame.CONTROLLER_BUTTON_Y: 'ULT',
				pygame.CONTROLLER_BUTTON_LEFTSHOULDER: 'PREV_WEAPON',
				pygame.CONTROLLER_BUTTON_RIGHTSHOULDER: 'NEXT_WEAPON',
				pygame.CONTROLLER_BUTTON_START: 'PAUSE',
			}.get(button)
			if action:
				self.do_action(action)
		elif button == pygame.CONTROLLER_BUTTON_DPAD_UP:
			self.move_selection(-1)
		elif button == pygame.CONTROLLER_BUTTON_DPAD_DOWN:
			self.move_selection(1)
		elif button == pygame.CONTROLLER_BUTTON_A:
			self.confirm_selection()
		elif self.game_state == HOW_TO_PLAY and button in PAGE_BUTTONS:
			self.turn_page(PAGE_BUTTONS[button])
		elif self.game_state == PAUSED and button in (pygame.CONTROLLER_BUTTON_START, pygame.CONTROLLER_BUTTON_B):
			self.do_action('RESUME')
		elif self.game_state in (HOW_TO_PLAY, RESULT) and button == pygame.CONTROLLER_BUTTON_B:
			self.do_action('MENU')

	def handle_key(self, key):
		if key in (pygame.K_f, pygame.K_F11):
			self.do_action('SCREEN')
			return
		if self.game_state not in (COUNTDOWN, PLAYING):
			if key in (pygame.K_UP, pygame.K_w):
				self.move_selection(-1)
				return
			if key in (pygame.K_DOWN, pygame.K_s):
				self.move_selection(1)
				return
			if key in (pygame.K_RETURN, pygame.K_SPACE):
				self.confirm_selection()
				return

		if self.game_state == HOW_TO_PLAY:
			if key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
				self.do_action('MENU')
			elif key in (pygame.K_LEFT, pygame.K_a):
				self.turn_page(-1)
			elif key in (pygame.K_RIGHT, pygame.K_d):
				self.turn_page(1)

		elif self.game_state in (COUNTDOWN, PLAYING):
			if key == pygame.K_ESCAPE:
				self.do_action('PAUSE')
			elif key in (pygame.K_1, pygame.K_2, pygame.K_3):
				self.do_action(f'WEAPON_{key - pygame.K_0}')
			elif key in (pygame.K_DOWN, pygame.K_s, pygame.K_LSHIFT, pygame.K_RSHIFT):
				self.do_action('DASH')
			elif key in (pygame.K_UP, pygame.K_w, pygame.K_e):
				self.do_action('ULT')

		elif self.game_state == PAUSED:
			if key == pygame.K_ESCAPE:
				self.do_action('RESUME')
			elif key == pygame.K_m:
				self.do_action('MENU')

		elif self.game_state == RESULT:
			if key == pygame.K_r:
				self.do_action('RESTART')
			elif key in (pygame.K_ESCAPE, pygame.K_m):
				self.do_action('MENU')

	# =============== 更新 ===============
	def update_focus(self, dt, focused):
		"""每幀直接看目前有沒有焦點，不依賴可能漏掉的焦點事件。"""
		self.unfocused_time = 0 if focused else self.unfocused_time + dt
		active = self.unfocused_time < FOCUS_GRACE
		if self.gamepad.active and not active:
			if self.game_state in (COUNTDOWN, PLAYING):
				self.do_action('PAUSE')
			self.gamepad.stop_rumble()
		self.gamepad.active = active

	def frame(self, dt, focused=True):
		"""推進並畫出一幀；桌面版與網頁版共用。"""
		self.update_focus(dt, focused)
		if self.game_state == HOW_TO_PLAY:
			self.turn_page(self.gamepad.menu_step(pygame.CONTROLLER_AXIS_LEFTX))
		elif self.game_state not in (COUNTDOWN, PLAYING):
			self.move_selection(self.gamepad.menu_step())
		self.update(dt, read_controls(pygame.key.get_pressed(), self.gamepad))
		self.draw()
		if not self.gamepad.active:
			self.draw_focus_hint()

	def draw_focus_hint(self):
		band = pygame.Rect(0, SCREEN_HEIGHT // 2 - 150, SCREEN_WIDTH, 50)
		pygame.draw.rect(self.screen, (70, 50, 110), band)
		draw_text(self.screen, 'CLICK HERE TO CONTINUE', 12, 'white', center=(band.centerx, band.centery - 3))

	def update(self, dt, controls):
		self.last_move = controls.move
		self.input_guard = max(0, self.input_guard - dt)
		if self.game_state == PAUSED:
			return
		boosting = self.game_state == COUNTDOWN or self.player.sprite.is_star
		self.stars.update(dt, 7 if boosting else 1 + self.stage_index * 0.6)

		if self.game_state == COUNTDOWN:
			self.player.sprite.update(dt, controls, can_shoot=False)
			self.effects.update(dt)
			self.countdown_timer -= dt
			if self.countdown_timer <= 0:
				self.set_state(PLAYING)
		elif self.game_state == PLAYING:
			self.update_playing(dt, controls)
		elif self.game_state == RESULT:
			self.effects.update(dt)
			if self.victory and random.random() < dt / 260:   # 勝利煙火
				pos = random.uniform(60, SCREEN_WIDTH - 60), random.uniform(60, 400)
				self.effects.explode(pos, random.choice([p['color'] for p in PICKUPS.values()]), 1.6)
		# PAUSED：所有實體與計時器都不動

	def update_playing(self, dt, controls):
		if self.outro_timer > 0:
			self.update_outro(dt, controls)
			return
		if self.hitstop > 0:
			self.hitstop -= dt
			return
		self.elapsed_time += dt

		player = self.player.sprite
		shot = player.update(dt, controls, can_shoot=True)
		if shot == 'fire':
			self.on_fire()
		elif shot == 'overheat':
			self.audio.play('overheat')
			self.gamepad.rumble(0.2, 0.5, 180)
		if player.is_star:
			self.effects.ghost(player.base_image, player.rect, rainbow())
			self.effects.trail(player.rect.center, rainbow(3), 34, -90, 450)
		elif player.dash_timer > 0:
			self.effects.ghost(player.base_image, player.rect)
		for side in (-12, 12):
			self.effects.trail((player.rect.centerx + side, player.rect.bottom), (90, 190, 255))
		for laser in player.lasers:
			if laser.splash or laser.pierce:
				self.effects.trail(laser.rect.midbottom, laser.color)

		self.update_aliens(dt)
		if self.boss:
			for laser in self.boss.sprite.update(dt):
				self.alien_lasers.add(laser)
		self.alien_lasers.update(dt)
		self.pickups.update(dt)
		self.effects.update(dt)

		self.collision_checks()
		self.check_outcome()

	def update_outro(self, dt, controls):
		"""勝負已定後的慢動作；只有演出，不再有任何判定。"""
		self.outro_timer -= dt
		slow = dt * OUTRO_TIME_SCALE
		if self.victory:
			self.player.sprite.update(slow, Controls(controls.move), can_shoot=False)
			if self.outro_timer > 700 and random.random() < dt / 110:
				x, y = self.outro_pos
				self.effects.explode((x + random.randint(-70, 70), y + random.randint(-35, 35)),
				                     random.choice([(255, 190, 70), (255, 90, 90), (255, 90, 220)]), 1.8)
				self.effects.shake(0.25)
				self.audio.play('explosion')
		self.effects.update(slow)
		if self.outro_timer <= 0:
			self.end_run(self.victory)

	def on_fire(self):
		player = self.player.sprite
		weapon = WEAPONS[player.current_weapon]
		self.audio.play('laser')
		self.effects.burst(player.rect.midtop, weapon['color'], 4, 120, 160)
		if weapon.get('splash'):
			self.effects.shake(0.16)
			self.gamepad.rumble(0.3, 0.2, 90)

	def dash(self):
		if self.game_state != PLAYING or self.outro_timer > 0:
			return
		player = self.player.sprite
		if player.dash(self.last_move):
			self.audio.play('dash')
			self.effects.burst(player.rect.center, (90, 220, 255), 12, 180, 300)
			self.gamepad.rumble(0.1, 0.4, 90)

	def use_ult(self):
		if self.game_state != PLAYING or self.outro_timer > 0:
			return
		player = self.player.sprite
		if not player.start_ult():
			return
		for laser in self.alien_lasers:
			self.effects.burst(laser.rect.center, laser.color, 6, 140, 350)
		self.alien_lasers.empty()
		self.effects.flash((210, 120, 255), 260)
		self.effects.announce('STAR MODE', 'INVINCIBLE + UNLIMITED AMMO', (255, 220, 80), 900)
		self.effects.ring(player.rect.center, 520, (255, 140, 240), 600)
		self.effects.shake(0.8)
		self.audio.play('ultimate')
		self.gamepad.rumble(0.9, 0.9, 500)

	def update_aliens(self, dt):
		if not self.aliens:
			return
		dx = self.alien_direction * self.stage['speed'] * dt / 1000
		for alien in self.aliens:
			alien.move(dx, 0)
		self.aliens.update(dt, self.player.sprite.rect.centerx)

		# 用隊伍位置判斷碰邊，俯衝中的敵人不會影響隊伍
		sprites = self.aliens.sprites()
		if self.alien_direction == 1 and max(a.home_x + a.rect.width for a in sprites) >= SCREEN_WIDTH:
			self.alien_direction = -1
			self.drop_aliens()
		elif self.alien_direction == -1 and min(a.home_x for a in sprites) <= 0:
			self.alien_direction = 1
			self.drop_aliens()

		for alien in sprites:
			if alien.state == 'diving':
				self.effects.trail(alien.rect.midtop, alien.color, 10, -40, 350)

		self.dive_timer -= dt
		if self.dive_timer <= 0:
			self.dive_timer = self.stage['dive_interval']
			waiting = [a for a in sprites if a.state == 'formation']
			if waiting and len(sprites) - len(waiting) < self.stage['dive_max']:
				self.rng.choice(waiting).start_dive()

		self.enemy_fire_timer -= dt
		if self.enemy_fire_timer <= 0:
			self.enemy_fire_timer = self.stage['fire_interval']
			shooters = [a for a in sprites if a.state == 'formation']
			if shooters:
				shooter = self.rng.choice(shooters)
				self.alien_lasers.add(Laser(shooter.rect.midbottom, 0, self.stage['laser_speed'],
				                            DAMAGE_ENEMY_LASER, ENEMY_LASER_COLOR, (4, 16)))

	def drop_aliens(self):
		for alien in self.aliens:
			alien.move(0, self.stage['drop'])

	def damage_player(self, amount):
		player = self.player.sprite
		result = player.take_damage(amount)
		if result == 'shield':
			self.effects.ring(player.rect.center, 90, (90, 200, 255), 450)
			self.effects.burst(player.rect.center, (90, 200, 255), 26, 320)
			self.effects.text('SHIELD BREAK', (player.rect.centerx, player.rect.top - 20), (90, 200, 255))
			self.effects.shake(0.35)
			self.audio.play('hurt')
			self.gamepad.rumble(0.4, 0.4, 200)
		elif result == 'hit':
			if self.combo >= COMBO_STEP:
				self.effects.text('COMBO LOST', (player.rect.centerx, player.rect.top - 30), (255, 90, 90))
			self.combo = 0
			self.hitstop = 70
			self.effects.explode(player.rect.center, (255, 80, 80), 1.3)
			self.effects.flash((255, 30, 30), 220)
			self.effects.shake(0.65)
			self.audio.play('hurt')
			self.gamepad.rumble(1, 0.7, 350)

	def hit_enemy(self, enemy, damage):
		if not enemy.alive():
			return
		is_boss = enemy is self.boss.sprite
		was_enraged = is_boss and enemy.enraged
		hp_before = enemy.hp
		if enemy.hit(damage):
			self.destroy_enemy(enemy)
		elif is_boss:
			self.gain_ult(ULT_GAIN_BOSS_HIT)
			step = enemy.max_hp * BOSS_DROP_EVERY
			if math.ceil(enemy.hp / step) < math.ceil(hp_before / step):
				self.pickups.add(Pickup(choose_kind(self.rng), enemy.rect.midbottom))
			if enemy.enraged and not was_enraged:
				self.effects.announce('ENRAGED', color=(255, 50, 50), life=1100)
				self.effects.explode(enemy.rect.center, (255, 60, 60), 2.5)
				self.effects.shake(0.7)
				self.audio.play('warning')
				self.gamepad.rumble(1, 0.6, 500)

	def gain_ult(self, amount):
		player = self.player.sprite
		before = player.ult
		player.gain_ult(amount)
		if before < ULT_MAX <= player.ult:
			self.effects.text('ULT READY', (player.rect.centerx, player.rect.top - 30), (255, 120, 230), 10, 1100)
			self.audio.play('ready')
			self.gamepad.rumble(0.3, 0.8, 250)

	def destroy_enemy(self, enemy):
		is_boss = enemy is self.boss.sprite
		before = self.multiplier
		self.combo += 1
		self.best_combo = max(self.best_combo, self.combo)
		points = enemy.value * self.multiplier
		if not is_boss and enemy.state == 'diving':
			points *= DIVE_SCORE_BONUS
		self.score += points
		pos = enemy.rect.center
		self.effects.text(points, pos, enemy.color, 7 + self.multiplier)
		if self.multiplier > before:
			self.effects.text(f'COMBO X{self.multiplier}', (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2),
			                  (255, 220, 80), 16, 900)
		self.audio.play('explosion')
		if is_boss:
			self.outro_pos = pos
			self.hitstop = 160
			self.effects.explode(pos, (255, 90, 220), 5)
			self.effects.flash((255, 255, 255), 350)
			self.effects.shake(1)
			self.gamepad.rumble(1, 1, 900)
		else:
			armored = enemy.kind == 'armored'
			self.effects.explode(pos, enemy.color, 1.5 if armored else 1)
			self.effects.shake(0.22 if armored else 0.12)
			if armored and not self.player.sprite.is_star:
				self.hitstop = 30
			self.gain_ult(ULT_GAIN[enemy.kind])
			if self.rng.random() < DROP_CHANCE[enemy.kind]:
				self.pickups.add(Pickup(choose_kind(self.rng), pos))
		enemy.kill()

	def collect(self, pickup):
		self.player.sprite.apply_pickup(pickup.kind)
		self.effects.text(pickup.kind, pickup.rect.center, pickup.color, 10, 900)
		self.effects.ring(pickup.rect.center, 60, pickup.color)
		self.effects.burst(pickup.rect.center, pickup.color, 18, 200)
		self.audio.play('pickup')
		self.gamepad.rumble(0.1, 0.6, 120)
		pickup.kill()

	def laser_impact(self, laser, target):
		"""一發玩家子彈打中目標：直擊傷害，加上可能的範圍爆炸。"""
		pos = laser.rect.midtop
		self.effects.burst(pos, laser.color, 6, 160, 220)
		self.hit_enemy(target, laser.damage)
		if laser.splash:
			self.effects.explode(pos, laser.color, laser.splash / 34)
			self.effects.shake(0.2)
			for alien in self.aliens.sprites():
				if alien is not target and math.dist(alien.rect.center, pos) <= laser.splash:
					self.hit_enemy(alien, laser.splash_damage)

	def collision_checks(self):
		player = self.player.sprite

		# 玩家子彈 → 敵人 / 母艦（由近到遠）
		for laser in player.lasers.sprites():
			targets = pygame.sprite.spritecollide(laser, self.aliens, False)
			for alien in sorted(targets, key=lambda a: -a.rect.bottom):
				if alien in laser.already_hit or not alien.alive():
					continue
				laser.already_hit.add(alien)
				self.laser_impact(laser, alien)
				if not laser.pierce:
					laser.kill()
					break
			if laser.alive() and self.boss and laser.rect.colliderect(self.boss.sprite.rect):
				laser.kill()
				self.laser_impact(laser, self.boss.sprite)

		# 敵彈 → 玩家；衝刺穿過子彈會吸收它並累積大招
		for laser in pygame.sprite.spritecollide(player, self.alien_lasers, True):
			if player.is_dashing and not player.is_star:
				self.gain_ult(ULT_GAIN_DODGE)
				self.effects.text('DODGE', (player.rect.centerx, player.rect.top - 18), (90, 220, 255))
				self.effects.ring(player.rect.center, 50, (90, 220, 255))
			else:
				self.damage_player(laser.damage)

		for pickup in pygame.sprite.spritecollide(player, self.pickups, False):
			self.collect(pickup)

		# 敵機撞到玩家、或突破底線；衝刺中可以穿過敵機
		for alien in self.aliens.sprites():
			if alien.rect.colliderect(player.rect):
				if player.is_star:      # 無敵星星直接撞毀，照樣計分
					self.hit_enemy(alien, alien.hp)
					continue
				if player.is_dashing:
					continue
				alien.kill()
				self.effects.explode(alien.rect.center, alien.color)
				self.damage_player(DAMAGE_COLLISION)
			elif alien.state == 'formation' and alien.rect.top >= SCREEN_HEIGHT:
				alien.kill()
				self.damage_player(DAMAGE_BREACH)

	# =============== 繪製 ===============
	def draw(self):
		if self.game_state in (COUNTDOWN, PLAYING, PAUSED):
			self.draw_world()
			if self.game_state == COUNTDOWN:
				self.draw_countdown()
			elif self.game_state == PAUSED:
				self.draw_pause()
			return
		self.screen.fill(BG_COLOR)
		self.stars.draw(self.screen)
		if self.game_state == MENU:
			self.draw_menu()
		elif self.game_state == HOW_TO_PLAY:
			self.draw_how_to_play()
		else:
			self.effects.draw_front(self.screen)
			self.draw_result()

	def draw_world(self):
		"""先畫到 world，再帶著震動位移貼上螢幕；HUD 不跟著晃才看得清楚。"""
		world, player = self.world, self.player.sprite
		world.fill(BG_COLOR)
		self.stars.draw(world)
		draw_combo(world, self.combo, self.multiplier)
		self.effects.draw_back(world)
		for laser in player.lasers:
			laser.draw(world)
		for alien in self.aliens:
			if alien.state in ('warning', 'diving'):
				light = glow((90, 80), (255, 60, 60))
				world.blit(light, light.get_rect(center=alien.rect.center), special_flags=pygame.BLEND_RGB_ADD)
		self.aliens.draw(world)
		if self.boss:
			boss = self.boss.sprite
			light = glow((260, 170), (255, 40, 40) if boss.enraged else (150, 40, 160))
			world.blit(light, light.get_rect(center=boss.rect.center), special_flags=pygame.BLEND_RGB_ADD)
		self.boss.draw(world)
		for pickup in self.pickups:
			pickup.draw(world)
		if player.hp > 0:
			self.draw_player(world)
		for laser in self.alien_lasers:
			laser.draw(world)
		self.effects.draw_front(world)

		self.screen.fill(BG_COLOR)
		offset = (0, 0) if self.game_state == PAUSED else self.effects.shake_offset()
		self.screen.blit(world, offset)
		self.effects.draw_flash(self.screen)
		if 0 < player.hp <= 25:   # 瀕死紅框
			pulse = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 160)
			pygame.draw.rect(self.screen, (int(90 + 150 * pulse), 20, 30), self.screen.get_rect(), 4)
		draw_hud(self.screen, player, self.stage_index + 1, self.score, self.boss.sprite)
		self.effects.draw_banner(self.screen)

	def draw_player(self, surface):
		player = self.player.sprite
		# 大招快結束時光環閃爍提醒
		star = player.is_star and (player.ult_timer > ULT_ENDING or player.ult_timer // 100 % 2 == 0)
		light = glow((190, 150), rainbow()) if star else glow((120, 80), (30, 110, 160))
		surface.blit(light, light.get_rect(center=player.rect.center), special_flags=pygame.BLEND_RGB_ADD)
		self.player.draw(surface)
		if star:
			surface.blit(tinted(player.base_image, rainbow()), player.rect)
			cx, cy = player.rect.center
			for i in range(6):   # 環繞的彩色光點
				angle = pygame.time.get_ticks() / 180 + i * math.tau / 6
				pygame.draw.circle(surface, rainbow(i * 2), (cx + 44 * math.cos(angle), cy + 24 * math.sin(angle)), 4)
		if player.shield:
			radius = 38 + int(2 * math.sin(pygame.time.get_ticks() / 120))
			pygame.draw.circle(surface, (90, 200, 255), player.rect.center, radius, 2)
		draw_ship_ammo(surface, player)

	def draw_overlay(self, alpha=150):
		shade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
		shade.fill((0, 0, 0, alpha))
		self.screen.blit(shade, (0, 0))

	def draw_menu(self):
		cx = SCREEN_WIDTH // 2
		ticks = pygame.time.get_ticks()
		light = glow((560, 200), (90, 30, 150))
		self.screen.blit(light, light.get_rect(center=(cx, 130)), special_flags=pygame.BLEND_RGB_ADD)
		for i, name in enumerate(['red', 'green', 'yellow', 'green', 'red']):
			y = 58 + 6 * math.sin(ticks / 260 + i * 0.8)
			image = load_image(name)
			self.screen.blit(image, image.get_rect(center=(cx + (i - 2) * 70, y)))
		draw_text(self.screen, 'SPACE INVADERS', 24, (120, 40, 200), center=(cx + 3, 133))
		draw_text(self.screen, 'SPACE INVADERS', 24, 'white', center=(cx, 130))
		draw_text(self.screen, 'MOTHERSHIP ASSAULT', 10, (255, 170, 60), center=(cx, 190))
		for i, (_, label, button_rect) in enumerate(self.buttons()):
			selected = i == self.menu_index
			color = 'white' if selected else (130, 130, 150)
			rect = draw_text(self.screen, label, 12 if selected else 10, color, center=button_rect.center)
			if selected:  # Pixeled 字型沒有 > <，改用三角形當游標
				y = rect.centery - 2
				gap = 14 + 3 * math.sin(ticks / 120)
				pygame.draw.polygon(self.screen, (255, 170, 60), [(rect.left - gap - 10, y - 6), (rect.left - gap - 10, y + 6), (rect.left - gap, y)])
				pygame.draw.polygon(self.screen, (255, 170, 60), [(rect.right + gap + 10, y - 6), (rect.right + gap + 10, y + 6), (rect.right + gap, y)])
		if self.gamepad.connected:
			draw_text(self.screen, 'CONTROLLER CONNECTED', 7, (90, 230, 170), center=(cx, 505))
			draw_pad_icon(self.screen, 'CROSS', (cx - 36, 532))
			draw_text(self.screen, 'SELECT', 7, (150, 150, 170), midleft=(cx - 20, 530))
		else:
			draw_text(self.screen, 'UP / DOWN + ENTER  OR  CLICK', 6, (130, 130, 150), center=(cx, 505))
			draw_text(self.screen, 'PLUG IN A CONTROLLER ANYTIME', 6, (130, 130, 150), center=(cx, 530))
		if high_score:
			draw_text(self.screen, f'HIGH SCORE {high_score}', 8, (240, 200, 60), center=(cx, 565))

	def draw_how_to_play(self):
		howto.draw_page(self.screen, self.howto_page)
		self.draw_buttons()

	def draw_countdown(self):
		cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
		self.draw_overlay(110)
		draw_text(self.screen, f'STAGE {self.stage_index + 1}', 16, 'white', center=(cx, cy - 90))
		draw_text(self.screen, self.stage['name'], 10, (255, 170, 60), center=(cx, cy - 45))
		seconds = max(1, math.ceil(self.countdown_timer / 1000))
		beat = max(0, self.countdown_timer / 1000 - (seconds - 1))     # 每秒從 1 降到 0
		draw_text(self.screen, seconds, 26 + int(18 * beat ** 3), 'white', center=(cx, cy + 25))
		if self.new_weapon:
			name = WEAPONS[self.new_weapon]['name']
			draw_text(self.screen, f'NEW WEAPON: {name}  [{self.new_weapon}]', 8,
			          WEAPONS[self.new_weapon]['color'], center=(cx, cy + 100))

	def draw_pause(self):
		cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
		self.draw_overlay(170)
		draw_text(self.screen, 'PAUSED', 20, 'white', center=(cx, cy - 50))
		self.draw_buttons()
		draw_text(self.screen, 'ESC / OPTIONS  RESUME     M  MAIN MENU', 6, (150, 150, 150), center=(cx, cy + 150))

	def draw_result(self):
		cx = SCREEN_WIDTH // 2
		if self.victory:
			draw_text(self.screen, 'MISSION COMPLETE', 18, (90, 220, 110), center=(cx, 150))
		else:
			draw_text(self.screen, 'MISSION FAILED', 18, (235, 70, 70), center=(cx, 150))
		seconds = int(self.elapsed_time // 1000)
		rows = [
			('SCORE', self.score),
			('TIME', f'{seconds // 60:02d}:{seconds % 60:02d}'),
			('BEST COMBO', self.best_combo),
			('HIGH SCORE', high_score),
		]
		for i, (label, value) in enumerate(rows):
			y = 240 + i * 45
			draw_text(self.screen, label, 10, (180, 180, 180), midright=(cx - 20, y))
			draw_text(self.screen, value, 10, 'white', midleft=(cx + 20, y))
		self.draw_buttons()
		draw_text(self.screen, 'R  PLAY AGAIN     ESC / CIRCLE  MAIN MENU', 6, (150, 150, 150), center=(cx, 565))

	def draw_buttons(self):
		"""畫出有文字的按鈕；目前選取的反白（滑鼠移上去也會選取）。"""
		for i, (_, label, rect) in enumerate(self.menu_buttons()):
			selected = i == self.menu_index
			pygame.draw.rect(self.screen, (70, 50, 110) if selected else (30, 30, 48), rect, border_radius=6)
			pygame.draw.rect(self.screen, 'white' if selected else (100, 100, 130), rect, 2, border_radius=6)
			draw_text(self.screen, label, 8, 'white', center=(rect.centerx, rect.centery - 2))


def main():
	configure_sdl()
	pygame.init()
	display = Display()
	pygame.display.set_caption('Space Invaders: Mothership Assault')
	clock = pygame.time.Clock()
	game = Game(display.canvas, display=display)

	while game.running:
		dt = min(clock.tick(FPS), MAX_DT)
		for event in pygame.event.get():
			game.handle_event(display.to_canvas(event))
		game.frame(dt, pygame.key.get_focused())
		display.present()

	pygame.quit()
	sys.exit()


if __name__ == '__main__':
	main()
