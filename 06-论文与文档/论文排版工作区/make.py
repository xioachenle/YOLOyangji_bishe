from pathlib import Path
import re,sys,json,collections
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as A,WD_TAB_ALIGNMENT as TA,WD_TAB_LEADER as TL
from docx.enum.table import WD_TABLE_ALIGNMENT as T,WD_CELL_VERTICAL_ALIGNMENT as V
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement as O
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from PIL import Image
W=Path(__file__).resolve().parent
E=Path('03-模型训练/实验记录');S=next(E.glob('10-*'))
D=Document()
title='基于深度学习的散养鸡生长状态健康监测系统的设计与实现'
D.core_properties.title=title
D.core_properties.author='张宸铭'
D.core_properties.subject='计算机科学与技术本科毕业设计论文'
def node(k,**a):
 n=O('w:'+k)
 for key,v in a.items():n.set(qn('w:'+key),str(v))
 return n
def font(r,n=12,b=False,cn='宋体',en='Times New Roman',color='111111'):
 r.font.name=en;r.font.size=Pt(n);r.font.bold=b;r.font.color.rgb=RGBColor.from_string(color)
 prop=r._element.get_or_add_rPr()
 pr=prop.rFonts
 for a in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
  pr.attrib.pop(qn('w:'+a),None)
 pr.set(qn('w:eastAsia'),cn)
 return r
for s,n in [('Normal',12),('Title',20),('Heading 1',17),('Heading 2',14),('Heading 3',12),('Caption',10.5)]:
 st=D.styles[s];font(st,n,'Heading' in s or s=='Title','黑体' if s.startswith('Heading') else '宋体')
 st.font.italic=False;st.paragraph_format.space_before=Pt(0);st.paragraph_format.space_after=Pt(0)
 for el in st.element.xpath('./w:pPr/w:pBdr'):el.getparent().remove(el)
def layout(p,ln=21,up=0,down=4,align=A.JUSTIFY,ind=0,keep=False):
 f=p.paragraph_format;f.line_spacing=Pt(ln) if ln else 1.0;f.space_before=Pt(up);f.space_after=Pt(down)
 f.first_line_indent=Pt(ind);f.widow_control=True;f.keep_with_next=keep;f.alignment=align
 f._element.get_or_add_pPr() if False else None
 p._p.get_or_add_pPr().append(node('snapToGrid',val=0))
 return p
def run(p,s,n=12,b=False,cn='宋体',en='Times New Roman'):
 r=font(p.add_run(s),n,b,cn,en)
 return r
def para(txt='',n=12,b=False,cn='宋体',style='Normal',**kw):
 p=layout(D.add_paragraph(style=style),**kw)
 if txt:run(p,txt,n,b,cn)
 return p
def field(p,code,value):
 r=run(p,'',10.5);r._r.append(node('fldChar',fldCharType='begin'))
 instr=node('instrText');instr.set(qn('xml:space'),'preserve');instr.text=code;r._r.append(instr);r._r.append(node('fldChar',fldCharType='separate'))
 run(p,str(value),10.5);run(p,'',10.5)._r.append(node('fldChar',fldCharType='end'))
def sect(s,fmt,first=False):
 s.page_width=Cm(21);s.page_height=Cm(29.7);s.left_margin=Cm(2.65);s.right_margin=Cm(2.45);s.top_margin=Cm(2.45);s.bottom_margin=Cm(2.25)
 s.header_distance=Cm(1.32);s.footer_distance=Cm(1.23)
 s.different_first_page_header_footer=first
 s._sectPr.append(node('pgNumType',fmt=fmt,start=0 if first else 1))
 for obj in [s.header,s.footer]:obj.is_linked_to_previous=False
 h=layout(s.header.paragraphs[0],16,0,0,A.CENTER)
 font(h.add_run(title),9,False,'宋体',color='555555')
 field(layout(s.footer.paragraphs[0],16,0,0,A.CENTER),' PAGE ','1')
sect(D.sections[0],'upperRoman',True)
para('本科毕业设计（论文）',23,True,'黑体',ln=42,align=A.CENTER,up=55,down=68)
para('基于深度学习的散养鸡生长状态\n健康监测系统的设计与实现',21,True,'黑体','Title',ln=39,align=A.CENTER,down=86)
for label,v in [('学生姓名','张宸铭'),('学　　号','252430407'),('专　　业','计算机科学与技术'),('指导教师','荣强')]:
 p=para(ln=33,align=A.LEFT,ind=103,down=1)
 run(p,label+'　　 ',14,False,'黑体');run(p,v,14)
