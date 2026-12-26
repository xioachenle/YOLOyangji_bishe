exec((__import__("pathlib").Path(__file__).parent/"fig.py").read_text("utf8").split("start(675)")[0])
start(1200)
for i,(l,col) in enumerate([('第 1 个标注框',teal),('第 2 个标注框',red),('第 3 个标注框',ink),('第 4 个标注框','#735882')]):
 pass
im=Image.new('RGB',(960,1280),'#f7f9fc');d=ImageDraw.Draw(im)
for i,r in enumerate(next(E.glob("02-*/数据副本/定位/labels/test/wm10283082.txt")).read_text().strip().splitlines()):
 _,x,y,w,h=map(float,r.split());u,v=(x-w/2)*960,(y-h/2)*1280
 col=[teal,red,ink,'#735882'][i]
 d.rectangle((u,v,(x+w/2)*960,(y+h/2)*1280),outline=col,width=8)
 d.line((u-103,v+30,u,v+30),fill=col,width=6);t(u-141,v+30,str(i+1),53,col,True)
save('wmbox')
start(780)
rows=[r for r in csv.DictReader(next(E.glob('03-*/结果/验证逐目标.csv')).open(encoding='utf-8-sig')) if r['集合']=='常规验证' and r['模型']=='B' and r['文件']=='sick_00732.jpg']
def rect(r,k):return [float(r[k+m]) for m in 'xyuv']
def iou(a,b):
 area=lambda x:(x[2]-x[0])*(x[3]-x[1])
 i=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
 return i/(area(a)+area(b)-i)
for j,label in enumerate(['来源标注框','模型异常预测框','两组边界叠加']):
 x=65+605*j
 t(x+222,50,label,45,ink,True)
 d.rectangle((x,115,x+444,707),fill='#f3f7fa',outline='#99a9ae',width=3)
 for i,r in enumerate(rows):
  if j!=2 and i//2!=j:continue
  a,b,u,v=rect(r,'g' if i<2 else 'p')
  c=teal if i<2 else red
  d.rectangle((x+a*.569,115+b*.569,x+u*.569,115+v*.569),outline=c,width=6)
  if j!=2:t(x+a*.569+15,115+b*.569+18,('G' if j==0 else 'B')+str(i%2+1),38,c,True,'lt')
for k in rows[:2]:print([iou(rect(k,'g'),rect(l,'p')) for l in rows[2:]])
save('case732')

