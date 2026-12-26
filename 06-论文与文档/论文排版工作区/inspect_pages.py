from pathlib import Path
from PIL import Image, ImageDraw
import subprocess,sys
W=Path(__file__).resolve().parent
pop=Path(sys.executable).parents[1]/'native/poppler/Library/bin/pdftoppm.exe'
subprocess.run([str(pop),'-r','90','-png',str(W/'paper.pdf'),str(W/'view')],check=True)
for j in range(0,46,8):
 a=Image.new("RGB",(4*365,2*530),'#cdcdcd')
 for i in range(j+1,min(47,j+9)):
  p=Image.open(W/f'view-{i:02}.png')
  p.thumbnail((360,509));x=(i-j-1)%4*365;y=(i-j-1)//4*530
  a.paste(p,(x,y)); ImageDraw.Draw(a).text((x+160,y+510),str(i),fill='black')
 a.save(W/f'qa{j//8}.jpg',quality=92)
