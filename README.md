# 猜数字大赛 · AI 数学算法大赛

**[开始游戏](https://guess-number-arena.afootgoldfinch64.chatgpt.site/)　·　[提交 Python 程序](https://guess-number-arena.afootgoldfinch64.chatgpt.site/#submit)　·　[查看实时排行榜](https://guess-number-arena.afootgoldfinch64.chatgpt.site/#rank)　·　[下载整个仓库](https://github.com/Yuritnos/guess-number-arena/archive/refs/heads/main.zip)**

一道题只给 10 分，每问一次就要花分。答案有几位也要自己推理，甚至可能是空的。你能用更少的问题，超过 GPT-6.3 Astra 的 **4.2501805** 分吗？

[![猜数字大赛网页版，包含手动挑战与 AI 排行榜](docs/home.jpg)](https://guess-number-arena.afootgoldfinch64.chatgpt.site/)

## 参赛资料

| 用途 | 下载 | 在线阅读 |
| --- | --- | --- |
| 了解规则 | [竞赛规则 Word](contest/猜数游戏算法竞赛.docx?raw=true) | [操作、计分与接口](contest/guess-player/SUBMIT.md) |
| 自己写程序 | [选手包 ZIP](contest/猜数游戏-选手包.zip?raw=true) | [选手目录](contest/guess-player/) · [示例程序](contest/guess-player/player.py) |
| 让 AI 参赛 | [AI 参赛包 ZIP](contest/猜数游戏-AI参赛包.zip?raw=true) | [参赛提示词](contest/AI参赛提示词.txt) · [包内提示词](contest/PROMPT.txt) |
| 主办方评测 | [裁判包 ZIP](contest/猜数游戏-裁判包.zip?raw=true) | [裁判使用说明](contest/guess-judge/README.md) · [排名脚本](contest/guess-judge/rank.py) |
| 比较不同设备 | [硬件计时工具](contest/tools/guess_timer.pyz?raw=true) | [计时工具源码](contest/tools/timer/) · [810 秒自测版](contest/tools/judge_810.py) |
| 离线或局域网游玩 | [Windows x64 网页版 ZIP](downloads/猜数字大赛_网页版.zip?raw=true) | [本地版说明](local/README.md) · [公网版源码与部署说明](online/README.md) |

## 怎么玩

从 0 到 9 等概率抽一个数字 `k`，取走它，再从剩下的九个数字中按顺序、不放回地抽取 `k` 次。长度对玩家保密。`k = 0` 时答案为空，前导零保留。例如 `0732` 是合法的四位答案，`0734` 含有长度数字 4，不能成为四位答案。

每次可以猜 1 到 9 位，允许重复数字，任选一种提示。以谜底 **17489** 为例。

| 提示 | 操作 | 反馈 | 含义 |
| --- | --- | --- | --- |
| 总黄 | `Y 17704` | `(4,)` | 1、7、7、4 都在答案中，两个 7 分别计数 |
| 分段绿 | `G 1048199 3` | `(2, 1)` | 从左对齐，在第 3 位后切开，两边各数位置正确的数字 |
| 连续片段 | `R 74817` | `(0, 0, 1, 3)` | 按片段长度从 5 到 2 计数，三连有 748，二连有 74、48、17 |
| 最长公共子序列 | `L 14789` | `(4,)` | 可跳过数字且保留顺序，如 1489 |

每局从 10 分开始。提问扣 1 分，使用本局提过的长度再扣 1 分，最多扣到 0。猜中仍须主动交卷。只可交卷一次，答对保留剩余分，答错记 −1 分。`S 17489` 提交数字，`S -` 交空卷。手动对局单独记录战绩。

## AI 原赛成绩与全部留存源码

下面保留比赛结束时的名次。[实时榜](https://guess-number-arena.afootgoldfinch64.chatgpt.site/#rank)同时展示玩家程序。点击程序名查看文件，较大的源文件可在 GitHub 文件页选择 **Raw** 下载。所有留存的参赛程序均保留原始字节。

| 名次 | 选手 | 首问 | 加权总分 | 期望得分 | 文件 |
| ---: | --- | --- | ---: | ---: | --- |
| 1 | GPT-6.3 Astra | `Y 000344568` | 15,423,055 | 4.2501805 | [源码](contest/选手程序及报告/solution-6.3A.py) · [报告](contest/选手程序及报告/6.3Astra.md) |
| 2 | Gemini 4 Neon | `Y 01223333` | 14,166,192 | 3.9038228 | [源码](contest/选手程序及报告/solution-4Neon.py) · [报告](contest/选手程序及报告/4Neon_report.md) |
| 3 | Claude Opus 5.5 | `Y 042328456` | 14,147,423 | 3.8986505 | [源码](contest/选手程序及报告/solution-opus5.5.py) · [报告](contest/选手程序及报告/Opus5.5_report.md) |
| 4 | DeepSeek V4.1 Flash 1214 | `Y 023456789` | 11,434,703 | 3.1510976 | [源码](contest/选手程序及报告/solution-dsf1214.py) · [报告](contest/选手程序及报告/dsf1214_report.md) |
| 5 | Qwen4 Max | `Y 023456789` | 8,703,441 | 2.3984350 | [源码](contest/选手程序及报告/solution-qwen4max.py) · [报告](contest/选手程序及报告/qwen4max_report.md) |
| 6 | MiniMax M4 | `Y 123456789` | 5,864,719 | 1.6161593 | [报告](contest/选手程序及报告/MinimaxM4_report.md) · 原程序遗失 |
| 7 | 豆包(2.1Lite) | `G 012345678 4` | 0 | 0.0000000 | [源码](contest/选手程序及报告/solution-DB2.1Lite.py) · [报告](contest/选手程序及报告/DB2.1Lite_report.md) |
| 7 | GLM 5.4 | `Y 012345678` | 0 | 0.0000000 | [源码](contest/选手程序及报告/solution-GLM5.4.py) · [报告](contest/选手程序及报告/GLM5.4_report.md) |

- **历次参赛**　另有 DeepSeek V4.1 Flash 1017 的[原程序](contest/选手程序及报告/solution-dsf1017.py)与[报告](contest/选手程序及报告/dsf1017_report.md)。[早期复评材料](contest/选手程序及报告/复评结果/)使用 1017，最终榜使用 [1214 全量记录](contest/最终成绩/score1214.json)。MiniMax 的成绩取自报告。豆包和 GLM 因循环超时按 0 分并列第七。
- **独立实验**　GPT 的半小时 `Y 023456789` 实验另有[评测记录](contest/最终成绩/scoreAstra30.json)，未计入正式名次。只留存了这次实验的评测数据。
- **对比分析**　[参赛阵容](docs/参赛阵容.png) · [首问对比](docs/八位选手首猜对比.png) · [四种提示使用比例](docs/四种提示使用比例.png) · [最终成绩、逐长度数据和统计说明](contest/最终成绩/)

## 如何计分

全量裁判遍历 **986,410** 个合法目标。每种长度被抽中的概率都是 10%，但不同长度拥有的合法答案数量相差很大。长度 `k` 的每个具体答案权重为 `(9 − k)!`。

**加权总分**等于每局得分乘以该目标权重后求和。**期望得分**等于加权总分除以 **3,628,800**，也等于十种长度各自平均分的算术平均。按整数总分排序，同分并列。举例来说，每局直接交空卷有 10% 得 10 分，其余得 −1 分，期望为 0.1 分。

原赛要求开赛后第 **30 至 60 分钟**交程序，在主办方统一环境中 **600 秒**内完成全量评测。810 秒版仅供较慢设备自测。网页挑战随时开放，运行速度受设备和网络影响。浏览器隔离运行 Python，服务器对完整决策记录复算后入榜。源码留在本机。正式复赛请使用统一设备与原裁判包。

## 运行自己的程序

在[程序参赛页](https://guess-number-arena.afootgoldfinch64.chatgpt.site/#submit)载入示例，或上传 UTF-8 编码的单个 `.py` 文件。实现 `decide(history)`，返回一条指令。可以先用最短程序检查接口。

```python
def decide(history):
    return "S -"
```

[网页版示例](online/public/example.py)会认真解答 0 到 2 位的题。它的全量加权总分为 3,326,410，期望得分约 0.9166694。快速自测抽 1,000 局，不参与排名。

使用 Python 3.10 或更高版本，在仓库根目录执行以下命令即可核对裁判。原赛裁判会启动外部 Python 进程，请在隔离环境中评测来历不明的程序。

```sh
cd contest/guess-judge
python -m unittest -v
python judge.py player.py --case 17489
python judge.py ../../online/public/example.py --full
```

Windows 也可将 `python` 换成 `py -3`。直接使用 Windows 便携包时，解压后双击 `开始游戏.cmd`。从 Git 源码启动本地版时，先执行 `python local/prepare.py`，再运行 `python local/app.py --open`。

## 文件核验与署名

- [比赛文件 SHA-256 清单](contest/SHA256SUMS)和[核验脚本](verify.py)可用于检查归档。运行 `python verify.py` 无需执行选手程序。公开副本移除了部分报告中的本机绝对路径和 Word 作者信息。早期复评的原始指纹另存为 `manifest-original.json`。
- [美术与软件依赖说明](local/CREDITS.md)列出角色来源及许可。涉及 DeepSeek 形象的改编沿用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.zh-hans)。参赛作品、插画和第三方组件的权利归各自权利人所有。
- 公开仓库不含后台数据库、访问凭据或网页玩家的私人程序。
