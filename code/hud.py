"""抬頭顯示器：血條、子彈條、大招、衝刺、分數、武器欄、連擊，以及 Boss 血條。"""
import pygame
from pickup import draw_icon
from resources import draw_text, rainbow
from settings import (SCREEN_WIDTH, SCREEN_HEIGHT, HUD_HEIGHT, WEAPONS, AMMO_MAX, AMMO_LOW,
                      ULT_MAX, ULT_TIME, DASH_COOLDOWN, BUFF_TIME, PICKUPS)

ROW_1 = 18      # 第一列中線
ROW_2 = 45      # 第二列中線

# HUD 上可以用滑鼠點的位置
PAUSE_BUTTON_RECT = pygame.Rect(SCREEN_WIDTH - 136, 6, 24, 24)


def weapon_icon_rect(index):
	return pygame.Rect(SCREEN_WIDTH - 100 + index * 30, 6, 24, 24)


def draw_pause_button(surface):
	rect = PAUSE_BUTTON_RECT
	pygame.draw.rect(surface, (50, 50, 50), rect)
	pygame.draw.rect(surface, (110, 110, 110), rect, 1)
	pygame.draw.rect(surface, 'white', (rect.x + 7, rect.y + 6, 3, 12))
	pygame.draw.rect(surface, 'white', (rect.x + 14, rect.y + 6, 3, 12))


def hp_color(ratio):
	if ratio > 0.5:
		return (90, 220, 110)
	if ratio > 0.25:
		return (240, 200, 60)
	return (235, 70, 70)


def draw_bar(surface, rect, ratio, color, border='white'):
	ratio = max(0, min(1, ratio))
	pygame.draw.rect(surface, (60, 60, 60), rect)
	fill = pygame.Rect(rect.x, rect.y, int(rect.width * ratio), rect.height)
	pygame.draw.rect(surface, color, fill)
	pygame.draw.rect(surface, border, rect, 1)

def draw_weapon_icon(surface, number, rect, unlocked, selected):
	color = WEAPONS[number]['color']
	if not unlocked:
		pygame.draw.rect(surface, (70, 70, 70), rect, 1)
		draw_text(surface, number, 8, (90, 90, 90), center=rect.center)
		return

	pygame.draw.rect(surface, (50, 50, 50), rect)
	pygame.draw.rect(surface, 'white' if selected else (110, 110, 110), rect, 2 if selected else 1)
	cx, cy = rect.centerx, rect.centery + 2
	if number == 1:
		pygame.draw.rect(surface, color, (cx - 1, cy - 7, 3, 10))
	elif number == 2:
		for dx in (-6, 0, 6):
			pygame.draw.line(surface, color, (cx, cy + 3), (cx + dx, cy - 7), 2)
	else:
		pygame.draw.rect(surface, color, (cx - 4, cy - 8, 9, 12))
	draw_text(surface, number, 6, 'white', topleft=(rect.x + 2, rect.y - 6))


def blink(period=160):
	return pygame.time.get_ticks() // period % 2 == 0


def ammo_color(player):
	if player.is_star:
		return rainbow()
	if player.overheated:
		return (255, 60, 60) if blink(90) else (150, 40, 40)
	if player.ammo <= AMMO_LOW:
		return (255, 150, 60)
	return WEAPONS[player.current_weapon]['color']


def draw_ship_ammo(surface, player):
	"""船底的貼身子彈條，不用把視線移到上方就能看到。"""
	rect = pygame.Rect(0, 0, 64, 6)
	rect.midtop = (player.rect.centerx, player.rect.bottom + 5)
	rect.clamp_ip(surface.get_rect())
	draw_bar(surface, rect, player.ammo / AMMO_MAX, ammo_color(player), (110, 110, 130))
	if player.overheated:
		draw_text(surface, 'OVERHEAT', 6, (255, 90, 90), center=(rect.centerx, player.rect.top - 34))


