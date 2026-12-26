from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
import math,csv
W=Path(__file__).resolve().parent
E=Path("03-模型训练/实验记录")
ink='#183549'; teal='#086b63'; red='#ab4b23'; line='#447184'
def start(h):
 global im,d
 im=Image.new("RGB",(1800,h),'white');d=ImageDraw.Draw(im)
def save(k): im.save(W/(k+'.png'),dpi=(300,300))
def t(x,y,txt,n=41,c=ink,b=False,a='mm'):
 f=ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if b else 'msyh.ttc'),n)
 d.text((x,y),txt,font=f,fill=c,anchor=a)
def box(x,y,w,h,s,n=40,c=teal,bg='#edf6f3'):
 d.rounded_rectangle((x,y,x+w,y+h),14,fill=bg,outline=c,width=3)
 z=s.split('/')
 for i,l in enumerate(z): t(x+w/2,y+h/2+(i-(len(z)-1)/2)*(n+22),l,n if i==0 else n-4,c if not i else ink,i==0)
def arrow(x,y,u,v):
 d.line((x,y,u,v),fill=line,width=5)
 r=math.atan2(v-y,u-x)
 d.polygon([(u,v)]+[(u-23*math.cos(r+h),v-23*math.sin(r+h)) for h in [-.48,.48]],fill=line)
def row(y,labels,h=130,sz=39):
 w=(1760-90*(len(labels)-1))/len(labels)
 for i,s in enumerate(labels):
  x=20+i*(w+90)
  box(x,y,w,h,s,sz,teal if i%2==0 else ink,'#edf6f3' if i%2==0 else '#eff4f8')
  if i:arrow(x-86,y+h/2,x-6,y+h/2)
start(675)
for i,l in enumerate([['网络图片与标注','相似组隔离','定位与分类对照','跨来源检验'],['实拍视频','逐帧关联','低分框受限续跟','片段回看'],['分批抽样称重','日期与均重','区间增重与外推','逐次回测']]):row(10+161*i,l,110)
for x in [205,665,1135,1594]:arrow(x,450,x,522)
box(20,528,1760,125,'巡检与复核系统    保存原始证据、标明数据来源、记录人工结论',42,ink,'#eff4f8')
save('road')
start(830)
for i,(l,v) in enumerate([('交互层',['巡检与上传','图表与回放','成员与日志','报表导出']),('业务层',['批次与称重','告警状态机','综合评估','权限检查']),('分析层',['YOLOv8 推理','轨迹关联','位移与灰度差','趋势外推']),('存储层',['SQLite 业务表','原件与结果','模型权重','评估快照'])]):
 y=20+i*223
 d.rounded_rectangle((12,y,1787,y+123),14,fill=['#edf6f3','#f1f5f8'][i%2],outline='#a1b6be',width=3)
 t(155,y+62,l,46,teal,True)
 for j,s in enumerate(v):
  x=293+373*j;d.line((x,y+25,x,y+98),fill='#9fbbbe',width=3);t(x+185,y+62,s,40)
 if i!=3:
  arrow(860,y+130,860,y+215);arrow(935,y+215,935,y+130)
save('arch')
start(830)
for i,(x,y,k) in enumerate([(20,325,'场主账号/account'),(482,20,'批次/batch'),(482,325,'巡检/inspection'),(482,630,'设备/device'),(945,20,'称重/weighing'),(945,325,'告警/alert'),(945,630,'读数/reading'),(1408,20,'目标/target'),(1408,325,'处置/event'),(1408,630,'复核/review')]):
 box(x,y,365,155,k,41)
for x,y,u,v in [(386,402,477,402),(848,97,941,97),(848,402,941,402),(848,707,941,707),(1311,402,1403,402),(665,176,665,321)]:arrow(x,y,u,v)
for y in [97,707]:
 d.line([(430,402),(430,y)],fill=line,width=5);arrow(430,y,478,y)
for y,q in [(97,235),(707,560)]:
 d.line([(890,402),(890,q),(1360,q),(1360,y)],fill=line,width=5);arrow(1360,y,1400,y)
t(1000,365,'',20)
t(732,247,'0..1',29,red,True)
t(894,441,'0..1',30,red,True)
save('er')
start(680)
row(14,['输入图像/保持宽高比','单类定位/置信度 ≥ 0.25','裁剪候选框/四边各扩 12%','分类网络/224 × 224'],148)
arrow(1587,167,1587,242)
for i,(x,l) in enumerate([(1360,'异常得分 p/按类别名称映射'),(690,'阈值判定/默认 τ = 0.15'),(20,'巡检汇总/总数、异常数、明细')]):
 box(x,250,420,145,l,38)
 if i:arrow(x+660,320,x+430,320)
arrow(230,400,230,487)
row(495,['异常数 ≥ 1/生成巡检告警','人工核图/观察或排除','复查记录/结案或重开'],155)
save('pipe')
start(640)
row(10,['待复核','观察中','已结案'],90)
for x,k in [(598,'确认'),(1200,'结案')]:t(x,139,k,35,red)
arrow(285,105,285,279);t(397,201,'排除',36,red)
box(20,285,526,100,'已排除')
d.line([(285,385),(285,495),(1754,495),(1754,100)],fill=line,width=5)
d.line([(285,495),(10,495),(10,54)],fill=line,width=5);arrow(10,54,26,54)
t(924,550,'已排除或已结案均可重开，回到待复核',42,ink,True)
t(1130,310,'继续观察时追加事件，状态保持不变',38)
save('state')
start(770)
for i,(title,v) in enumerate([('常规验证',[51,4,1]),('混合观察',[2,5,9]),('外部 RGB',[3,16,1])]):
 y=175+i*183;t(153,y,title,40,ink,True);x=318
 for j,num in enumerate(v):
  w=1438*num/sum(v)
  d.rectangle((x,y-55,x+w,y+55),fill=[teal,'#a34720','#596e85'][j])
  t(x+w/2,y,str(num),36 if w>=45 else 26,'white',True);x+=w
for i,s in enumerate(['匹配并判异常','没有匹配框','匹配后判健康']):
 x=310+485*i;d.rectangle((x,660,x+44,704),fill=[teal,'#a34720','#596e85'][i]);t(x+65,681,s,39,ink,False,'lm')
t(1035,48,'各行按异常标注总数归一化，框内为目标数',36)
save('source')
start(865)
rows=list(csv.DictReader(next(E.glob('05-*/结果/跟踪配对对比.csv')).open(encoding='utf-8-sig')))
rows.sort(key=lambda a:-int(a['原间断']))
for j in [0,50,100,150,200,250]:
 x=151+j*5.6;d.line((x,90,x,824),fill='#dae3e6',width=3);t(x,46,str(j),34)
for i,r in enumerate(rows):
 y=114+i*62;t(73,y,r['素材'],36,ink,True)
 a,b=int(r['原间断']),int(r['新间断'])
 d.line((151+5.6*b,y,151+5.6*a,y),width=7,fill='#afc1c9')
 for val,c in [(a,red),(b,teal)]:
  x=151+5.6*val;d.ellipse((x-12,y-12,x+12,y+12),fill=c)
 t(1745 if i==0 else 240+5.6*a,y,f'{a}→{b}',31,ink)
t(1320,590,'橙色为原流程，绿色为受限续跟',37,ink,True)
t(1320,655,'横轴为同号间断次数',36)
save('tracks')
