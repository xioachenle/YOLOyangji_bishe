"""Device telemetry, actionable warnings, personal inbox and human review."""
from datetime import datetime,date,timedelta
import hashlib, secrets, math, json, random
from flask import Blueprint,g,request,abort,flash,redirect,render_template as view
from flask_login import login_required,current_user
from models import (db,Account,Batch,Device,Reading,Inspection,Motion,Review,Alert,
                    Acknowledgement,FollowUp)
from config import ROOT,DATA
from routes import owned,get,batches,field,day,pager,alerts
from reports import excel,weights
from control import policy

ops=Blueprint('ops',__name__)
SOURCES={'manual':'人工录入','demo':'模拟采集','sensor':'传感器'}
FIELDS={'temp':('温度','℃',-50,80),'humid':('湿度','%',0,100),'lux':('光照','lx',0,250000),
        'nh3':('氨气','ppm',0,10000),'co2':('二氧化碳','ppm',0,100000)}
VERDICTS={'fp':'误报','fn':'漏检','ok':'判断一致','unsure':'待补拍'}
LEVELS={3:'红色',2:'橙色',1:'黄色'}

def simulated(at,rng=random):
    noon=math.cos((at.hour-14)*math.pi/12)
    return dict(temp=round(23+noon*5+rng.random(),1),humid=round(62-9*noon+rng.random()*5,1),
        lux=round(12000*max(0,noon)),nh3=round(3+rng.random()*5,1),co2=rng.randint(420,890))

def extend_demo():
    account=Account.query.filter_by(login='demo').first()
    if not account: return
    bs=Batch.query.filter_by(owner=account.id,demo=True).order_by(Batch.id).all()
    if not bs: return
    now=datetime.now()
    rng=random.Random(27)
    if not Device.query.filter_by(owner=account.id,source='demo').first():
        for j,b in enumerate(bs):
            if b.ended: continue
            d=Device(owner=account.id,batch=b,name=b.zone+' · '+str(b.id)+' 号站',source='demo')
            db.session.add(d)
            for i in range(55,-1,-1):
                at=now-timedelta(hours=3*i)
                if at.date()<b.entered: continue
                values=simulated(at,rng)
                if j==1 and i in (0,1,15): values['temp']=33.8
                db.session.add(Reading(device=d,at=at,values=values,actor='模拟器'))
    # Users of earlier releases could also run the bundled clip themselves.
    # Reuse sampled coordinates only when input bytes and parameters match.
    sample=ROOT/'demo/sample.mp4'
    clip=sample.read_bytes()
    q=Inspection.query.filter_by(owner=account.id,kind='video',mode='two',conf=.25,threshold=.15,frames=60)
    for r in q.filter_by(name='平移测试片段.mp4'):
        if db.session.get(Motion,r.id): continue
        source=sample if r.demo and r.src=='sample.mp4' else DATA/'media'/r.src
        try:
            if source.stat().st_size!=len(clip) or source.read_bytes()!=clip: continue
        except OSError:
            continue
        db.session.add(Motion(id=r.id,data=json.loads((ROOT/'demo/paths.json').read_text())))
    db.session.commit()

@ops.before_request
def protect():
    if request.endpoint!='ops.ingest':
        return login_required(lambda:None)()

def devices_for_owner():
    return owned(Device).order_by(Device.active.desc(),Device.id).all()

def readings():
    return Reading.query.join(Device).filter(Device.owner==g.owner).order_by(Reading.at.desc(),Reading.id.desc())

def issues(v,c):
    problems=[]
    if not c['low']<=v['temp']<=c['high']: problems.append('温度')
    for k,p in [('humid','wet'),('nh3','gas'),('co2','carbon')]:
        if v[k]>c[p]: problems.append(FIELDS[k][0])
    return problems

@ops.app_context_processor
def env_names():
    return dict(sources=SOURCES,sensors=FIELDS,issues=issues,verdicts=VERDICTS,levels=LEVELS)

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

@ops.route('/devices',methods=['GET','POST'])
def devices():
    token=None
    if request.method=='POST':
        if request.form.get('id'):
            d=get(Device,field('id'))
            if request.form.get('renew') and d.source=='sensor':
                token=secrets.token_urlsafe(32)
                d.digest=digest(token)
            else: d.active=not d.active
        else:
            b=get(Batch,field('batch'))
            source=field('source')
            if source not in SOURCES or b.ended: abort(400)
            d=Device(owner=g.owner,name=field('name'),batch=b,source=source)
            if source=='sensor':
                token=secrets.token_urlsafe(32)
                d.digest=digest(token)
            db.session.add(d)
        g.detail=d.name
        db.session.commit()
        if not token: return redirect('/devices')
    devices=devices_for_owner()
    return view('environment.html',title='监测设备管理',devices=devices,token=token,
        serial=d.id if token else None,areas=[b for b in batches() if not b.ended],
        latest={x.id:readings().filter(Reading.device_id==x.id).first() for x in devices})

