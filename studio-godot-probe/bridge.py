"""Launch a dedicated, headless Godot test process. No editor or resident daemon."""
from collections import deque
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import threading
import time


class Probe:
    def __init__(self, engine, project, *, display_args=("--headless",), timeout=10):
        self.lock = threading.RLock()
        self.logs = deque(maxlen=200)
        self.errors = deque(maxlen=25)
        self.stream = self.conn = self.game = None
        self.home = tempfile.TemporaryDirectory()
        key = secrets.token_hex(32)
        try:
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                listener.listen(1)
                env = dict(os.environ, STUDIO_PROBE_PORT=str(listener.getsockname()[1]),
                           STUDIO_PROBE_KEY=key, SDL_GAMECONTROLLER_IGNORE_DEVICES_EXCEPT="0xffff/0xffff")
                for name in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
                    env[name] = str(Path(self.home.name) / name)
                self.game = subprocess.Popen(
                    [str(engine), "--path", str(project), *display_args, "--audio-driver", "Dummy",
                     "--max-fps", "120"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT, env=env, encoding="utf-8", errors="replace")
                self.reader = threading.Thread(target=self._drain, daemon=True)
                self.reader.start()
                end = time.monotonic() + timeout
                listener.settimeout(.2)
                while time.monotonic() < end and self.game.poll() is None:
                    try:
                        conn, _ = listener.accept()
                    except TimeoutError:
                        continue
                    conn.settimeout(2)
                    stream = conn.makefile("rb")
                    try:
                        hello = json.loads(stream.readline(4096))
                        if isinstance(hello, dict) and hello.get("key") == key:
                            self.version = hello["version"]
                            self.conn, self.stream = conn, stream
                            return
                    except (ValueError, OSError, KeyError):
                        pass
                    stream.close()
                    conn.close()
                raise RuntimeError(f"Probe unavailable. Check autoload and scene. {list(self.errors)}")
        except BaseException:
            self.close()
            raise

    def _drain(self):
        for line in self.game.stdout:
            text = line.strip()[:2048]
            self.logs.append(text)
            if "ERROR:" in text or "WARNING:" in text:
                self.errors.append(text)

    def call(self, op, **kwargs):
        data = (json.dumps(dict(op=op, **kwargs), allow_nan=False) + "\n").encode("ascii")
        if len(data) > 4096:
            raise ValueError("Request exceeds 4096 bytes")
        with self.lock:
            if not self.conn:
                raise RuntimeError("Session closed")
            try:
                self.conn.sendall(data)
                line = self.stream.readline(4 * 1024 * 1024)
                if not line.endswith(b"\n"):
                    raise ConnectionError("Probe disconnected or reply too large")
                result = json.loads(line)
            except (ValueError, OSError):
                self.close()
                raise
            if op == "stats":
                result.update(version=self.version, recent_errors=list(self.errors))
            if "error" in result:
                raise ValueError(result["error"])
            return result

    def close(self):
        with self.lock:
            if self.conn:
                self.stream.close()
                self.conn.close()
                self.conn = None
            if self.game:
                try:
                    self.game.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.game.terminate()
                    try:
                        self.game.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        self.game.kill()
                        self.game.wait()
                self.reader.join(timeout=1)
                self.game.stdout.close()
            self.home.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
