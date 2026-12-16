"""Read-only consistency checks. Does not import any submitted program."""
import csv
from hashlib import sha256
import json
from math import factorial, perm
from pathlib import Path
import re
from zipfile import ZipFile
from urllib.parse import unquote

root = Path(__file__).resolve().parent
contest = root / 'contest'
entries = contest / '选手程序及报告'
scores = contest / '最终成绩'
def check(condition, label):
    if not condition:
        raise ValueError(label)

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def main():
    sums = (contest / 'SHA256SUMS').read_text(encoding='utf-8').splitlines()
    for line in sums:
        value, path = line.split('  ', 1)
        check(digest(contest / path) == value, path)
    for name in ['选手包', 'AI参赛包', '裁判包']:
        with ZipFile(contest / f'猜数游戏-{name}.zip') as z:
            for path in z.namelist():
                if not path.endswith('/'):
                    check(z.read(path) == (contest / path).read_bytes(), path)
    historical = load(entries / '复评结果/核验记录/manifest-original.json')
    historical['solution-dsf1214.py'] = load(scores / 'score1214.json')['sha256']
    originals = {k:v for k,v in historical.items() if k.endswith('.py')}
    check(len(originals) == 8 and len(list(entries.glob('*.md'))) == 9, 'file count')
    check({p.name:digest(p) for p in entries.glob('*.py')} == originals, 'source hashes')
    print(f'{len(sums)} contest files, 3 archives, 8 original submissions and 9 reports OK')
    check(sum(perm(9,k) for k in range(10)) == 986410, 'cases')
    with (scores / '正式成绩与半小时实验.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    ai = load(root / 'online/ai.json')
    check(ai == load(root / 'local/ai.json') and len(ai) == 8, 'roster')
    for item, row in zip(ai, [r for r in rows if r['范围']=='正式比赛'], strict=True):
        check(item['name'] == row['选手'] and item['first'] == row['首问'], item['name'])
        check(item['weighted_points'] == int(row['加权总分']), item['name'])
        check(abs(item['weighted_points'] / factorial(10) - float(row['期望得分'])) < 5.1e-11, item['name'])
    for name in ['score1214.json','scoreAstra30.json']:
        data = load(scores / name)
        layers = data['per_length']
        check(data['valid'] and data['cases'] == 986410 and len(layers) == 10, name)
        check(all(d['games'] == perm(9,k) and d['length'] == k for k,d in enumerate(layers)), name)
        total = sum(d['points'] * factorial(9-k) for k,d in enumerate(layers))
        check(total == data['weighted_points'] and total / factorial(10) == data['expected_score'], name)
    print('Final scores, AI table, DeepSeek 1214 and separate experiment OK')
    portable = root / 'downloads/猜数字大赛_网页版.zip'
    check(digest(portable) == 'bcf492990d02a312c9d1a0af32b84e35fb7f5817a22ec9064f6dd88107bce2eb', portable)
    with ZipFile(portable) as z:
        for path in z.namelist():
            rel = path.split('/',1)[-1]
            if not rel.startswith(('vendor/','runtime/')) and not path.endswith('/'):
                check((root/'local'/rel).read_bytes() == z.read(path), path)
    for md in [root/'README.md',root/'online/README.md']:
        for href in re.findall(r'\]\(([^)]+)\)',md.read_text(encoding='utf-8')):
            if not href.startswith(('https://','http://','#')):
                check((md.parent/unquote(href.split('?')[0].split('#')[0])).exists(), href)
    print('Local game archive and documentation links OK')

if __name__ == '__main__':
    main()
