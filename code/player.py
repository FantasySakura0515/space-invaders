import pygame
from laser import Laser
from resources import load_image, rainbow
from settings import (SCREEN_WIDTH, PLAYER_MAX_HP, PLAYER_SPEED, INVINCIBLE_TIME,
                      BLINK_INTERVAL, WEAPONS, AMMO_MAX, AMMO_REGEN, AMMO_REGEN_DELAY, AMMO_OVERHEAT_PENALTY,
                      AMMO_OVERHEAT_EXIT, DASH_TIME, DASH_SPEED, DASH_GRACE, DASH_COOLDOWN,
                      ULT_MAX, ULT_TIME, ULT_FIRE_FACTOR, ULT_SPEED_FACTOR, BUFF_TIME, RAPID_FACTOR, PICKUP_HEAL)


class Player(pygame.sprite.Sprite):
	def __init__(self, pos):
		super().__init__()
		self.base_image = load_image('player')
		self.image = self.base_image.copy()
		self.rect = self.image.get_rect(midbottom=pos)
		self.x = float(self.rect.x)

		self.max_hp = PLAYER_MAX_HP
		self.hp = PLAYER_MAX_HP
		self.inv_timer = 0            # 剩餘受擊無敵時間，暫停時不會減少
		self.shield = False

		self.unlocked_weapons = [1]
		self.current_weapon = 1
		self.shoot_cd = 0             # 剩餘射擊冷卻

		self.ammo = float(AMMO_MAX)
		self.regen_delay = 0          # 還要停火多久才開始回復
		self.overheated = False

		self.dash_timer = 0
		self.dash_grace = 0
		self.dash_cd = 0
		self.dash_direction = 1
		self.facing = 1               # 最後移動方向，站著衝刺時使用

		self.ult = 0.0
		self.ult_timer = 0
		self.buffs = {'RAPID': 0, 'PIERCE': 0}

		self.lasers = pygame.sprite.Group()

	# ---------- 狀態 ----------
	@property
	def is_dashing(self):
		return self.dash_timer > 0 or self.dash_grace > 0

	@property
	def is_star(self):
		"""大招（無敵星星）進行中。"""
		return self.ult_timer > 0

	@property
	def is_invincible(self):
		return self.inv_timer > 0 or self.is_dashing or self.is_star

	# ---------- 血量 ----------
	def take_damage(self, amount):
		"""回傳 'hit'（扣血）、'shield'（護盾擋下）或 None（無敵中或已陣亡）。"""
		if self.is_invincible or self.hp <= 0:
			return None
		self.inv_timer = INVINCIBLE_TIME
		if self.shield:
			self.shield = False
			return 'shield'
		self.hp = max(0, self.hp - amount)
		return 'hit'

	def heal(self, amount):
		self.hp = min(self.max_hp, self.hp + amount)

	def apply_pickup(self, kind):
		if kind == 'SHIELD':
			self.shield = True
		elif kind == 'REPAIR':
			self.heal(PICKUP_HEAL)
		elif kind == 'AMMO':
			self.refill_ammo()
		else:
			self.buffs[kind] = BUFF_TIME

	# ---------- 武器 ----------
	def unlock_weapons(self, weapons):
		for w in weapons:
			if w not in self.unlocked_weapons:
				self.unlocked_weapons.append(w)
		self.unlocked_weapons.sort()

	def switch_weapon(self, number):
		if number in self.unlocked_weapons:
			self.current_weapon = number
			return True
		return False

	def cycle_weapon(self, step):
		index = self.unlocked_weapons.index(self.current_weapon)
		self.current_weapon = self.unlocked_weapons[(index + step) % len(self.unlocked_weapons)]

	def refill_ammo(self):
		self.ammo = float(AMMO_MAX)
		self.overheated = False
		self.regen_delay = 0

	def try_fire(self):
		"""回傳 'fire'、'overheat'（剛打空）或 None。"""
		if self.shoot_cd > 0 or self.overheated:
			return None
		weapon = WEAPONS[self.current_weapon]
		factor = RAPID_FACTOR if self.buffs['RAPID'] > 0 else 1
		cost = weapon['ammo'] * factor
		if self.is_star:
			factor = min(factor, ULT_FIRE_FACTOR)
			cost = 0
		if self.ammo < cost:
			self.overheated = True
			self.regen_delay += AMMO_OVERHEAT_PENALTY
			return 'overheat'
		self.ammo -= cost
		if cost:
			self.regen_delay = AMMO_REGEN_DELAY
		self.shoot_cd = weapon['cooldown'] * factor
		pierce = weapon.get('pierce', False) or self.buffs['PIERCE'] > 0
		for i, dx in enumerate(weapon['dx']):
			color = rainbow(i * 2) if self.is_star else weapon['color']
			self.lasers.add(Laser(self.rect.midtop, dx, -weapon['speed'], weapon['damage'],
			                      color, weapon['size'], pierce,
			                      weapon.get('splash', 0), weapon.get('splash_damage', 0)))
		return 'fire'

	def update_ammo(self, dt):
		# 只把停火時間超出延遲的部分拿來回復，結果才不受幀率影響
		regen_time = max(0, dt - self.regen_delay)
		self.regen_delay = max(0, self.regen_delay - dt)
		self.ammo = min(AMMO_MAX, self.ammo + AMMO_REGEN * regen_time / 1000)
		if self.overheated and self.ammo >= AMMO_OVERHEAT_EXIT:
			self.overheated = False

	# ---------- 衝刺與大招 ----------
	def dash(self, move=0):
		if self.dash_cd > 0 or self.hp <= 0:
			return False
		self.dash_direction = (1 if move > 0 else -1) if move else self.facing
		self.dash_timer = DASH_TIME
		self.dash_grace = DASH_GRACE
		self.dash_cd = DASH_COOLDOWN
		return True

	def gain_ult(self, amount):
		if not self.is_star:
			self.ult = min(ULT_MAX, self.ult + amount)

	def start_ult(self):
		if self.ult < ULT_MAX or self.is_star:
			return False
		self.ult = 0.0
		self.ult_timer = ULT_TIME
		self.refill_ammo()
		self.shoot_cd = 0
		return True

	# ---------- 每幀更新 ----------
	def move(self, dt, direction):
		if direction:
			self.facing = 1 if direction > 0 else -1
		dash_time = min(dt, self.dash_timer)
		self.x += self.dash_direction * DASH_SPEED * dash_time / 1000
		speed = PLAYER_SPEED * (ULT_SPEED_FACTOR if self.is_star else 1)
		self.x += direction * speed * (dt - dash_time) / 1000
		self.x = max(0, min(SCREEN_WIDTH - self.rect.width, self.x))
		self.rect.x = round(self.x)

	def update_timers(self, dt):
		if self.dash_timer > 0:
			self.dash_timer = max(0, self.dash_timer - dt)
		else:
			self.dash_grace = max(0, self.dash_grace - dt)
		self.shoot_cd = max(0, self.shoot_cd - dt)
		self.dash_cd = max(0, self.dash_cd - dt)
		self.inv_timer = max(0, self.inv_timer - dt)
		for name in self.buffs:
			self.buffs[name] = max(0, self.buffs[name] - dt)

		# 受擊無敵時用 set_alpha 做閃爍
		blink = self.inv_timer > 0 and (self.inv_timer // BLINK_INTERVAL) % 2 == 0
		self.image.set_alpha(60 if blink else 255)

	def update(self, dt, controls, can_shoot=True):
		"""回傳 try_fire 的結果，沒開火則為 None。"""
		self.move(dt, controls.move)
		self.update_timers(dt)
		if can_shoot:   # 關卡倒數時不消耗大招時間
			self.ult_timer = max(0, self.ult_timer - dt)
		self.update_ammo(dt)
		self.lasers.update(dt)
		return self.try_fire() if can_shoot and controls.fire else None