def store(d,raw,actor):
    if not d.active or d.batch.ended: raise ValueError('设备已停用或批次已结束')
    data={}
    for key,(name,unit,low,high) in FIELDS.items():
        try: n=float(raw.get(key))
        except (TypeError,ValueError,OverflowError): raise ValueError('请填写有效的'+name)
        if not low<=n<=high: raise ValueError(name+'超出允许范围')
        data[key]=round(n,2)
    db.session.add(Reading(device=d,values=data,actor=actor))
    g.detail=d.name+' · '+SOURCES[d.source]
    db.session.commit()

@ops.post('/api/devices/<int:key>/readings')
def ingest(key):
    d=db.session.get(Device,key)
    token=request.headers.get('X-Device-Key','')
    if not d or d.source!='sensor' or not token or not secrets.compare_digest(d.digest,digest(token)):
        return dict(error='设备凭据无效'),403
    data=request.get_json(silent=True)
    if not isinstance(data,dict): return dict(error='需要 JSON 对象'),400
    g.owner,g.actor=d.owner,'设备 #'+str(key)
    try: store(d,data,g.actor)
    except ValueError as e: return dict(error=str(e)),400
    return dict(ok=True)

@ops.route('/environment',methods=['GET','POST'])
@ops.get('/history')
def environment():
    history=request.path=='/history'
    if request.method=='POST':
        d=get(Device,field('device'))
        if d.source=='sensor': abort(403)
        store(d,simulated(datetime.now()) if d.source=='demo' else request.form,current_user.login)
        return redirect('/environment?device='+str(d.id))
    devices=devices_for_owner()
    d=get(Device,request.args['device']) if request.args.get('device') else (devices[0] if devices and not history else None)
    q=readings()
    if d: q=q.filter(Reading.device_id==d.id)
    if request.args.get('start'): q=q.filter(Reading.at>=day(request.args['start']))
    if request.args.get('end'): q=q.filter(Reading.at<=datetime.combine(day(request.args['end']),datetime.max.time()))
    if 'export' in request.args:
        return excel('环境记录',['时间','设备','批次','来源']+[f'{n} ({u})' for n,u,*_ in FIELDS.values()]+['记录人'],
            ([x.at,x.device.name,x.device.batch.name,SOURCES[x.device.source],*x.values.values(),x.actor] for x in q))
    rows=q.limit(48).all()[::-1]
    charts={k:dict(labels=[x.at.strftime('%m/%d %H:%M') for x in rows],
        series={v[0]+' ('+v[1]+')':[x.values[k] for x in rows]}) for k,v in FIELDS.items()}
    return view('environment.html',title='环境历史记录' if history else '环境监测',history=history,
        devices=devices,d=d,last=rows[-1] if rows else None,page=pager(q) if history else None,charts=charts)


