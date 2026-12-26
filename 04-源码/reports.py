from datetime import date,timedelta
from io import BytesIO
from flask import send_file
from models import KINDS, STATUS, Inspection
from sqlalchemy.orm import selectinload

def summary(records,days,end=None):
    today=end or date.today()
    dates=[today-timedelta(days=i) for i in reversed(range(days))]
    table={d:[0,0,0,0] for d in dates}
    for x in records:
        row=table.get(x.at.date())
        if row is not None:
            row[0]+=1
            row[1]+=x.healthy
            row[2]+=x.sick
            row[3]+=int(x.sick>0)
    counts,good,bad,alerts=map(list,zip(*table.values()))
    total=sum(good)+sum(bad)
    pct=lambda h,n:round(100*h/n,1) if n else None
    return dict(dates=[d.strftime('%m/%d') for d in dates],counts=counts,good=good,bad=bad,
        numbers=[a+b for a,b in zip(good,bad)],alerts=alerts,
        rates=[pct(a,a+b) for a,b in zip(good,bad)],total=total,healthy=sum(good),
        sick=sum(bad),tasks=sum(counts),rate=pct(sum(good),total))

def weights(b,minimum):
    labels,means,changes,refs,states=[],[],[],[],[]
    prev=None
    streak=0
    for w in b.readings:
        labels.append(b.days(w.day))
        means.append(w.avg)
        gain=ref=None
        state='首次抽样'
        if prev:
            span=(w.day-prev.day).days
            raw=(w.avg-prev.avg)/span
            gain=round(raw,2)
            if (gain==minimum and raw<minimum) or (gain==0 and raw<0):
                gain=round(raw,5)
            ref=round(prev.avg+minimum*span,1)
            streak=streak+1 if w.avg<ref else 0
            state='均重下降' if w.avg<prev.avg else '低于目标' if streak else '达标'
        changes.append(gain)
        refs.append(ref)
        states.append(state)
        prev=w
    alert=None
    if not b.ended and streak:
        if states[-1]=='均重下降': alert='均重下降，请复称'
        elif streak>=2: alert='增重偏慢'
    return dict(labels=labels,means=means,changes=changes,refs=refs,states=states,
            streak=streak,alert=alert,simulated=any(w.demo for w in b.readings[-max(2,streak+1):]))

def excel(name,headers,rows):
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill,Font
    from openpyxl.utils import get_column_letter
    book=Workbook()
    sheet=book.active
    sheet.title=name
    sheet.freeze_panes='A2'
    sheet.append(headers)
    for c in sheet[1]:
        c.fill=PatternFill('solid',fgColor='127960')
        c.font=Font(color='FFFFFF',bold=True)
        sheet.column_dimensions[get_column_letter(c.column)].width=26
    for r in rows:
        sheet.append(r)
        for cell in sheet[sheet.max_row]:
            if isinstance(cell.value,str): cell.data_type='s'
    sheet.auto_filter.ref=sheet.dimensions
    data=BytesIO()
    book.save(data)
    data.seek(0)
    return send_file(data,as_attachment=True,download_name=name+'_'+str(date.today())+'.xlsx',
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

def export_records(rows):
    rows=rows.options(selectinload(Inspection.objects),selectinload(Inspection.batch),selectinload(Inspection.alert))
    return excel('巡检报告',['编号','检测时间','批次','文件','来源','方案','检测阈值','病鸡阈值','目标数','健康','疑似异常',
        '健康率 (%)','处理时间 (ms)','处置状态','数据来源','视频峰值','视频帧数','平均目标置信度 (0–1)'],
        ([x.id,x.at,x.batch.name if x.batch else '',x.name,KINDS[x.kind],x.scheme,x.conf,x.threshold,
        x.total,x.healthy,x.sick,x.rate,x.ms,STATUS[x.alert.state] if x.alert else '',
        '演示' if x.demo else '自主检测',x.peak,x.frames,
        round(sum(o.confidence for o in x.objects)/len(x.objects),4) if x.objects else None] for x in rows))

def export_growth(b,minimum):
    series=weights(b,minimum)
    change=series['changes']
    return excel('生长档案',['批次','日期','日龄','抽样只数','均重 (g)','最轻 (g)','最重 (g)','区间变化 (g/天)','原始重量 (g)','备注','数据来源','本场最低日增重 (g/天)','区间参考 (g)','区间结论'],
        ([b.name,x.day,b.days(x.day),len(x.weights),x.avg,min(x.weights),max(x.weights),change[i],
        ', '.join(map(str,x.weights)),x.note,'模拟称重' if x.demo else '手工录入',
        minimum,series['refs'][i],series['states'][i]] for i,x in enumerate(b.readings)))


