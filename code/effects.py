"""純視覺效果：星空、粒子、爆炸、飄字、畫面震動。不影響任何遊戲判定。"""
import math
import random

import pygame
from resources import draw_text, glow, tinted
from settings import SCREEN_WIDTH, SCREEN_HEIGHT

MAX_PARTICLES = 450
MAX_SHAKE = 14           # 震動最大位移（px）


def fade(color, ratio):
	ratio = max(0.0, min(1.0, ratio))
	return tuple(int(c * ratio) for c in color)


class Starfield:
	"""三層視差星空；speed 越大越像在加速。"""

	def __init__(self):
		self.stars = [[random.uniform(0, SCREEN_WIDTH), random.uniform(0, SCREEN_HEIGHT), layer]
		              for layer in (1, 2, 3) for _ in range(34)]
		self.speed = 1.0

	def update(self, dt, target_speed=1.0):
		self.speed += (target_speed - self.speed) * min(1, dt / 250)
		for star in self.stars:
			star[1] += star[2] * 22 * self.speed * dt / 1000
			if star[1] > SCREEN_HEIGHT:
				star[0], star[1] = random.uniform(0, SCREEN_WIDTH), 0

	def draw(self, surface):
		for x, y, layer in self.stars:
			color = fade((170, 190, 255), 0.25 + layer * 0.22)
			length = max(layer - 1, int(layer * self.speed * 1.5))
			pygame.draw.line(surface, color, (x, y), (x, y - length))


class Effects:
	def __init__(self):
		self.clear()

	def clear(self):
		self.particles = []   # [x, y, vx, vy, 剩餘, 總長, 顏色, 大小]
		self.rings = []       # [x, y, 半徑, 剩餘, 總長, 顏色]
		self.texts = []       # [文字, x, y, 剩餘, 總長, 顏色, 字級]
		self.ghosts = []      # [圖片, 位置, 剩餘, 總長]
		self.banner = None    # [標題, 副標, 剩餘, 總長, 顏色]
		self.trauma = 0.0
		self.flash_color = (0, 0, 0)
		self.flash_timer = 0
		self.flash_total = 1

	# ---------- 產生 ----------
	def burst(self, pos, color, count=16, speed=220, life=500, size=3):
		for _ in range(min(count, MAX_PARTICLES - len(self.particles))):
			angle = random.uniform(0, math.tau)
			v = speed * random.uniform(0.25, 1)
			duration = life * random.uniform(0.5, 1)
			self.particles.append([*pos, math.cos(angle) * v, math.sin(angle) * v,
			                       duration, duration, color, random.uniform(1, size)])

	def trail(self, pos, color, spread=3, vy=60, life=260):
		if len(self.particles) < MAX_PARTICLES:
			x = pos[0] + random.uniform(-spread, spread)
			self.particles.append([x, pos[1], random.uniform(-15, 15), vy, life, life, color, 2.5])

	def ring(self, pos, radius, color, life=350):
		self.rings.append([*pos, radius, life, life, color])

	def explode(self, pos, color, scale=1.0):
		self.burst(pos, color, int(18 * scale), 230 * scale ** 0.5)
		self.burst(pos, (255, 240, 200), int(8 * scale), 130 * scale ** 0.5)
		self.ring(pos, 34 * scale, color)

	def text(self, text, pos, color='white', size=8, life=700):
		self.texts.append([text, *pos, life, life, color, size])

	def ghost(self, image, rect, color=(90, 220, 255)):
		copy = tinted(image, color)
		self.ghosts.append([copy, rect.topleft, 240, 240])

	def announce(self, title, subtitle='', color=(255, 170, 60), life=1400):
		self.banner = [title, subtitle, life, life, color]

	def shake(self, amount):
		self.trauma = min(1.0, self.trauma + amount)

	def flash(self, color, duration=160):
		self.flash_color, self.flash_timer, self.flash_total = color, duration, duration

	# ---------- 更新 ----------
	def update(self, dt):
		seconds = dt / 1000
		drag = max(0, 1 - 1.8 * seconds)
		for p in self.particles:
			p[0] += p[2] * seconds
			p[1] += p[3] * seconds
			p[2] *= drag
			p[3] *= drag
			p[4] -= dt
		self.particles = [p for p in self.particles if p[4] > 0]
		for ring in self.rings:
			ring[3] -= dt
		self.rings = [r for r in self.rings if r[3] > 0]
		for text in self.texts:
			text[2] -= 45 * seconds
			text[3] -= dt
		self.texts = [t for t in self.texts if t[3] > 0]
		for ghost in self.ghosts:
			ghost[2] -= dt
		self.ghosts = [g for g in self.ghosts if g[2] > 0]
		if self.banner:
			self.banner[2] -= dt
			if self.banner[2] <= 0:
				self.banner = None
		self.trauma = max(0.0, self.trauma - 1.7 * seconds)
		self.flash_timer = max(0, self.flash_timer - dt)

	def shake_offset(self):
		size = MAX_SHAKE * self.trauma ** 2
		return round(random.uniform(-size, size)), round(random.uniform(-size, size))

	# ---------- 繪製 ----------
	def draw_back(self, surface):
		"""船艦後方的殘影。"""
		for image, pos, left, total in self.ghosts:
			image.set_alpha(int(150 * left / total))
			surface.blit(image, pos)

	def draw_front(self, surface):
		for x, y, _, _, left, total, color, size in self.particles:
			ratio = left / total
			pygame.draw.circle(surface, fade(color, 0.3 + ratio * 0.7), (x, y), max(1, size * ratio))
		for x, y, radius, left, total, color in self.rings:
			progress = 1 - left / total
			now = max(2, int(radius * (1 - (1 - progress) ** 2)))
			pygame.draw.circle(surface, fade(color, 1 - progress), (x, y), now, max(1, int(5 * (1 - progress))))
			if progress < 0.35:
				light = glow((int(radius * 1.6),) * 2, fade(color, 0.7 * (1 - progress / 0.35)), quantize=True)
				surface.blit(light, light.get_rect(center=(x, y)), special_flags=pygame.BLEND_RGB_ADD)
		for text, x, y, _, _, color, size in self.texts:
			draw_text(surface, text, size, color, center=(x, y))

	def draw_flash(self, surface):
		if self.flash_timer > 0:
			surface.fill(fade(self.flash_color, 0.45 * self.flash_timer / self.flash_total),
			             special_flags=pygame.BLEND_RGB_ADD)

	def draw_banner(self, surface):
		if not self.banner:
			return
		title, subtitle, left, total, color = self.banner
		# 進場展開、出場收合
		openness = min(1, (total - left) / 160, left / 220)
		height = int(84 * openness)
		if height < 4:
			return
		cy = SCREEN_HEIGHT // 2 - 20
		band = pygame.Surface((SCREEN_WIDTH, height), pygame.SRCALPHA)
		band.fill((*fade(color, 0.22), 190))
		surface.blit(band, (0, cy - height // 2))
		for y in (cy - height // 2, cy + height // 2):
			pygame.draw.line(surface, color, (0, y), (SCREEN_WIDTH, y), 2)
		if openness > 0.7:
			slide = int((1 - openness) * 200)
			draw_text(surface, title, 18, 'white', center=(SCREEN_WIDTH // 2 - slide, cy - 14 if subtitle else cy - 3))
			if subtitle:
				draw_text(surface, subtitle, 8, color, center=(SCREEN_WIDTH // 2 + slide, cy + 22))
