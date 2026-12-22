"""敵人掉落的道具。"""
import math

import pygame
from resources import draw_text, glow
from settings import PICKUPS, PICKUP_SPEED, SCREEN_HEIGHT


def choose_kind(rng):
	return rng.choices(list(PICKUPS), [p['weight'] for p in PICKUPS.values()])[0]


class Pickup(pygame.sprite.Sprite):
	def __init__(self, kind, center):
		super().__init__()
		self.kind = kind
		self.color = PICKUPS[kind]['color']
		self.rect = pygame.Rect(0, 0, 28, 28)
		self.rect.center = center
		self.y = float(self.rect.centery)
		self.age = 0

	def update(self, dt):
		self.age += dt
		self.y += PICKUP_SPEED * dt / 1000
		self.rect.centery = round(self.y)
		if self.rect.top > SCREEN_HEIGHT:
			self.kill()

	def draw(self, surface):
		cx, cy = self.rect.center
		light = glow((60, 60), self.color)
		surface.blit(light, light.get_rect(center=(cx, cy)), special_flags=pygame.BLEND_RGB_ADD)
		# 旋轉的菱形外框
		angle = self.age / 350
		points = [(cx + math.cos(angle + i * math.pi / 2) * 16, cy + math.sin(angle + i * math.pi / 2) * 16)
		          for i in range(4)]
		pygame.draw.circle(surface, (15, 15, 30), (cx, cy), 11)
		pygame.draw.polygon(surface, self.color, points, 2)
		draw_icon(surface, self.kind, (cx, cy), self.color)
		draw_text(surface, self.kind, 5, self.color, center=(cx, cy - 25))


def draw_icon(surface, kind, center, color):
	x, y = center
	if kind == 'SHIELD':
		pygame.draw.circle(surface, color, center, 6, 2)
	elif kind == 'REPAIR':
		pygame.draw.rect(surface, color, (x - 6, y - 2, 13, 4))
		pygame.draw.rect(surface, color, (x - 2, y - 6, 4, 13))
	elif kind == 'RAPID':
		for dy in (-4, 2):
			pygame.draw.lines(surface, color, False, [(x - 5, y + dy + 3), (x, y + dy - 2), (x + 5, y + dy + 3)], 2)
	elif kind == 'PIERCE':
		pygame.draw.line(surface, color, (x, y + 6), (x, y - 4), 2)
		pygame.draw.polygon(surface, color, [(x - 4, y - 2), (x + 4, y - 2), (x, y - 8)])
	else:
		for dx in (-5, -1, 3):
			pygame.draw.rect(surface, color, (x + dx, y - 5, 3, 10))
