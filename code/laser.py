import pygame
from resources import glow
from settings import SCREEN_WIDTH, SCREEN_HEIGHT


class Laser(pygame.sprite.Sprite):
	"""玩家與敵人共用的子彈。dx / dy 是速度（px/s），damage 是命中傷害。

	pierce：打中小兵後繼續飛；splash：命中時的爆炸半徑。
	"""

	def __init__(self, pos, dx, dy, damage, color='white', size=(4, 20),
	             pierce=False, splash=0, splash_damage=0):
		super().__init__()
		self.image = pygame.Surface(size)
		self.image.fill(color)
		self.image.fill('white', self.image.get_rect().inflate(-2, -4))
		self.rect = self.image.get_rect(center=pos)
		self.x, self.y = float(self.rect.centerx), float(self.rect.centery)
		self.dx = dx
		self.dy = dy
		self.damage = damage
		self.color = color
		self.pierce = pierce
		self.splash = splash
		self.splash_damage = splash_damage
		self.already_hit = set()      # 穿透彈不會重複打同一隻

	def update(self, dt):
		seconds = dt / 1000
		self.x += self.dx * seconds
		self.y += self.dy * seconds
		self.rect.center = (round(self.x), round(self.y))
		if (self.rect.bottom < -50 or self.rect.top > SCREEN_HEIGHT + 50
				or self.rect.right < -50 or self.rect.left > SCREEN_WIDTH + 50):
			self.kill()

	def draw(self, surface):
		"""光暈只是視覺，碰撞仍用 rect。"""
		w, h = self.rect.size
		light = glow((w * 3 + 14, h * 2 + 10), self.color)
		surface.blit(light, light.get_rect(center=self.rect.center), special_flags=pygame.BLEND_RGB_ADD)
		surface.blit(self.image, self.rect)
