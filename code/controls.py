"""把鍵盤與搖桿統一成同一種輸入。

用 SDL 的 GameController 對應表，PS4 / PS5 / Xbox 搖桿都會自動對到相同位置的按鍵。
SDL 的命名是 Xbox 式：A = ✕、B = ○、X = □、Y = △。
"""
import os
from dataclasses import dataclass

import pygame

try:
	from pygame._sdl2 import controller as sdl_controller
except ImportError:      # 網頁版沒有這個模組，搖桿改由瀏覽器提供（見 web/app.py）
	sdl_controller = None

STICK_DEADZONE = 0.22
TRIGGER_THRESHOLD = 0.35
MENU_STICK_ON = 0.6      # 搖桿推超過這裡算按一次方向
MENU_STICK_OFF = 0.3     # 回到這裡以內才能再按下一次


def configure_sdl():
	"""搖桿相關的 SDL 選項，必須在 pygame.init() 之前呼叫。"""
	# 自己判斷焦點（Game.update_focus），不讓 SDL 悄悄丟掉放開按鍵的訊號，否則回來時會卡鍵
	os.environ.setdefault('SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS', '1')
	# PS 搖桿用藍牙連線時，預設不能震動
	os.environ.setdefault('SDL_JOYSTICK_HIDAPI_PS5_RUMBLE', '1')
	os.environ.setdefault('SDL_JOYSTICK_HIDAPI_PS4_RUMBLE', '1')


@dataclass
class Controls:
	"""一幀的持續輸入：move 是 -1 到 1，fire 是是否按住射擊。"""
	move: float = 0.0
	fire: bool = False


def apply_deadzone(value):
	"""去掉搖桿漂移，並讓死區外的範圍重新從 0 開始，微調才會順。"""
	size = abs(value)
	if size < STICK_DEADZONE:
		return 0.0
	scaled = min(1.0, (size - STICK_DEADZONE) / (1 - STICK_DEADZONE))
	return scaled if value > 0 else -scaled


class Gamepad:
	def __init__(self):
		self.pad = None
		self.active = True       # 視窗沒有焦點時為 False：不收輸入也不震動
		self.menu_ready = True
		if sdl_controller is None:
			return
		try:
			sdl_controller.init()
			self.connect()
		except pygame.error:
			pass   # 沒有搖桿子系統時仍可用鍵盤

	@property
	def connected(self):
		return self.pad is not None

	def connect(self):
		if (self.pad and self.pad.attached()) or sdl_controller is None:
			return False
		for index in range(sdl_controller.get_count()):
			if sdl_controller.is_controller(index):
				try:
					self.pad = sdl_controller.Controller(index)
				except pygame.error:
					continue
				return True
		return False

	def refresh(self):
		"""裝置拔除時呼叫，回傳是否失去了正在使用的搖桿。"""
		if self.pad and not self.pad.attached():
			self.pad = None
			return True
		return False

	def axis(self, axis):
		return self.pad.get_axis(axis) / 32767 if self.pad and self.active else 0.0

	def button(self, button):
		return bool(self.pad and self.active and self.pad.get_button(button))

	def move(self):
		if self.button(pygame.CONTROLLER_BUTTON_DPAD_LEFT):
			return -1.0
		if self.button(pygame.CONTROLLER_BUTTON_DPAD_RIGHT):
			return 1.0
		return apply_deadzone(self.axis(pygame.CONTROLLER_AXIS_LEFTX))

	def fire(self):
		return (self.button(pygame.CONTROLLER_BUTTON_A)
		        or self.axis(pygame.CONTROLLER_AXIS_TRIGGERRIGHT) > TRIGGER_THRESHOLD)

	def menu_step(self, axis=pygame.CONTROLLER_AXIS_LEFTY):
		"""左類比往某個方向推一次，只回傳一次 -1 / 1。"""
		value = self.axis(axis)
		if abs(value) < MENU_STICK_OFF:
			self.menu_ready = True
		elif abs(value) > MENU_STICK_ON and self.menu_ready:
			self.menu_ready = False
			return 1 if value > 0 else -1
		return 0

	def rumble(self, low, high, duration):
		if self.pad and self.active:
			self.pad.rumble(low, high, duration)

	def stop_rumble(self):
		if self.pad:
			self.pad.stop_rumble()


def read_controls(keys, gamepad):
	move = gamepad.move()
	keyboard = ((keys[pygame.K_RIGHT] or keys[pygame.K_d])
	            - (keys[pygame.K_LEFT] or keys[pygame.K_a]))
	if keyboard:
		move = float(keyboard)
	return Controls(move, bool(keys[pygame.K_SPACE]) or gamepad.fire())