para('二〇二六年十二月',14,align=A.CENTER,ln=28,up=86)
data=(W/'正文.txt').read_text('utf8').strip()
pages=[k.strip().splitlines() for k in data.split('@') if k.strip()]
refs=(W/'refs.txt').read_text('utf8').strip().splitlines()
titles={};idx=0
for i,ls in enumerate(pages):
 for j,s in enumerate(ls):
  if (j==0 or s.startswith('#')) and not s.startswith('##') and i>=2 and '（续）' not in s:
   idx+=1;titles[s]=('mark'+str(idx),i-1,1 if s.startswith('#') else 0)
def bookmark(p,s):
 key,num,lv=titles[s];uid=key[4:]
 p._p.insert(1,node('bookmarkStart',id=uid,name=key));p._p.append(node('bookmarkEnd',id=uid))
def toc():
 groups=[[],[]]
 for s,(key,num,lv) in titles.items():
  if s.startswith('#A.'):continue
  groups[int(num>=19)].append((s,key,num,lv))
 for gi,group in enumerate(groups):
  print('toc',len(group))
  p=para('目　录' if gi==0 else '目录（续）',17,True,'黑体',ln=31,align=A.CENTER,down=10)
  p.paragraph_format.page_break_before=True
  for s,key,num,lv in group:
   p=para(ln=22,align=A.LEFT,down=0,up=3 if lv==0 else 0,ind=18*lv)
   p.paragraph_format.tab_stops.add_tab_stop(Cm(15.6),TA.RIGHT,TL.DOTS)
   tag=node('hyperlink',anchor=key)
   r=run(p,s.lstrip('#'),11.5 if lv else 12,lv==0,'宋体' if lv else '黑体');tag.append(r._r);p._p.append(tag)
   run(p,'\t',11)
   field(p,' PAGEREF '+key+' \\h ',num)
 sec=D.add_section(WD_SECTION.NEW_PAGE)
 sect(sec,'decimal')
def table(s,small=0):
 caption,*lines=s[1:].split('|');rows=[a.split('/') for a in lines];count=len(rows[0])
 para(caption,10.5,True,'宋体','Caption',ln=18,align=A.CENTER,up=3,down=3,keep=True)
 tbl=D.add_table(rows=0,cols=count);tbl.autofit=False;tbl.alignment=T.CENTER
 key=caption.split('　')[0]
 widths={'表2-1':[26,17,19,18,20],'表2-2':[23,35,42],'表2-3':[23,38,39],'表3-1':[32,21,22,25],'表3-2':[33,36,31],'表4-1':[15,33,52],'表4-2':[22,46,32],'表6-1':[29,13,19,21,18],'表6-2':[12,14,16,16,15,11,16],'表6-3':[15,21,21,22,21],'表6-4':[23,18,21,15,23],'表6-5':[20,18,18,20,24],'表6-6':[26,15,19,20,20],'表6-7':[18,12,13,14,14,15,14],'表6-8':[17,26,26,31],'表6-9':[24,36,40],'表A-1':[17,36,47],'表B-1':[13,25,14,16,16,16]}[key]
 assert len(widths)==count,(key,len(widths),rows)
 for col,w in zip(tbl.columns,widths):col.width=Cm(15.85*w/100)
 bd=node('tblBorders')
 for v in ['top','bottom','insideH','left','right','insideV']:
  bd.append(node(v,val='single' if v in ('top','bottom','insideH') else 'nil',sz=9 if v in ('top','bottom') else 4,color='364C58' if v!='insideH' else 'D3DADC'))
 tbl._tbl.tblPr.append(bd)
 for i,values in enumerate(rows):
  assert len(values)==count,(caption,values)
  row=tbl.add_row();trp=row._tr.get_or_add_trPr();trp.append(node('cantSplit'))
  if i==0:trp.append(node('tblHeader'))
  for j,(c,v,w) in enumerate(zip(row.cells,values,widths)):
   c.width=Cm(15.85*w/100);c.vertical_alignment=V.CENTER
   if i==0:c._tc.get_or_add_tcPr().append(node('shd',fill='E6EDF0'))
   aln=A.LEFT if count<=3 or j==0 else A.CENTER
   p=layout(c.paragraphs[0],15-small,2,2,aln,keep=i==0)
   n=10 if count<6 else 9.5
   if key in ('表3-2','表6-6','表6-8'):n=9.5
   run(p,v.replace("⁄","/"),n if not small else n-.25,i==0)
