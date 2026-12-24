"""把遊戲打包成純靜態網站，輸出到 web/dist。需要 ffmpeg。

用法：python3 web/build.py
"""
import hashlib
import json
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path

PYODIDE = '314.0.8'
WEB = Path(__file__).resolve().parent
ROOT = WEB.parent
DIST = WEB / 'dist'
CACHE = WEB / '.cache' / PYODIDE
CORE = ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']


def download(name):
	target = CACHE / name
	if not target.exists():
		CACHE.mkdir(parents=True, exist_ok=True)
		url = f'https://cdn.jsdelivr.net/pyodide/v{PYODIDE}/full/{name}'
		with urllib.request.urlopen(url) as response:
			target.write_bytes(response.read())
	return target


def main():
	shutil.rmtree(DIST, ignore_errors=True)
	(DIST / 'pyodide').mkdir(parents=True)
	(DIST / 'audio').mkdir()

	for name in CORE:
		shutil.copy(download(name), DIST / 'pyodide')
	package = json.loads(download('pyodide-lock.json').read_text())['packages']['pygame-ce']
	wheel = download(package['file_name'])
	if hashlib.sha256(wheel.read_bytes()).hexdigest() != package['sha256']:
		raise SystemExit('pygame-ce 檔案雜湊不符')
	shutil.copy(wheel, DIST / 'pyodide')

	for sound in (ROOT / 'audio').glob('*.wav'):
		subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', sound, '-b:a', '128k',
		                DIST / 'audio' / f'{sound.stem}.mp3'], check=True)

	with zipfile.ZipFile(DIST / 'game.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
		archive.write(WEB / 'app.py', 'app.py')
		for folder, pattern in (('code', '*.py'), ('graphics', '*.png'), ('font', '*.ttf')):
			for path in sorted((ROOT / folder).glob(pattern)):
				archive.write(path, f'{folder}/{path.name}')

	shutil.copy(WEB / 'index.html', DIST)
	shutil.copy(WEB / 'game.js', DIST)
	shutil.copy(ROOT / 'graphics' / 'green.png', DIST / 'icon.png')
	shutil.copy(ROOT / 'font' / 'Pixeled.ttf', DIST)
	size = sum(p.stat().st_size for p in DIST.rglob('*') if p.is_file())
	print(f'{DIST}  {size / 1e6:.1f} MB')


if __name__ == '__main__':
	main()
