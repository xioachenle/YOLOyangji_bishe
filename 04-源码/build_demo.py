"""Regenerate the portable demonstration predictions with the preserved models."""
from config import ROOT, IMAGES, DATA
import json, random, sys
import vision
import cv2
from services.two_stage import imread_unicode

out = ROOT/'demo'
DATA.mkdir(exist_ok=True)
r = random.Random(790)
names = ['healthy_00402','sick_00770','healthy_00069','sick_00410','healthy_00296','sick_00946','healthy_00341','sick_00030']
for prefix,n in [('healthy',55),('sick',16)]:
    names.extend(r.sample(sorted(x.stem for x in IMAGES.glob(prefix+'*.jpg') if x.stem not in names),n))
records=[]
if '--video-only' in sys.argv:
    records=json.loads((out/'cases.json').read_text(encoding='utf8'))
    records=[r for r in records if not r['frames']]
    names=[]
for i,name in enumerate(names):
    src = IMAGES/(name+'.jpg')
    if not src.exists(): continue
    result = vision.analyze(src,out/src.name,'single' if i in [15,32,45] else 'two')
    records.append(dict(name=src.name,**result))
    print(i,name,len(result['objects']),sum(x['label']=='sick_chicken' for x in result['objects']),flush=True)
    (out/'cases.json').write_text(json.dumps(records),encoding='utf8')
# A local test clip made from a still, explicitly labelled in the UI.
frame=imread_unicode(str(IMAGES/'healthy_00482.jpg'))
h,w=frame.shape[:2]
clip=out/'sample.mp4'
writer=cv2.VideoWriter(str(out/'still.mp4'),cv2.VideoWriter_fourcc(*'mp4v'),12,(800,450))
for i in range(60):
    width=min(w,int(h*16/9))*9//10
    height=width*9//16
    x=round((w-width)*i/59)
    y=(h-height)//2
    writer.write(cv2.resize(frame[y:y+height,x:x+width],(800,450)))
writer.release()
vision.encode(out/'still.mp4',clip)
(out/'still.mp4').unlink()
result=vision.analyze(clip,out/'tracked.mp4')
records.append(dict(name=clip.name,**result))
(out/'cases.json').write_text(json.dumps(records),encoding='utf8')
print('DONE',result)


