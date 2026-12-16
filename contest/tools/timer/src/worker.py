"""在单独的 Python 进程中加载一个选手文件。与 judge.py 通过标准输入输出通信。"""
import runpy
import sys
from typing import NamedTuple


class Step(NamedTuple):
    kind: str
    digits: str
    cut: int
    reply: tuple


def main():
    choose = runpy.run_path(sys.argv[1])["decide"]
    stream = sys.stdin.buffer
    for header in stream:
        history = []
        for _ in range(int(header)):
            kind, digits, cut, *values = stream.readline().decode("ascii").split()
            history.append(Step(kind, digits, int(cut), tuple(map(int, values))))
        answer = choose(history)
        if not isinstance(answer, str) or "\n" in answer or "\r" in answer:
            raise ValueError("decide(history) must return one line of text")
        print(answer, flush=True)


if __name__ == "__main__":
    main()
