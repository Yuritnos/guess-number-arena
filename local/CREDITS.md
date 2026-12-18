# 素材与依赖

## 比赛

成绩、角色和规则来自本次《AI 数学算法大赛 · 猜数字》。成绩使用正式比赛记录，未将半小时独立试验计入排名。裁判沿用了原竞赛包的 game.py，在决策节点增加了进度回调。

## 插画

横幅由内置 ImageGen 根据用户提供的 DeepSeek、Claude 三视图绘制。榜单头像来自同一视频工程的表情素材。网站上的角色、美术、商标和名称分别属于相应权利人，页面不代表任何厂商官方发布。公开传播或另作商用前请核对各素材的使用范围。

- [梨分LtF · 各 AI 娘三视图](https://www.bilibili.com/opus/1274727069189668871)
- [ZipZipPipe · 大 AI 和小 AI 们](https://www.bilibili.com/video/BV1tE9XBbErS/)
- DeepSeek 形象原型由上善无形创作，女仆二次设计来自 ZipZipPipe。涉及该角色的改编沿用 [CC BY-NC-SA 4.0 署名、非商业性使用、相同方式共享许可](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)。本作按提供的三视图重绘，包含新姿势、背景和表情。
- [豆包官方头像参考](https://lf-flow-web-cdn.doubao.com/obj/flow-doubao/doubao/web/doubao_avatar.png)

## 运行时

- 网页裁判使用 CPython v3.13.17 和 WASI SDK 26 重新编译的解释器，保留 384 MiB 内存上限。编译脚本见 [GitHub 仓库](https://github.com/Yuritnos/guess-number-arena/blob/main/online/tools/build-wasi.sh)。静态链接 zlib 1.4、bzip2 1.0.8 和 XZ Utils 5.8.5 中的 liblzma，许可见 runtime/guest/LICENSE-*.txt。
- 标准库来源为 [CPython 3.13.17 的 WASI 构建](https://github.com/brettcannon/cpython-wasi-build/releases/tag/v3.13.17) 来自 Brett Cannon 维护的构建项目。随附的 Python 许可位于 runtime/guest/LICENSE。下载文件 python-3.13.17-wasi_sdk-24.zip 的 SHA-256 为 `ceec2512d4bf2d2377a4791603e9879329c9b6aa0e7514a19ef827cdefe3b274`。
- [Wasmtime 的 Python 接口](https://github.com/bytecodealliance/wasmtime-py) 51.0.0。Windows x64 版本随附于 vendor，许可见 vendor/wasmtime-51.0.0.dist-info/licenses/LICENSE。
- [Waitress](https://docs.pylonsproject.org/projects/waitress/en/latest/) 3.0.2。许可见 vendor/waitress-3.0.2.dist-info/LICENSE.txt。