def figure(s,factor):
 name,cap,width=s[1:].split('|')
 if name=='double':
  p=para(ln=0,align=A.CENTER,up=5,down=2,keep=True)
  import io
  jpeg=next(E.glob('02-*/数据副本/定位/images/test/wm10283082.jpg')).read_bytes()
  jfif=bytes.fromhex('FFE000104A46494600010100000100010000')
  p.add_run().add_picture(io.BytesIO(jpeg[:2]+jfif+jpeg[2:]),width=Cm(6.45))
  run(p,'　',12)
  p.add_run().add_picture(str(W/'wmbox.png'),width=Cm(6.45))
  para(cap,10.5,False,'宋体','Caption',ln=17,align=A.CENTER,down=5)
  return
 f=W/(name+'.png')
 if not f.exists():f=S/(name+'.png')
 if not f.exists():f=next(E.glob('0*/图表/'+name+'.*'))
 p=para(ln=0,align=A.CENTER,up=4,down=1,keep=True)
 r=p.add_run().add_picture(str(f),width=Cm(float(width)*factor));r._inline.docPr.set('descr',cap)
 para(cap,10.5,False,'宋体','Caption',ln=17,align=A.CENTER,down=5)
def ref(li):
 a,b=map(int,li[1:].split('-'))
 for i in range(a,b+1):
  s,url=refs[i-1].split('|')
  p=para(ln=16,align=A.LEFT,ind=-23,down=6)
  p.paragraph_format.left_indent=Pt(23);run(p,'['+str(i)+']  ',10.5)
  tag=node('hyperlink');tag.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
  r=run(p,s,10.5);tag.append(r._r);p._p.append(tag)
  if i in (9,10,11,12,15,20):run(p,' '+url,9)
spec={0:(23,1,0),1:(22,1,0),2:(22,1,0),3:(22,1,0),5:(22,1,0),6:(22,1,0),8:(19.5,1,0),9:(22,1,0),10:(22,1,0),14:(23,1,0),15:(22,1,0),17:(22,1,0),19:(22,1,0),29:(20,1,0),30:(21,1,0),33:(22,1,0),34:(22,1,0),36:(22,1,0),37:(22,1,0)}
for i,ls in enumerate(pages):
 if i==2:toc()
 ln,factor,small=spec.get(i,(21,1,0));ab=i==1
 print(i,ls[0],sum(map(len,ls)))
 for j,s in enumerate(ls):
  if not s:continue
  if s.startswith('#') or j==0:
   depth=1 if not s.startswith('#') else (3 if s.startswith('##') else 2)
   p=para(s.lstrip('#'),[0,17,14,12][depth],True,'黑体','Heading '+str(depth),ln=[0,30,24,22][depth],up=0 if not j else 5,down=9 if depth==1 else 4,align=A.CENTER if depth==1 else A.LEFT,keep=True)
   if j==0 and i!=2:p.paragraph_format.page_break_before=True
   if s in titles:bookmark(p,s)
  elif s.startswith('|'):table(s,small)
  elif s.startswith('!'):figure(s,factor)
  elif s.startswith('&'):ref(s)
  elif s.startswith('$'):para(s[1:],14,True,ln=19,align=A.CENTER,down=12)
  elif s.startswith('%'):
   k,v=s[1:].split('　');p=para(ln=19,up=8,align=A.LEFT);run(p,k+'　',12,True,'黑体');run(p,v,11.5)
  elif s.startswith('='):
   p=para(ln=23,align=A.CENTER,down=5);run(p,s[1:],11.5,en='Cambria Math')
  elif s.startswith('~'):
   p=para(ln=16,align=A.LEFT,down=5)
   urls={'《3 Hennen und ein Hahn.JPG》':'https://commons.wikimedia.org/wiki/File:3_Hennen_und_ein_Hahn.JPG','CC BY-SA 3.0':'https://creativecommons.org/licenses/by-sa/3.0/','CC BY 4.0':'https://creativecommons.org/licenses/by/4.0/'}
   for z in re.split('('+'|'.join(map(re.escape,urls))+')','注　'+s[1:]):
    r=run(p,z,10)
    if z in urls:
     tag=node('hyperlink');tag.set(qn('r:id'),p.part.relate_to(urls[z],RT.HYPERLINK,is_external=True))
     tag.append(r._r);p._p.append(tag)
  else:
   p=para(ln=ln,ind=24 if not ab else 0,down=5 if ab else 4)
   for z in re.split(r'(\[\d+(?:-\d+)?\])',s):
    if z.startswith('['):run(p,z,10.5).font.superscript=True
    else:run(p,z.replace('⁄','/'),12)
D.save(W/'paper.docx')
print('pages',len(pages)+3,'fig',len(D.inline_shapes),'tab',len(D.tables))
