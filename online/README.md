# 猜数字大赛公网版

[立即游玩](https://guess-number-arena.afootgoldfinch64.chatgpt.site/) · [程序参赛](https://guess-number-arena.afootgoldfinch64.chatgpt.site/#submit) · [排行榜](https://guess-number-arena.afootgoldfinch64.chatgpt.site/#rank) · [正式比赛裁判](../contest/guess-judge/README.md)

## 本地预览

使用 Node.js 24，在本目录执行下列命令。预览和构建均无需安装其他 npm 依赖。

```sh
node test.mjs
node build.mjs
node preview.mjs
```

访问 [http://127.0.0.1:8327/](http://127.0.0.1:8327/)。预览使用内存 SQLite，重启会重置数据。Windows 的离线联机版本请参见[本地版说明](../local/README.md)。

## 服务组成

- [server.js](server.js) 处理抽题、提示、交卷和排行榜。浏览器生成随机标识，服务器保存其散列。清理浏览器站点数据会丢失本机对局和已登记程序名的管理权。选手详情中可以撤下自己的成绩。
- [public/runner.js](public/runner.js) 在独立 Web Worker 中运行 CPython 3.13 WASI，仅挂载虚拟标准库。Python 收到当前路径的公开历史，可用 `decide(history)` 返回下一步操作。网站不接收 Python 源码。运行时依赖于浏览器的 WebAssembly、DecompressionStream 和 Web Worker 支持。
- [public/engine.js](public/engine.js) 按历史合并目标，深度优先遍历决策树。每条操作编码成 5 字节，包含长度和数值，保留前导零。服务器重新枚举所有 986,410 个合法目标，校验每条操作、全部分支是否交卷和分层权重，自行计算分数。无效、过短或多余的记录都会被拒绝。
- [public/bridge.js](public/bridge.js) 管理运行、取消和本地最近 12 次结果。请求正式网页评测时，倒计时从服务器签发评测编号开始，包含浏览器加载、运算及上传决策记录的时间。快速自测限 30 秒，全量限 600 秒。请保持页面打开。
- 公网服务的资源上限为单文件 12 MiB、WASM 线性内存 384 MiB、每局 512 问、每次全量 240 万条决策，以及所有决策处理的目标个数之和 3,200 万。公开榜最多展示排名靠前的 500 个玩家程序和 8 位 AI。按程序名保留最高分。
- 玩家程序在各自设备上运行，服务器能验证给定决策树的成绩，无法证明源码、生成时间或运行设备相同。比赛复评应使用独立的[正式裁判](../contest/guess-judge/)及统一环境。正式赛的硬件和计时条件与网页不同，运行较慢的搜索策略仍可能超时。

## 可用的 Python 模块

网页与新版 Windows 便携包使用同一份 CPython 3.13.17 WASI 解释器。程序可以直接导入以下模块。

- 压缩与归档支持 `zlib`、`lzma`（XZ 和 .lzma）、`bz2`、`gzip` 与 `zipfile`。涉及文件的操作可使用 `io.BytesIO` 在内存中完成。
- 常用数据格式支持 `base64`、`binascii`、`struct`、`array`、`json` 和 `pickle`。请只反序列化可信数据。
- 算法库包括 `collections`、`itertools`、`math`、`functools`、`bisect`、`heapq`、`operator`、`statistics`、`fractions` 和 `decimal`。

运行时不会挂载本机工程目录，无法联网安装第三方包。`mmap`、`sqlite3`、`multiprocessing` 等模块不可用。内存、程序大小和计时规则不变。超时与导入报错分别处理，评测记录中可查看具体原因。

## 部署

仓库随附可直接构建的静态资源和解释器。`node build.mjs` 会把资源、裁判算法和服务端入口合并到 `dist/server/index.js`。产物是一个 ES 模块，默认导出含 `fetch(request, env)` 的对象。

在支持 Cloudflare Workers 和 D1 的环境中，创建一个独立的 D1 数据库，绑定名为 `DB`。首次部署应用 [drizzle/0000_arena.sql](drizzle/0000_arena.sql) 的表结构，上传构建产物并启用 HTTPS。公网实例的运行数据和托管身份不随源码分发。

## 运行时和许可

如需使用仓库中的便携包重新制作运行时，先在仓库根目录执行 `python local/prepare.py`，再到本目录执行 `python runtime.py`、`node test.mjs` 与 `node build.mjs`。构建脚本对解释器进行 SHA-256 校验，移除调试段，设置内存上限并将标准库打包。

从源码重编时，运行 [Browser Python 工作流](../.github/workflows/wasi.yml)，下载 `browser-python` 构建产物并解压。解释器由 [build-wasi.sh](tools/build-wasi.sh) 静态链接压缩库。完成上述 `local/prepare.py` 步骤后，用 `python runtime.py ../local <解压目录>` 生成资源。检查解释器指纹，同步便携版的解释器、许可和校验值后再发布。`node test.mjs` 检查实际 WASM 中的压缩、解压、损坏数据、ZIP 三种压缩方法和全部目标的复算。

- [CPython 3.13.17](https://github.com/python/cpython/tree/v3.13.17) 使用 WASI SDK 26 构建。[Python 标准库来源](https://github.com/brettcannon/cpython-wasi-build/releases/tag/v3.13.17)及 [Python 许可](public/runtime/LICENSE.txt)。
- [zlib 1.4](public/runtime/LICENSE-zlib.txt)、[bzip2 1.0.8](public/runtime/LICENSE-bzip2.txt) 和 [XZ 5.8.5 的 liblzma](public/runtime/LICENSE-xz.txt) 随包附带许可。liblzma 使用 [0BSD](public/runtime/LICENSE-0BSD.txt)。
- [@bjorn3/browser_wasi_shim 0.4.2](https://github.com/bjorn3/browser_wasi_shim) 随附 [MIT](public/wasi/LICENSE-MIT) 和 [Apache 2.0](public/wasi/LICENSE-APACHE) 许可。
- [插画、角色署名与其他软件许可](../local/CREDITS.md)。
