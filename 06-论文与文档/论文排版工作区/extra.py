from pathlib import Path
import csv,random,json
W=Path(__file__).resolve().parent
E=next(Path("03-模型训练/实验记录").glob("03-*/结果"))
rows=[r for r in csv.DictReader((E/'验证逐目标.csv').open(encoding='utf-8-sig')) if r['集合']=='常规验证']
from collections import Counter,defaultdict
random.seed(42)
out={}
for name in ['A','B','D3']:
 d=defaultdict(lambda:[0,0,0,0])
 for r in rows:
  if r['模型']!=name: continue
  v=d[r['文件']]
  v[0]+=int(r['真类']=='1')
  v[1]+=int(r['固定输出']=='1')
  v[2]+=int(r['真类']=='1' and r['固定输出']=='1')
  v[3]+=int(r['选阈输出']=='1')
 print(name,len(d),list(map(sum,zip(*d.values()))))
 a=list(d.values())
 c=Counter((int(n>0),int(p>0)) for n,p,t,b in a)
 ct=Counter((int(n>0),int(b>0)) for n,p,t,b in a)
 print(c,ct)
 print(sum(1 for n,p,t,b in a if n and p and not t))
 scores=[]
 for _ in range(10000):
  n,p,t,b=map(sum,zip(*random.choices(a,k=len(a))))
  if n:scores.append(t/n)
 scores.sort()
 out[name]=dict(matrix={str(k):v for k,v in c.items()},recall=[scores[249],scores[9749]])
 print(out[name])
(W/'按图统计.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8')