def iter_signals():
    """Stop at the first unread item for the header. Only inbox views need the full list."""
    c=g.cfg
    def signal(key,level,title,text,url):
        return dict(code=key,level=level,title=title,text=text,url=url)
    today=date.today()
    for a in alerts().filter(Alert.state.in_(['pending','watch'])).order_by(Inspection.at.desc()):
        r=a.record
        late=a.due and a.due<today
        yield signal(f'a{a.id}-{a.revision}-{bool(late)}',3 if late or r.sick>=3 else 2,
            '复查超期' if late else '外观异常',f'{r.batch.name if r.batch else "未关联"} · #{r.id} · {r.sick} 只次疑似异常',f'/alert/{a.id}')
    for b in batches():
        if b.ended: continue
        q=owned(Inspection).filter_by(batch_id=b.id).order_by(Inspection.at.desc())
        last=q.first()
        gap=(today-(last.at.date() if last else b.entered)).days
        if gap>=c['gap']:
            yield signal(f'p{b.id}-{last.id if last else 0}',1,'巡检提醒',f'{b.name} · {gap} 天未巡检',f'/detect?batch={b.id}')
        rows=q.filter(Inspection.at>=today-timedelta(days=6)).all()
        n=sum(x.total for x in rows)
        ratio=100*sum(x.sick for x in rows)/n if n else 0
        if ratio>=c['risk']:
            yield signal(f'r{b.id}-{last.id}',2,'群体异常占比偏高',f'{b.name} · 近 7 天 {ratio:.1f}%（共 {n} 只次）',f'/health?batch={b.id}')
        review=weights(b,c['min_gain'])
        if review['alert']:
            w=b.readings[-1]
            gain=review['changes'][-1]
            demo='含模拟称重 · ' if review['simulated'] else ''
            key=f'g{b.id}-{w.id}-{w.day}-{w.avg}-{gain}-{review["streak"]}-{c["min_gain"]}'
            yield signal(key,2,review['alert'],f'{b.name} · {demo}{w.day} · {gain} g/天 · 连续 {review["streak"]} 个区间低于 {c["min_gain"]} g/天',f'/growth?batch={b.id}')
    for d in devices_for_owner():
        if d.active and not d.batch.ended:
            x=readings().filter(Reading.device_id==d.id).first()
            if not x or datetime.now()-x.at>timedelta(hours=24):
                yield signal(f'd{d.id}-{x.id if x else 0}',1,'设备数据待更新',d.name+' · 24 小时内无数据',f'/environment?device={d.id}')
            elif (bad:=issues(x.values,c)):
                yield signal(f'e{x.id}',2,'环境越界',d.name+' · '+SOURCES[d.source]+' · '+'、'.join(bad),f'/environment?device={d.id}')
    from livestock import ledger_signals
    for key,level,title,text,url in ledger_signals():
        yield signal(key,level,title,text,url)

def read_codes():
    return {code for code, in db.session.query(Acknowledgement.code).filter_by(account=current_user.id)}

def inbox_items():
    if not hasattr(g,'inbox'):
        g.inbox=sorted(iter_signals(),key=lambda x:-x['level']),read_codes()
    return g.inbox

@ops.app_template_global()
def has_unread():
    rows,read=g.inbox if hasattr(g,'inbox') else (iter_signals(),read_codes())
    return any(x['code'] not in read for x in rows)

@ops.route('/warnings',methods=['GET','POST'])
@ops.route('/messages',methods=['GET','POST'])
def warnings():
    inbox=request.path=='/messages'
    rows,read=inbox_items()
    if request.method=='POST':
        code=field('code',128)
        keys={x['code'] for x in rows}
        if inbox and code=='all': keys-=read
        elif code not in keys: raise ValueError('预警状态已更新，请刷新')
        else: keys={code}
        if inbox:
            for k in keys-read: db.session.add(Acknowledgement(account=current_user.id,code=k))
        else:
            db.session.add(FollowUp(owner=g.owner,actor=current_user.login,code=code,note=next(x['title']+' · '+x['text'] for x in rows if x['code']==code)+' ｜ '+field('note',350)))
        g.detail=('已读 ' if inbox else '跟进 ')+code
        db.session.commit()
        return redirect(request.path)
    notes=FollowUp.query.filter_by(owner=g.owner).order_by(FollowUp.id.desc()).limit(100).all()
    return view('warnings.html',title='消息通知中心' if inbox else '智能异常预警',rows=rows,read=read,
        unread=sum(x['code'] not in read for x in rows),inbox=inbox,notes=notes)

@ops.route('/reviews',methods=['GET','POST'])
def review():
    if request.method=='POST':
        r=get(Inspection,field('record'))
        verdict=field('verdict')
        if verdict not in VERDICTS or (verdict=='fp' and not r.sick): raise ValueError('复核类型与原始记录不符')
        db.session.add(Review(record=r,actor=current_user.login,verdict=verdict,note=field('note',500)))
        g.detail=f'#{r.id} · {VERDICTS[verdict]}'
        db.session.commit()
        return redirect('/reviews?record='+str(r.id))
    r=get(Inspection,request.args['record']) if request.args.get('record') else None
    q=Review.query.join(Inspection).filter(Inspection.owner==g.owner).order_by(Review.id.desc())
    if r: q=q.filter(Review.record_id==r.id)
    if request.args.get('type'): q=q.filter(Review.verdict==request.args['type'])
    if 'export' in request.args:
        return excel('人工复核',['巡检编号','文件','原疑似数','复核结果','说明','操作人','时间'],
            ([x.record_id,x.record.name,x.record.sick,VERDICTS[x.verdict],x.note,x.actor,x.at] for x in q))
    return view('review.html',title='误判样本复核',r=r,page=pager(q),recent=owned(Inspection).order_by(Inspection.at.desc()).limit(20).all())

