"""Publish saved blog content to GitHub in the background."""
import json
import os
from pathlib import Path
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parent
REMOTE = 'https://github.com/Dipalay/neko-blog.git'
pending = threading.Event()
state = {'status': 'idle', 'message': 'Auto publish ready'}
state_lock = threading.Lock()


def set_state(status, message):
    with state_lock:
        state.update(status=status, message=message)


def get_state():
    with state_lock:
        return dict(state)


def git(*args, check=True):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True,
                          text=True, timeout=120, check=check)


def publish():
    data = json.loads((ROOT / 'content.json').read_text())
    paths = ['content.json']
    for item in [*data.get('arts', []), *data.get('songs', []),
                 {'img': (data.get('about') or {}).get('avatar', '')}]:
        for key in ('img', 'file'):
            name = item.get(key, '')
            if not isinstance(name, str):
                continue
            path = Path(name)
            if path.parts and path.parts[0] == 'media' and '..' not in path.parts and (ROOT / path).is_file():
                paths.append(str(path))
    paths = list(dict.fromkeys(paths))
    git('add', '--', *paths)
    diff = git('diff', '--cached', '--quiet', '--', *paths, check=False)
    if diff.returncode == 1:
        git('commit', '--only', '-m', 'Update blog content from admin panel', '--', *paths)
    elif diff.returncode != 0:
        raise RuntimeError('Could not inspect changes')
    git('push', REMOTE, 'HEAD:main')


def worker():
    while True:
        pending.wait()
        pending.clear()
        time.sleep(1)
        set_state('publishing', 'Publishing to GitHub…')
        try:
            publish()
            set_state('published', 'Published to GitHub')
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            set_state('error', 'GitHub publish failed. Check the local server terminal and save again to retry.')
            print('GitHub publish failed:', type(exc).__name__, flush=True)


def schedule():
    set_state('queued', 'Waiting to publish…')
    pending.set()


threading.Thread(target=worker, daemon=True).start()
