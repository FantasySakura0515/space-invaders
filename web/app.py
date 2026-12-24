"""網頁版入口：同一份遊戲程式在瀏覽器（Pyodide）裡執行。

畫面由 pygame 畫到 canvas；音效、搖桿、震動、全螢幕交給 index.html 裡的 JavaScript（js.bridge）。
"""
import os
import sys

os.environ['SDL_AUDIODRIVER'] = 'dummy'     # 聲音改用瀏覽器的 Web Audio
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'code'))

import js
import pygame

import controls
controls.sdl_controller = None              # 避免 SDL 與瀏覽器同時回報同一支搖桿
import main as game_module
from settings import SCREEN_WIDTH, SCREEN_HEIGHT, MAX_DT

bridge = js.bridge
game_module.MENU_ITEMS.remove('QUIT')       # 網頁直接關分頁就好


class WebAudio:
	VOLUMES = game_module.Audio.VOLUMES

	def __init__(self):
		self.apply_volume()
		bridge.playMusic(self.VOLUMES['music'])

	def apply_volume(self):
		bridge.setMuted(not game_module.audio_enabled)

	def play(self, name):
		if game_module.audio_enabled:
			bridge.playSound(name, self.VOLUMES[name])


class WebDisplay:
	@property
	def fullscreen(self):
		return bridge.isFullscreen()

	def toggle_fullscreen(self):
		bridge.toggleFullscreen()


class WebPad:
	"""和 pygame 的 Controller 有相同介面；狀態每幀由 JavaScript 傳入。"""

	def __init__(self):
		self.bits = 0
		self.axes = {}

	def attached(self):
		return True

	def get_axis(self, axis):
		return self.axes.get(axis, 0)

	def get_button(self, button):
		return self.bits >> button & 1

	def rumble(self, low, high, duration):
		bridge.rumble(low, high, duration)
		return True

	def stop_rumble(self):
		bridge.stopRumble()


IGNORED_EVENTS = {pygame.QUIT, pygame.CONTROLLERBUTTONDOWN, pygame.CONTROLLERDEVICEADDED,
                  pygame.CONTROLLERDEVICEREMOVED}

pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
game_module.Audio = WebAudio
game = game_module.Game(screen, display=WebDisplay())
pad = WebPad()


def pause():
	if game.game_state in (game_module.COUNTDOWN, game_module.PLAYING):
		game.do_action('PAUSE')


def frame(dt, focused, bits, left_x, left_y, right_trigger, connected):
	if game.gamepad.connected and not connected:   # 搖桿斷線
		pause()
	game.gamepad.pad = pad if connected else None
	pressed = bits & ~pad.bits if focused else 0
	pad.bits = bits
	pad.axes = {pygame.CONTROLLER_AXIS_LEFTX: left_x * 32767,
	            pygame.CONTROLLER_AXIS_LEFTY: left_y * 32767,
	            pygame.CONTROLLER_AXIS_TRIGGERRIGHT: right_trigger * 32767}

	for event in pygame.event.get():
		if event.type not in IGNORED_EVENTS:
			game.handle_event(event)
	for button in range(pygame.CONTROLLER_BUTTON_MAX):
		if pressed >> button & 1:
			game.handle_pad_button(button)

	game.frame(min(dt, MAX_DT), focused)
	pygame.display.flip()
