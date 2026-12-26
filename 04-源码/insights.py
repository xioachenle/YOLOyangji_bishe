"""Batch summaries use observations only. Forecast values never enter the score."""
from datetime import date,datetime,timedelta
from statistics import mean
from sqlalchemy.orm import joinedload, contains_eager
from math import hypot
from flask import Blueprint,g,request,render_template as view,abort
from flask_login import login_required,current_user
from models import db,Inspection,Batch,Device,Reading,Motion
from routes import get,owned,batches,day
from reports import excel,weights,summary
from operations import readings,issues,SOURCES

insights=Blueprint('insights',__name__)

@insights.before_request
@login_required
def auth(): pass

def selection():
    areas=batches()
    b=get(Batch,request.args['batch']) if request.args.get('batch') else next(iter(areas),None)
    return areas,b

def regression(samples):
    part=samples[-6:]
    if len(part)<3: return None
    xs=[(s.day-part[-1].day).days for s in part]
    ys=[s.avg for s in part]
    xm,ym=mean(xs),mean(ys)
    slope=sum((x-xm)*(y-ym) for x,y in zip(xs,ys))/sum((x-xm)**2 for x in xs)
    return slope,ym-slope*xm

def backtest(rows,horizon=None):
    """Use only observations through the origin. Never interpolate a test target."""
    by_day={r.day:r for r in rows} if horizon else {}
    details=[]
    errors=[]
    for i in range(3,len(rows)):
        history=rows[max(0,i-6):i]
        target=by_day.get(history[-1].day+timedelta(days=horizon)) if horizon else rows[i]
        if target is None: continue
        slope,origin=regression(history)
        span=(target.day-history[-1].day).days
        estimate=origin+slope*span
        error=estimate-target.avg
        errors.append(error)
        details.append(dict(start=history[-1].day,end=target.day,count=len(history),
            span=span,estimate=round(estimate,1),actual=target.avg,error=round(error,1),
            absolute=round(abs(error),1),demo=target.demo or any(w.demo for w in history)))
    return dict(details=details,mae=round(mean(map(abs,errors)),1) if errors else None,
                rmse=round(mean(e*e for e in errors)**0.5,1) if errors else None,
                bias=round(mean(errors),1) if errors else None)

def prediction(b):
    rows=b.readings
    fit=regression(rows)
    out=dict(count=min(6,len(rows)),gain=None,week=None,fortnight=None,eta=None,**backtest(rows))
    out['fixed']={days:backtest(rows,days) for days in (7,14)}
    labels=[b.days(x.day) for x in rows]
    actual=[x.avg for x in rows]
    series={'抽样均重 (g)':actual.copy()}
    if fit and not b.ended:
        slope,origin=fit
        future=[round(origin+slope*d,1) for d in (7,14)]
        out['gain']=round(slope,2)
        if min(future)>0:
            out.update(week=future[0],fortnight=future[1],
                       dates=[rows[-1].day+timedelta(days=d) for d in (7,14)])
            if actual[-1]>=g.cfg['goal']: out['eta']='已达目标'
            elif slope>0:
                from math import ceil
                wait=max(1,ceil((g.cfg['goal']-origin)/slope))
                if wait<=14: out['eta']=str(rows[-1].day+timedelta(days=wait))
            labels.extend([labels[-1]+7,labels[-1]+14])
            series['抽样均重 (g)'].extend([None,None])
            series['短期预测 (g)']=[None]*(len(rows)-1)+[actual[-1],*future]
    series['目标均重 (g)']=[g.cfg['goal']]*len(labels)
    return out,dict(labels=labels,series=series,numeric=True)

