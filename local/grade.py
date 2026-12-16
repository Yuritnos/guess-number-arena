"""Trusted scorer. Each submission gets a fresh, resource-bounded WASI child."""
from __future__ import annotations
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

from game import evaluate, summarize, targets

ROOT = Path(__file__).resolve().parent
LIMIT = {'full': 600, 'sample': 30}
SAMPLES = 100
SEED = 20261212
MAX_SOURCE = 12 * 1024**2

class GradingError(Exception):
    pass

class Interrupted(GradingError):
    pass

def grade(source: bytes, mode: str, cancel: threading.Event, progress=None):
    if not 0 < len(source) <= MAX_SOURCE:
        raise GradingError("程序须在 12 MiB 以内，且不能为空。")
    started = time.monotonic_ns()
    deadline = started + LIMIT[mode] * 1_000_000_000
    closed = threading.Event()
    proc = subprocess.Popen(
        [sys.executable, '-I', '-B', '-u', str(ROOT/'sandbox.py')],
        cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, close_fds=True,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    def watch():
        while not closed.is_set():
            remaining = (deadline-time.monotonic_ns()) / 1e9
            if cancel.is_set() or remaining < 0:
                if proc.poll() is None:
                    proc.kill()
                break
            closed.wait(min(0.12,remaining))
    watcher = threading.Thread(target=watch, daemon=True)
    watcher.start()
    def check():
        if cancel.is_set():
            raise Interrupted("评测已取消。")
        if time.monotonic_ns() > deadline:
            raise GradingError(f"超过 {LIMIT[mode]} 秒，评测无效。请检查死循环或降低搜索量。")
    calls = 0
    first = None
    def request(history):
        nonlocal calls, first
        calls += 1
        msg = (str(len(history))+' '+history[-1]+'\n').encode('ascii') if history else b'0\n'
        proc.stdin.write(msg)
        proc.stdin.flush()
        line = proc.stdout.readline(512)
        check()
        if not line or not line.endswith(b'\n'):
            raise GradingError("程序中断或输出过长，请检查内存、代码和返回值。")
        if line.startswith(b'!'):
            raise GradingError(line[1:].decode('utf-8','replace').strip()[:150])
        if len(line)>97 or not line.isascii():
            raise GradingError("需要返回不超过 96 个字符的单行 ASCII 指令。")
        cmd = line.decode('ascii').strip()
        if not history:
            first = cmd
        return cmd
    try:
        proc.stdin.write((str(len(source))+'\n').encode('ascii'))
        proc.stdin.write(source)
        proc.stdin.flush()
        secrets = targets() if mode=='full' else targets(SAMPLES, SEED)
        rows, calls = evaluate(secrets, request, check_time=check, progress=progress)
        result = summarize(rows, mode)
    except (OSError, BrokenPipeError) as e:
        check()
        raise GradingError("运行环境中断，本次未计分。") from e
    except (ValueError, OverflowError) as e:
        raise GradingError(str(e)[:220]) from e
    finally:
        closed.set()
        if proc.poll() is None:
            proc.kill()
        for stream in (proc.stdin,proc.stdout):
            try:
                stream.close()
            except OSError:
                pass
        proc.wait()
        watcher.join()
    check()
    result.update(first=first, decisions=calls, elapsed=(time.monotonic_ns()-started)/1e9)
    return result
