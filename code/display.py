"""把固定大小的遊戲畫面放大到視窗或全螢幕。

遊戲邏輯永遠在 SCREEN_WIDTH x SCREEN_HEIGHT 的 canvas 上進行，
所以視窗大小不會影響判定與難度。
"""
import pygame
from pygame._sdl2.video import Window
from settings import SCREEN_WIDTH, SCREEN_HEIGHT

DESKTOP_MARGIN = 140     # 預留給選單列、標題列與 Dock 的高度


class Display:
	def __init__(self):
		desktop = pygame.display.get_desktop_sizes()[0]
		scale = max(1, min(desktop[0] / SCREEN_WIDTH, (desktop[1] - DESKTOP_MARGIN) / SCREEN_HEIGHT))
		self.window_size = int(SCREEN_WIDTH * scale), int(SCREEN_HEIGHT * scale)
		self.fullscreen = False
		self.apply_mode()
		# 明確指定不帶透明度的 32 位元格式，疊到視窗時不會留下透明像素
		self.canvas = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), 0, 32)

	def apply_mode(self):
		if self.fullscreen:
			pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
		else:
			pygame.display.set_mode(self.window_size, pygame.RESIZABLE)
		pygame.mouse.set_visible(not self.fullscreen)
		self.focus_requests = 4
		self.next_request = pygame.time.get_ticks()

	def toggle_fullscreen(self):
		if not self.fullscreen:
			self.window_size = pygame.display.get_surface().get_size()
		self.fullscreen = not self.fullscreen
		self.apply_mode()

	def keep_focus(self):
		"""剛啟動或剛切換全螢幕時，macOS 常把焦點留在別的程式，這裡主動要回來。

		只試幾次；之後使用者自己切走就不再搶。
		"""
		now = pygame.time.get_ticks()
		if self.focus_requests and now >= self.next_request:
			self.focus_requests -= 1
			self.next_request = now + 350
			if not pygame.key.get_focused():
				Window.from_display_module().focus()

	def viewport(self):
		"""畫面在視窗中的位置：保持比例並置中。"""
		window = pygame.display.get_surface().get_rect()
		return pygame.Rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT).fit(window)

	def to_canvas(self, event):
		"""把滑鼠事件的視窗座標換算成遊戲座標。"""
		if event.type not in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
			return event
		view = self.viewport()
		pos = (int((event.pos[0] - view.x) * SCREEN_WIDTH / view.width),
		       int((event.pos[1] - view.y) * SCREEN_HEIGHT / view.height))
		return pygame.event.Event(event.type, {**event.dict, 'pos': pos})

	def present(self):
		self.keep_focus()
		window = pygame.display.get_surface()
		view = self.viewport()
		window.fill('black')
		if view.size == self.canvas.get_size():
			window.blit(self.canvas, view)
		else:
			# 先整數倍放大再平滑縮到目標大小，像素邊緣才不會糊掉或粗細不一
			factor = -(-view.width // SCREEN_WIDTH)
			big = pygame.transform.scale_by(self.canvas, factor)
			window.blit(pygame.transform.smoothscale(big, view.size), view)
		pygame.display.flip()
