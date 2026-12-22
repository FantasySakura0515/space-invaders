"""HOW TO PLAY 的圖解頁面。數值都從 settings 讀，調整平衡時說明會跟著變。"""
import math

import pygame
from hud import draw_bar, draw_weapon_icon
from pickup import draw_icon
from resources import draw_pad_icon, draw_text, glow, load_image, rainbow, tinted
from settings import (SCREEN_WIDTH, WEAPONS, PICKUPS, PICKUP_HEAL, PLAYER_MAX_HP, BUFF_TIME, ENEMY_TYPES,
                      ENEMY_LASER_COLOR, ULT_TIME, COMBO_STEP, COMBO_MAX_MULTIPLIER,
                      DIVE_SCORE_BONUS)

CX = SCREEN_WIDTH // 2
GREY = (150, 150, 175)
CYAN = (120, 220, 255)
YELLOW = (255, 220, 80)
RED = (255, 100, 100)
PINK = (255, 130, 230)


def panel(surface, top, height, title, color):
	rect = pygame.Rect(36, top, SCREEN_WIDTH - 72, height)
	pygame.draw.rect(surface, (18, 18, 38), rect, border_radius=8)
	pygame.draw.rect(surface, [c // 3 for c in color], rect, 1, border_radius=8)
	if title:
		draw_text(surface, title, 9, color, midleft=(rect.left + 16, top + 18))
	return rect


def keycap(surface, label, left, cy):
	"""畫一顆按鍵，回傳右邊緣。"""
	width = max(24, 14 + len(label) * 8)
	rect = pygame.Rect(left, cy - 11, width, 22)
	pygame.draw.rect(surface, (45, 45, 68), rect, border_radius=4)
	pygame.draw.rect(surface, (130, 130, 160), rect, 1, border_radius=4)
	draw_text(surface, label, 7, 'white', center=(rect.centerx, cy - 1))
	return rect.right


def image_at(surface, name, center):
	image = load_image(name)
	surface.blit(image, image.get_rect(center=center))


def page_controls(surface):
	panel(surface, 88, 400, None, CYAN)
	draw_text(surface, 'KEYBOARD', 8, GREY, midleft=(200, 112))
	draw_text(surface, 'PS CONTROLLER', 8, GREY, midleft=(385, 112))
	rows = [  # 動作、鍵盤、搖桿（全大寫圖示名稱會畫成 PS 圖示）
		('MOVE', ['A', 'D', 'ARROWS'], ['L STICK', 'D-PAD']),
		('FIRE', ['SPACE'], ['CROSS', 'R2']),
		('DASH', ['DOWN', 'SHIFT'], ['CIRCLE', 'D-PAD DOWN']),
		('ULTIMATE', ['UP', 'E'], ['SQUARE', 'TRIANGLE', 'D-PAD UP']),
		('WEAPON', ['1', '2', '3'], ['L1', 'R1']),
		('PAUSE', ['ESC'], ['OPTIONS']),
		('FULLSCREEN', ['F'], []),
	]
	for i, (action, keys, pad) in enumerate(rows):
		y = 152 + i * 50
		if i:
			pygame.draw.line(surface, (40, 40, 66), (52, y - 25), (SCREEN_WIDTH - 52, y - 25))
		draw_text(surface, action, 9, CYAN, midleft=(56, y - 1))
		x = 200
		for key in keys:
			x = keycap(surface, key, x, y) + 6
		x = 385
		for name in pad:
			if name in ('CROSS', 'CIRCLE', 'SQUARE', 'TRIANGLE'):
				draw_pad_icon(surface, name, (x + 12, y), 12)
				x += 32
			else:
				x = keycap(surface, name, x, y) + 6


def page_weapons(surface):
	panel(surface, 88, 178, 'WATCH YOUR AMMO', (255, 150, 60))
	# 循環示範：射擊 → 停火回復
	phase = pygame.time.get_ticks() % 5000 / 5000
	if phase < 0.45:
		ratio, status, color = 1 - phase / 0.45 * 0.8, 'FIRING', CYAN
	elif phase < 0.65:
		ratio, status, color = 0.2, 'STOP FIRING', YELLOW
	else:
		ratio, status, color = 0.2 + (phase - 0.65) / 0.35 * 0.8, 'RECHARGING', (90, 230, 120)
	image_at(surface, 'player', (100, 170))
	if phase < 0.45:
		y = 152 - pygame.time.get_ticks() % 300 / 300 * 24
		pygame.draw.rect(surface, CYAN, (98, y - 10, 4, 12))
	draw_bar(surface, pygame.Rect(160, 150, 240, 14), ratio, color)
	draw_text(surface, status, 8, color, midleft=(414, 155))
	draw_text(surface, 'STOP FIRING FOR A MOMENT TO RECHARGE', 7, 'white', midleft=(160, 190))
	draw_text(surface, 'RUN DRY AND YOUR GUN OVERHEATS', 7, RED, midleft=(160, 214))
	draw_text(surface, 'TAP IN SHORT BURSTS', 7, GREY, midleft=(160, 238))

	panel(surface, 282, 206, 'PICK THE RIGHT GUN', CYAN)
	notes = {1: ('CHEAP AND ACCURATE', 'FROM STAGE 1'), 2: ('WIDE FAN FOR CROWDS', 'FROM STAGE 2'),
	         3: ('PIERCES AND EXPLODES', 'FROM STAGE 3')}
	for i, (number, weapon) in enumerate(WEAPONS.items()):
		y = 338 + i * 52
		draw_weapon_icon(surface, number, pygame.Rect(56, y - 12, 24, 24), True, False)
		draw_text(surface, weapon['name'], 8, weapon['color'], midleft=(98, y - 2))
		draw_text(surface, notes[number][0], 7, 'white', midleft=(210, y - 11))
		draw_text(surface, notes[number][1], 6, GREY, midleft=(210, y + 11))
		draw_text(surface, f'AMMO {weapon["ammo"]}', 7, (255, 170, 80), midleft=(460, y - 2))


def page_power(surface):
	ticks = pygame.time.get_ticks()
	panel(surface, 88, 122, 'DASH', CYAN)
	# 循環示範：船衝過一顆子彈
	step = min(1, ticks % 1800 / 500)
	ship = load_image('player')
	x = 90 + 70 * step
	if step < 1:
		for i in (3, 2, 1):
			copy = ship.copy()
			copy.set_alpha(110 - i * 28)
			surface.blit(copy, copy.get_rect(center=(x - i * 13, 162)))
	surface.blit(ship, ship.get_rect(center=(x, 162)))
	pygame.draw.rect(surface, ENEMY_LASER_COLOR, (124, 126, 4, 14))
	draw_text(surface, 'NOTHING CAN HIT YOU MID-DASH', 7, 'white', midleft=(230, 138))
	draw_text(surface, 'DASH THROUGH SHOTS FOR BONUS ULT', 7, CYAN, midleft=(230, 166))

	panel(surface, 224, 140, 'ULTIMATE: STAR MODE', PINK)
	center = (110, 304)
	light = glow((150, 110), rainbow())
	surface.blit(light, light.get_rect(center=center), special_flags=pygame.BLEND_RGB_ADD)
	ship = tinted(load_image('player'), rainbow())
	surface.blit(ship, ship.get_rect(center=center))
	for i in range(6):
		angle = ticks / 180 + i * math.tau / 6
		pygame.draw.circle(surface, rainbow(i * 2),
		                   (center[0] + 44 * math.cos(angle), center[1] + 24 * math.sin(angle)), 4)
	draw_text(surface, 'FILL THE PINK BAR BY FIGHTING', 7, 'white', midleft=(230, 270))
	draw_text(surface, f'{ULT_TIME / 1000:g} SECONDS INVINCIBLE', 7, YELLOW, midleft=(230, 296))
	draw_text(surface, 'UNLIMITED AMMO, FASTER FIRE', 7, YELLOW, midleft=(230, 320))
	draw_text(surface, 'RAM ALIENS TO DESTROY THEM', 7, YELLOW, midleft=(230, 344))

	panel(surface, 378, 110, 'COMBO', YELLOW)
	draw_text(surface, f'X{1 + ticks // 700 % COMBO_MAX_MULTIPLIER}', 20, YELLOW, center=(110, 440))
	draw_text(surface, f'EVERY {COMBO_STEP} KILLS RAISE YOUR SCORE', 7, 'white', midleft=(230, 420))
	draw_text(surface, f'UP TO X{COMBO_MAX_MULTIPLIER}. GET HIT AND IT RESETS', 7, RED, midleft=(230, 448))


def page_items(surface):
	panel(surface, 88, 206, 'CATCH FALLING ITEMS', (90, 230, 120))
	seconds = f'{BUFF_TIME / 1000:g} SECONDS'
	notes = {
		'SHIELD': 'BLOCKS ONE HIT',
		'REPAIR': 'RESTORES FULL HP' if PICKUP_HEAL >= PLAYER_MAX_HP else f'RESTORES {PICKUP_HEAL} HP',
		'RAPID': f'FASTER, CHEAPER SHOTS FOR {seconds}',
		'PIERCE': f'SHOTS GO THROUGH FOR {seconds}',
		'AMMO': 'FULL AMMO, NO OVERHEAT',
	}
	for i, (kind, note) in enumerate(notes.items()):
		y = 145 + i * 31
		color = PICKUPS[kind]['color']
		pygame.draw.circle(surface, color, (68, y), 13, 1)
		draw_icon(surface, kind, (68, y), color)
		draw_text(surface, kind, 8, color, midleft=(98, y - 2))
		draw_text(surface, note, 7, 'white', midleft=(190, y - 2))

	panel(surface, 308, 180, 'KNOW YOUR ENEMY', RED)
	for i, (image, kind) in enumerate([('red', 'normal'), ('green', 'tough'), ('yellow', 'armored')]):
		x = 120 + i * 180
		image_at(surface, image, (x - 28, 366))
		draw_text(surface, f'HP {ENEMY_TYPES[kind]["hp"]}', 7, 'white', midleft=(x + 4, 356))
		draw_text(surface, f'{ENEMY_TYPES[kind]["score"]} PTS', 6, GREY, midleft=(x + 4, 376))
	y = 440 + 14 * math.sin(pygame.time.get_ticks() / 300)
	light = glow((90, 80), (255, 60, 60))
	surface.blit(light, light.get_rect(center=(92, y)), special_flags=pygame.BLEND_RGB_ADD)
	image_at(surface, 'red', (92, y))
	draw_text(surface, 'GLOWING RED = ABOUT TO DIVE AT YOU', 7, RED, midleft=(150, 426))
	draw_text(surface, f'SHOOT IT MID-DIVE FOR X{DIVE_SCORE_BONUS} POINTS', 7, 'white', midleft=(150, 452))


PAGES = [
	('CONTROLS', page_controls),
	('AMMO + WEAPONS', page_weapons),
	('POWER MOVES', page_power),
	('ITEMS + ENEMIES', page_items),
]


def draw_page(surface, index):
	title, draw = PAGES[index]
	draw_text(surface, 'HOW TO PLAY', 7, GREY, center=(CX, 22))
	draw_text(surface, title, 16, 'white', center=(CX, 52))
	draw(surface)
	for i in range(len(PAGES)):       # 頁數圓點
		x = CX + (i - (len(PAGES) - 1) / 2) * 20
		pygame.draw.circle(surface, 'white' if i == index else (80, 80, 110), (x, 512), 5 if i == index else 3)
