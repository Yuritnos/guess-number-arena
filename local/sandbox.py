"""Compile a fixed CPython runtime, never the uploaded code, on the host.
Child process: only the WASI guest receives the source and public decision history.
"""
import hashlib
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
if os.name == 'nt':
    sys.path.insert(0, str(ROOT / 'vendor'))
from wasmtime import Config, Engine, Module, Store, Linker, WasiConfig

WASM_SHA256 = "19165271f96e2067e5d07e315500202f5a257a5055fbdc3611239abad82f0844"

# This script is passed as a constant argument to the WebAssembly interpreter.
# A command's authority ends at the trusted host's parse() and make_hint().
GUEST = r"""
import sys, types, collections, traceback
def play():
    source = sys.stdin.buffer
    dest = sys.stdout.buffer
    def send(data):
        dest.write(data + b'\n')
        dest.flush()
    class Silent:
        def write(self, text): return len(text)
        def flush(self): pass
    sys.stdout = sys.stderr = Silent()
    try:
        Step = collections.namedtuple('Step', 'kind digits cut reply')
        module = types.ModuleType('solution')
        module.__file__ = 'solution.py'
        sys.modules['solution'] = module
        n = int(source.readline())
        code = source.read(n).decode('utf-8-sig')
        exec(compile(code, 'solution.py', 'exec'), module.__dict__)
        del code
        decide = getattr(module, 'decide', None)
        if not callable(decide):
            raise TypeError('需要定义 decide(history) 函数')
        path = []
        while True:
            request = source.readline()
            if not request: return
            if request == b'0\n':
                path.clear()
            else:
                # Depth-first traversal, transmitted as a change to the previous path.
                depth, k, digits, cut, *values = request.decode('ascii').split()
                del path[int(depth)-1:]
                path.append(Step(k, digits, int(cut), tuple(map(int, values))))
            answer = decide(path.copy())
            if not isinstance(answer, str) or len(answer) > 96 or '\n' in answer or '\r' in answer:
                raise ValueError('decide 必须返回一行指令字符串')
            send(answer.strip().encode('ascii'))
    except BaseException as error:
        where = getattr(error, 'lineno', None)
        tb = error.__traceback__
        while tb:
            if tb.tb_frame.f_code.co_filename == 'solution.py':
                where = tb.tb_lineno
            tb = tb.tb_next
        line = ('第 %d 行 · ' % where) if where else ''
        brief = line + type(error).__name__ + ' · ' + ' '.join(str(error).split())
        send(b'!' + brief[:110].encode('utf-8', 'replace'))
play()
"""

def main():
    root = ROOT / 'runtime' / 'guest'
    binary = (root / 'python.wasm').read_bytes()
    if hashlib.sha256(binary).hexdigest() != WASM_SHA256:
        raise RuntimeError('Unexpected Python/WASI binary')
    config = Config()
    config.cache = True
    engine = Engine(config)
    module = Module(engine, binary)
    store = Store(engine)
    store.set_limits(memory_size=384 * 1024**2)
    wasi = WasiConfig()
    wasi.argv = ['/python.wasm', '-B', '-S', '-c', GUEST]
    wasi.env = [('PYTHONHOME', '/'), ('PYTHONHASHSEED', '0'), ('PYTHONUTF8','1')]
    # No host cwd, network, secrets or submission files. The only mounted directory
    # contains a separately distributed, read-only guest library.
    wasi.preopen_dir(str(root / 'lib'), '/lib', False)
    wasi.inherit_stdin()
    wasi.inherit_stdout()
    store.set_wasi(wasi)
    linker = Linker(engine)
    linker.define_wasi()
    instance = linker.instantiate(store, module)
    instance.exports(store)['_start'](store)

if __name__ == "__main__":
    main()