def snapshot(b,start,end,source=None):
    last=datetime.combine(end,datetime.max.time())
    if source:
        rs=[x for x in source['records'] if start<=x.at.date()<=end]
        env=[x for x in source['readings'] if start<=x.at.date()<=end]
    else:
        rs=owned(Inspection).options(joinedload(Inspection.alert)).filter_by(batch_id=b.id).filter(Inspection.at.between(start,last)).order_by(Inspection.at.desc()).all()
        env=readings().options(contains_eager(Reading.device)).filter(Device.batch_id==b.id,Reading.at.between(start,last)).all()
    ws=[x for x in b.readings if x.day<=end]
    review=weights(b,g.cfg['min_gain'])
    intervals=[(gain,state) for w,gain,state in zip(ws,review['changes'],review['states'])
               if gain is not None and start<=w.day<=end]
    gains=[gain for gain,_ in intervals]
    total=sum(x.total for x in rs)
    sick=sum(x.sick for x in rs)
    alerts=[x.alert for x in rs if x.alert]
    pending=sum(a.state in ('watch','pending') for a in alerts)
    bad=sum(bool(issues(x.values,g.cfg)) for x in env)
    def percent(a,n): return round(100*a/n,1) if n else None
    dims=[('外观健康率',percent(total-sick,total),'appearance'),('增重达标率',percent(sum(state=='达标' for _,state in intervals),len(gains)),'growth'),
          ('环境合格率',percent(len(env)-bad,len(env)),'environment'),('告警办结率',percent(len(alerts)-pending,len(alerts)),'follow')]
    valid=[(p,g.cfg[k]) for _,p,k in dims if p is not None]
    score=round(sum(p*w for p,w in valid)/sum(w for _,w in valid),1) if total and len(valid)>=2 else None
    tips=[]
    if not total: tips.append('缺少有效检测，请补充该批次的巡检图像。')
    if pending: tips.append(f'还需跟进 {pending} 条告警，请查看原图并记录复查情况。')
    if not gains: tips.append('区间内缺少可比较的抽样，请补充称重记录。')
    elif intervals[-1][1]=='均重下降': tips.append('最近抽样均重下降，请核对称重条件、样本组成并复称。')
    elif intervals[-1][1]=='低于目标': tips.append('最近区间增重偏慢，请核对抽样数量与称重条件。')
    if bad: tips.append(f'有 {bad} 条环境记录超出设置范围，请核对设备读数。')
    if not env: tips.append('当前区间没有环境读数，可在环境监测中补充。')
    if not tips: tips.append('按既定计划继续巡检、称重并记录观察结果。')
    return dict(b=b,total=total,sick=sick,rate=dims[0][1],score=score,dims=dims,pending=pending,
        samples=ws,readings=env,bad=bad,gain=gains[-1] if gains else None,alerts=alerts,
        records=rs,tips=tips,simulated=any(x.demo for x in ws+rs) or any(x.device.source=='demo' for x in env),
        avg=ws[-1].avg if ws else None,start=start,end=end)

def current(b):
    end=b.ended or date.today()
    return snapshot(b,end-timedelta(days=29),end)

@insights.get('/compare')
def overview():
    areas,_=selection()
    breed=request.args.get('breed','')
    rows=[current(a) for a in areas if not breed or breed==a.breed]
    rows.sort(key=lambda r:r['score'] if r['score'] is not None else -1,reverse=True)
    ages=sorted({x.days(w.day) for x in areas for w in x.readings})
    series={}
    for r in rows:
        x=r['b']
        points={x.days(w.day):w.avg for w in x.readings}
        if points: series[x.name]=[points.get(a) for a in ages]
    return view('compare.html',title='批次对比分析',rows=rows,breeds=sorted({a.breed for a in areas}),
                chart=dict(labels=ages,series=series,numeric=True))

@insights.get('/health')
@insights.get('/forecast')
@insights.get('/report')
def dashboard():
    areas,b=selection()
    path=request.path
    title={'/health':'综合健康评估','/forecast':'生长趋势预测','/report':'健康分析报告'}[path]
    ctx=dict(areas=areas,b=b,title=title)
    if not b: return view('analysis.html',**ctx)
    if path=='/forecast':
        result,chart=prediction(b)
        if 'export' in request.args:
            groups=[('下一次称重',result)]+[(f'固定 {days} 天',r) for days,r in result['fixed'].items()]
            return excel('生长预测回测',['批次','预测起点','称重日','拟合次数','间隔 (天)','预测 (g)','抽样 (g)',
                    '偏差 (g)','绝对误差 (g)','含模拟称重','组内 MAE (g)','组内 RMSE (g)','组内平均偏差 (g)','回测口径'],
                ([b.name,d['start'],d['end'],d['count'],d['span'],d['estimate'],d['actual'],d['error'],
                  d['absolute'],'是' if d['demo'] else '否',r['mae'],r['rmse'],r['bias'],label]
                 for label,r in groups for d in r['details']))
        return view('analysis.html',**ctx,result=result,chart=chart)
    end=day(request.args['end']) if request.args.get('end') else b.ended or date.today()
    if end>date.today() or end<b.entered or (b.ended and end>b.ended): raise ValueError('报告截止日期须在养殖周期内')
    days=request.args.get('days',30,type=int)
    if days not in (1,7,30): abort(400)
    start=end-timedelta(days=days-1)
    s=snapshot(b,start,end)
    data=summary(s['records'],days,end)
    chart=dict(labels=data['dates'],series={'健康只次':data['good'],'疑似异常只次':data['bad']})
    if 'export' in request.args:
        rows=[('批次',b.name),('区域',b.zone),('品种',b.breed),('入栏量',b.size),('起始日期',start),
              ('截至',end),('包含演示或模拟数据','是' if s['simulated'] else '否'),('管理评分',s['score']),
              ('检出只次',s['total']),('疑似异常只次',s['sick']),('未结告警',s['pending']),
              ('本场最低日增重 (g/天)',g.cfg['min_gain']),('最近区间日增重 (g/天)',s['gain']),
              ('最近均重 (g)',s['avg']),('环境记录',len(s['readings'])),('越界记录',s['bad'])]
        rows.extend((name+' (%)',val) for name,val,_ in s['dims'])
        rows.extend(('巡检建议',v) for v in s['tips'])
        rows.extend((str(x.day)+' 均重 (g)',x.avg) for x in s['samples'] if x.day>=start)
        rows.extend((x.at.strftime('%Y-%m-%d %H:%M')+' · '+x.name,f'{x.sick}/{x.total} 疑似异常') for x in s['records'])
        return excel('健康分析报告',['项目','结果'],rows)
    if path=='/health':
        source=snapshot(b,start-timedelta(days=29),end)
        dates=[start+timedelta(days=i) for i in range(days) if start+timedelta(days=i)>=b.entered]
        scores=[snapshot(b,d-timedelta(days=29),d,source)['score'] for d in dates]
        ctx['rolling']=dict(labels=[d.strftime('%m/%d') for d in dates],series={'管理评分':scores},gaps=True)
    return view('analysis.html',**ctx,s=s,days=days,chart=chart)


