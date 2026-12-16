"""从仓库内校验过的便携包安装两个运行目录，不覆盖已有文件。"""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
BASE = Path(__file__).resolve().parent
archive = BASE.parent / "downloads/猜数字大赛_网页版.zip"
if sha256(archive.read_bytes()).hexdigest() != "bcf492990d02a312c9d1a0af32b84e35fb7f5817a22ec9064f6dd88107bce2eb":
    raise SystemExit("便携包校验失败。请重新下载仓库。")
with ZipFile(archive) as z:
    for name in z.namelist():
        if name.startswith(("guess-number-web/vendor/", "guess-number-web/runtime/")) and not name.endswith("/"):
            dest = BASE / name.split("/", 1)[1]
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(name))
print("运行环境已就绪。Windows x64 可使用「开始游戏.cmd」。")
