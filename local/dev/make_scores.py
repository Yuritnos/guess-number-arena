import csv,sys,json
from pathlib import Path
data=Path(sys.argv[1])
def rows(name):
 with (data/(name+'.csv')).open('r',encoding='utf-8-sig') as src:return list(csv.DictReader(src))
ids=['astra','gemini','claude','deepseek','qwen','minimax','doubao','glm']
platform={r['选手']:r for r in rows('参赛阵容')}
whole={r['选手']:r for r in rows('四种提示使用比例') if r['统计范围']=='整局提问'}
ais=[]
for k,r in enumerate([r for r in rows('正式成绩与半小时实验') if r['范围']=='正式比赛']):
 name=r['选手']
 info=platform[name]
 points=int(r['加权总分'])
 assert abs(points/3628800-float(r['期望得分']))<1e-9
 def val(key):return float(r[key].strip('%'))/(100 if '%' in r[key] else 1) if r[key] else None
 ratios=[float(whole[name][t+'占比'].strip('%')) for t in ['分段绿','总黄','连续片段','最长公共子序列']] if name in whole else []
 ais.append(dict(id=ids[k],name=name,kind="ai",weighted_points=points,accuracy=val('加权正确率'),mean_queries=val('平均提问次数'),first=r['首问'],env=info['平台'],effort=info['思考强度'],hint_mix=ratios))
assert len(ais)==8
Path('ai.json').write_text(json.dumps(ais,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