@insights.get('/handbook')
def handbook():
    from handbook import CATEGORIES,ARTICLES,category,tip_of_day,DISCLAIMER
    from models import Account,Article,NOTICE_KINDS,Acknowledgement
    import activity
    cat=request.args.get('cat','')
    if not category(cat): cat=''
    rows=Article.query.filter_by(active=True).order_by(Article.sort,Article.id).all()
    def as_dict(a):
        return dict(id=a.slug,cat=a.category,title=a.title,summary=a.summary,updated=a.updated or '',minutes=a.minutes or 4,
                    tags=a.tags or [],sections=a.sections or [],tip=a.tip,warn=a.warn,refs=a.refs or [])
    arts=[as_dict(a) for a in rows] if rows else [dict(a) for a in ARTICLES]
    current=next((a for a in arts if a['id']==request.args.get('a','')),None)
    if cat and (current is None or current['cat']!=cat): current=None
    articles=[a for a in arts if not cat or a['cat']==cat] or arts
    if current is None: current=articles[0]
    model=next((a for a in rows if a.slug==current['id']),None)
    if model:
        model.views=(model.views or 0)+1
        db.session.commit()
    account=db.session.get(Account,g.owner)
    notices=activity.notices_for(account,3)
    read={code for code, in db.session.query(Acknowledgement.code).filter(Acknowledgement.account==current_user.id,Acknowledgement.code.like('notice-%')).all()}
    return view('handbook.html',title='养殖手册',categories=CATEGORIES,articles=articles,current=current,cat=cat,
                current_cat=category(current['cat']),notices=notices,notice_kinds=NOTICE_KINDS,
                notice_code=activity.notice_code,read_codes=read,
                tip=tip_of_day(date.today()),disclaimer=DISCLAIMER)


@insights.get('/tracks')
def tracks():
    videos=(owned(Inspection).filter_by(kind='video',mode='two')
            .outerjoin(Motion,Motion.id==Inspection.id)
            .order_by(Motion.id.is_(None),Inspection.at.desc()).all())
    r=get(Inspection,request.args['record']) if request.args.get('record') else next(iter(videos),None)
    if r and r not in videos: abort(404)
    data=db.session.get(Motion,r.id) if r else None
    rows=[]
    if data:
        m=data.data
        for id,points in m['paths'].items():
            step=m.get('step',2)
            weak=set(m.get('secondary',{}).get(id,[]))
            distance=seconds=still=0
            gaps=0
            anchor=points[0]
            for (f,x,y),(end,u,v) in zip(points,points[1:]):
                if end-f>step:
                    gaps+=1
                    anchor=[end,u,v]
                    continue
                seconds+=(end-f)/m['fps']
                distance+=hypot(u-x,v-y)
                if f in weak or end in weak:
                    anchor=[end,u,v]
                    continue
                if hypot(u-anchor[1],v-anchor[2])>.015*m['width']: anchor=[end,u,v]
                still=max(still,(end-anchor[0])/m['fps'])
            event=m.get('review',{}).get(id)
            rows.append(dict(id=id,count=len(points),gaps=gaps,weak=len(weak),event=event,
                             distance=round(distance,1),seconds=round(seconds,2),
                             speed=round(distance/seconds,1) if seconds else None,still=round(still,2)))
        rows.sort(key=lambda x:(0 if x['event'] and not x['event']['static'] else
                                1 if x['event'] else 2, -x['still']))
    return view('tracks.html',title='行为轨迹分析',videos=videos,r=r,m=data.data if data else None,rows=rows)

