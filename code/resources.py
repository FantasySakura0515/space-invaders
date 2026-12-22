"""載入圖片與字型的共用工具。"""
import pygame
from settings import asset

_images = {}
_fonts = {}


def load_image(name, scale=1):
	key = (name, scale)
	if key not in _images:
		image = pygame.image.load(asset('graphics', name + '.png')).convert_alpha()
		if scale != 1:
			w, h = image.get_size()
			image = pygame.transform.scale(image, (w * scale, h * scale))
		_images[key] = image
	return _images[key]


def make_flash(image):
	"""回傳同形狀的全白版本，用在受擊閃白。"""
	flash = image.copy()
	flash.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
	return flash


def tinted(image, color):
	"""回傳同形狀的單色版本，透明區域保持透明。"""
	result = make_flash(image)
	result.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
	return result


def get_font(size):
	if size not in _fonts:
		_fonts[size] = pygame.font.Font(asset('font', 'Pixeled.ttf'), size)
	return _fonts[size]


def draw_text(surface, text, size, color='white', **pos):
	"""draw_text(screen, 'HI', 10, center=(300, 200))"""
	surf = get_font(size).render(str(text), False, color)
	rect = surf.get_rect(**pos)
	surface.blit(surf, rect)
	return rect


def rainbow(offset=0):
	"""隨時間循環的彩虹色；固定 12 段，光暈快取才不會無限長大。"""
	step = (pygame.time.get_ticks() // 50 + offset) % 12
	color = pygame.Color(0)
	color.hsva = (step * 30, 65, 100, 100)
	return color.r, color.g, color.b


_glows = {}


def glow(size, color, quantize=False):
	"""柔和光暈，用 BLEND_RGB_ADD 疊上去。quantize 會合併相近的漸層色，避免快取無限長大。"""
	if quantize:
		color = tuple(c // 24 * 24 for c in color)
	key = (size, tuple(color))
	if key not in _glows:
		steps = 24
		small = pygame.Surface((steps * 2, steps * 2))
		for i in range(steps, 0, -1):
			level = (1 - i / steps) ** 2 * 0.8
			pygame.draw.circle(small, [int(c * level) for c in color], (steps, steps), i)
		_glows[key] = pygame.transform.smoothscale(small, size)
	return _glows[key]


def draw_pad_icon(surface, name, center, radius=9):
	"""畫出 PS 按鍵圖示：CROSS / CIRCLE / SQUARE / TRIANGLE。"""
	x, y = center
	pygame.draw.circle(surface, (35, 35, 50), center, radius)
	pygame.draw.circle(surface, (120, 120, 145), center, radius, 1)
	r = radius // 2
	if name == 'CROSS':
		pygame.draw.line(surface, (130, 170, 255), (x - r, y - r), (x + r, y + r), 2)
		pygame.draw.line(surface, (130, 170, 255), (x + r, y - r), (x - r, y + r), 2)
	elif name == 'CIRCLE':
		pygame.draw.circle(surface, (255, 110, 110), center, r + 1, 2)
	elif name == 'SQUARE':
		pygame.draw.rect(surface, (255, 140, 220), (x - r, y - r, r * 2 + 1, r * 2 + 1), 2)
	elif name == 'TRIANGLE':
		pygame.draw.polygon(surface, (90, 230, 170), [(x, y - r - 1), (x + r + 1, y + r), (x - r - 1, y + r)], 2)
