"""选手只需提交这个文件，保留 decide(history) 接口。
history 按先后顺序保存本局已经得到的提示，第一步的 history 是空列表。
每一步 h 有 h.kind, h.digits, h.cut, h.reply 四个字段。h.reply 始终为元组。
函数每次返回一条字符串指令。不要自行读写标准输入输出，也不要依赖调用顺序。
"""

# 按赛规中的 17489 演示四种提示。仅用于检验接口，不是求解策略。
EXAMPLE = (
    ("G 1048199 3", (2, 1)),   # 分段绿，切在第 3 位之后
    ("Y 17704", (4,)),         # 总黄
    ("R 74817", (0, 0, 1, 3)), # 连续片段统计
    ("L 14789", (4,)),         # 最长公共子序列
)


def decide(history):
    # 改写这个函数即可参赛。下面的示例在偏离演示路径时直接提交空序列。
    i = len(history)
    if i and history[-1].reply != EXAMPLE[i - 1][1]:
        return "S -"
    if i == len(EXAMPLE):
        return "S 17489"
    return EXAMPLE[i][0]