def draw_combo(surface, combo, multiplier):
	if combo < 2:
		return
	color = [(150, 170, 200), (90, 220, 255), (120, 255, 150), (255, 210, 70), (255, 100, 200)][multiplier - 1]
	draw_text(surface, f'X{multiplier}', 20, color, midleft=(14, SCREEN_HEIGHT - 175))
	draw_text(surface, f'{combo} COMBO', 7, color, midleft=(14, SCREEN_HEIGHT - 138))


def draw_hud(surface, player, stage_number, score, boss=None):
	pygame.draw.rect(surface, (15, 15, 30), (0, 0, SCREEN_WIDTH, HUD_HEIGHT))
	pygame.draw.line(surface, (80, 80, 120), (0, HUD_HEIGHT), (SCREEN_WIDTH, HUD_HEIGHT))

	# 第一列：血條、關卡、分數
	draw_text(surface, 'HP', 8, 'white', midleft=(10, ROW_1 - 2))
	ratio = player.hp / player.max_hp
	draw_bar(surface, pygame.Rect(36, 12, 110, 12), ratio, hp_color(ratio))
	draw_text(surface, player.hp, 6, 'white', midleft=(152, ROW_1 - 2))
	draw_text(surface, f'STAGE {stage_number}', 8, 'white', midleft=(200, ROW_1 - 2))
	draw_text(surface, f'SCORE {score}', 8, 'white', midleft=(300, ROW_1 - 2))

	# 武器欄
	draw_pause_button(surface)
	for i, number in enumerate(sorted(WEAPONS)):
		draw_weapon_icon(surface, number, weapon_icon_rect(i),
		                 number in player.unlocked_weapons, number == player.current_weapon)

	# 第二列：子彈、大招、衝刺、增益
	draw_text(surface, 'AMMO', 6, 'white', midleft=(10, ROW_2 - 2))
	draw_bar(surface, pygame.Rect(44, ROW_2 - 5, 140, 10), player.ammo / AMMO_MAX, ammo_color(player))
	ready = player.ult >= ULT_MAX
	color = (255, 255, 255) if ready and blink() else (255, 90, 210)
	ult_ratio = player.ult / ULT_MAX
	if player.is_star:      # 大招中改為顯示剩餘時間
		color, ult_ratio = rainbow(), player.ult_timer / ULT_TIME
	draw_text(surface, 'ULT', 6, color, midleft=(200, ROW_2 - 2))
	draw_bar(surface, pygame.Rect(226, ROW_2 - 5, 130, 10), ult_ratio, color)
	if player.is_star:
		draw_text(surface, 'UNLIMITED', 6, (20, 20, 40), center=(114, ROW_2 - 2))
	if ready:
		draw_text(surface, 'READY', 6, (40, 0, 40), center=(291, ROW_2 - 2))
	dash_ratio = 1 - player.dash_cd / DASH_COOLDOWN
	color = (90, 220, 255) if dash_ratio >= 1 else (70, 100, 130)
	draw_text(surface, 'DASH', 6, color, midleft=(372, ROW_2 - 2))
	draw_bar(surface, pygame.Rect(406, ROW_2 - 5, 50, 10), dash_ratio, color)

	x = SCREEN_WIDTH - 118
	active = [(name, left / BUFF_TIME) for name, left in player.buffs.items() if left > 0]
	if player.shield:
		active.insert(0, ('SHIELD', 1))
	for name, left in active:
		color = PICKUPS[name]['color']
		draw_icon(surface, name, (x, ROW_2 - 2), color)
		pygame.draw.rect(surface, color, (x - 10, ROW_2 + 9, int(20 * left), 2))
		x += 34

	# Boss 血條，只在母艦時顯示
	if boss is not None:
		bar = pygame.Rect(60, HUD_HEIGHT + 6, SCREEN_WIDTH - 120, 10)
		color = (255, 60, 200) if not boss.enraged else (255, 40, 40)
		draw_bar(surface, bar, boss.hp / boss.max_hp, color)
		draw_text(surface, 'BOSS', 6, color, midright=(bar.left - 6, bar.centery - 2))
