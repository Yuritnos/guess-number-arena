"""从仓库内校验过的便携包安装两个运行目录，只替换已知上一版解释器。"""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
BASE = Path(__file__).resolve().parent
archive = BASE.parent / "downloads/猜数字大赛_网页版.zip"
if sha256(archive.read_bytes()).hexdigest() != "359126de7039c1cfd4007e4ce23831634e5ce9b5d78a5aee105c363b426c9702":
    raise SystemExit("便携包校验失败。请重新下载仓库。")
with ZipFile(archive) as z:
    for name in z.namelist():
        if name.startswith(("guess-number-web/vendor/", "guess-number-web/runtime/")) and not name.endswith("/"):
            dest = BASE / name.split("/", 1)[1]
            upgrade = (name.endswith('/runtime/guest/python.wasm') and dest.is_file()
                       and not dest.is_symlink() and sha256(dest.read_bytes()).hexdigest()
                       == '19165271f96e2067e5d07e315500202f5a257a5055fbdc3611239abad82f0844')
            if upgrade or not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(name))
print("运行环境已就绪。Windows x64 可使用「开始游戏.cmd」。")
