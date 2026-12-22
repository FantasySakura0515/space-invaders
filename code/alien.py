import pygame
from laser import Laser
from resources import load_image, make_flash
from settings import (SCREEN_WIDTH, SCREEN_HEIGHT, ENEMY_TYPES, DIVE_WARNING, DIVE_SPEED,
                      DIVE_TURN_SPEED, DIVE_RETURN_SPEED, BOSS_HP, BOSS_SCORE, BOSS_ENRAGE_HP,
                      BOSS_SCALE, BOSS_TOP, BOSS_SPEED, BOSS_SPEED_ENRAGED,
                      BOSS_FIRE_INTERVAL, BOSS_FIRE_INTERVAL_ENRAGED, BOSS_LASER_SPEED,
                      BOSS_FAN_DX, BOSS_PATTERNS, BOSS_LASER_COLOR, DAMAGE_BOSS_LASER)

HIT_FLASH_TIME = 80


class HitFlashMixin:
	"""受擊時短暫閃白的共用邏輯。"""

	def setup_flash(self, image):
		self.base_image = image
		self.flash_image = make_flash(image)
		self.image = image
		self.flash_timer = 0

	def hit(self, damage):
		"""扣血，回傳是否被擊破。"""
		self.hp -= damage
		self.flash_timer = HIT_FLASH_TIME
		return self.hp <= 0

	def update_flash(self, dt):
		if self.flash_timer > 0:
			self.flash_timer -= dt
		self.image = self.flash_image if self.flash_timer > 0 else self.base_image


class Alien(HitFlashMixin, pygame.sprite.Sprite):
	"""小兵。home 是它在隊伍中的位置，會跟著隊伍移動；俯衝時本體離開 home，之後再飛回來。"""
	COLORS = {'red': (255, 90, 90), 'green': (90, 240, 130), 'yellow': (255, 225, 90)}

	def __init__(self, kind, image_name, x, y):
		super().__init__()
		config = ENEMY_TYPES[kind]
		self.kind = kind
		self.color = self.COLORS[image_name]
		self.hp = config['hp']
		self.max_hp = config['hp']
		self.value = config['score']
		self.setup_flash(load_image(image_name))
		self.rect = self.image.get_rect(topleft=(x, y))
		self.x, self.y = float(x), float(y)
		self.home_x, self.home_y = self.x, self.y
		self.state = 'formation'      # formation → warning → diving → returning → formation
		self.warning_timer = 0

	def move(self, dx, dy):
		"""移動隊伍位置；還在隊伍裡的本體會跟著走。"""
		self.home_x += dx
		self.home_y += dy
		if self.state in ('formation', 'warning'):
			self.x, self.y = self.home_x, self.home_y
			self.sync_rect()

	def sync_rect(self):
		self.rect.topleft = (round(self.x), round(self.y))

	def start_dive(self):
		self.state = 'warning'
		self.warning_timer = DIVE_WARNING

	def update(self, dt, target_x):
		self.update_flash(dt)
		seconds = dt / 1000
		if self.state == 'warning':
			self.warning_timer -= dt
			if self.warning_timer <= 0:
				self.state = 'diving'
			elif self.warning_timer // 75 % 2 == 0:
				self.image = self.flash_image
		elif self.state == 'diving':
			limit = DIVE_TURN_SPEED * seconds
			self.x += max(-limit, min(limit, target_x - self.rect.width / 2 - self.x))
			self.y += DIVE_SPEED * seconds
			if self.y > SCREEN_HEIGHT:
				self.y = -float(self.rect.height)
				self.x = self.home_x
				self.state = 'returning'
			self.sync_rect()
		elif self.state == 'returning':
			self.x = self.home_x
			self.y += DIVE_RETURN_SPEED * seconds
			if self.y >= self.home_y:
				self.y = self.home_y
				self.state = 'formation'
			self.sync_rect()


class Boss(HitFlashMixin, pygame.sprite.Sprite):
	"""敵方母艦：輪替直射與扇形子彈，半血以下加速。"""

	def __init__(self):
		super().__init__()
		self.hp = BOSS_HP
		self.max_hp = BOSS_HP
		self.value = BOSS_SCORE
		self.color = BOSS_LASER_COLOR
		self.setup_flash(load_image('extra', BOSS_SCALE))
		self.rect = self.image.get_rect(midtop=(SCREEN_WIDTH / 2, BOSS_TOP))
		self.x = float(self.rect.x)
		self.direction = 1
		self.fire_timer = BOSS_FIRE_INTERVAL
		self.pattern_index = 0

	@property
	def enraged(self):
		return self.hp <= BOSS_ENRAGE_HP

	@property
	def fire_interval(self):
		return BOSS_FIRE_INTERVAL_ENRAGED if self.enraged else BOSS_FIRE_INTERVAL

	def move(self, dt):
		speed = BOSS_SPEED_ENRAGED if self.enraged else BOSS_SPEED
		self.x += self.direction * speed * dt / 1000
		if self.x + self.rect.width >= SCREEN_WIDTH:
			self.x = SCREEN_WIDTH - self.rect.width
			self.direction = -1
		elif self.x <= 0:
			self.x = 0
			self.direction = 1
		self.rect.x = round(self.x)

	def shoot(self):
		pattern = BOSS_PATTERNS[self.pattern_index % len(BOSS_PATTERNS)]
		self.pattern_index += 1
		dxs = BOSS_FAN_DX if pattern == 'fan' else [0]
		return [Laser(self.rect.midbottom, dx, BOSS_LASER_SPEED, DAMAGE_BOSS_LASER,
		              BOSS_LASER_COLOR, (6, 16)) for dx in dxs]

	def update(self, dt):
		"""回傳這一幀新射出的子彈清單。"""
		self.move(dt)
		self.update_flash(dt)
		self.fire_timer -= dt
		if self.fire_timer <= 0:
			self.fire_timer = self.fire_interval
			return self.shoot()
		return []
