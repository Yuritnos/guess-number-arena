"""猜数字大赛 · 短题入门示例。复制后修改 decide(history) 即可参赛。
先判断空序列，再用重复数字给成员编码。本例只认真解 0 至 2 位。
长题采用固定猜测，留给你优化。不要使用输入输出、文件或网络。
"""
def decide(history):
    if not history:
        return "Y 023456789"

    count = history[0].reply[0]
    if count == 0:
        # 一位答案不可能是 1，所以这时答案只能为空。
        return "S -"
    if count > 2:
        return "S 012345678"
    if len(history) == 1:
        return "Y 1"
    length = count + history[1].reply[0]
    if length > 2:
        return "S 012345678"

    # 每组的三个数字分别写 1、2、4 次。总黄的三个二进制位
    # 就代表了这三个数字在不在答案里。
    groups = ["0112222", "3445555", "6778888"]
    found = ""
    for i, digits in enumerate(groups):
        if len(found) == length:
            break
        if len(history) == i + 2:
            return "Y " + digits
        mask = history[i + 2].reply[0]
        for j in range(3):
            if mask & (1 << j):
                found += str(i * 3 + j)
    if len(found) < length:
        found += "9"

    # 两个数字只有两种顺序。比较一次位置就够了。
    if length == 2:
        if history[-1].kind != "G":
            return "G " + found + " 1"
        if history[-1].reply[0] == 0:
            found = found[::-1]
    return "S " + found
