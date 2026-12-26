"""HTML views and the upload/camera API. All private reads go through owned queries."""
from datetime import datetime,date,timedelta
from pathlib import Path
import json,re,uuid,tempfile,subprocess
from urllib.parse import urlencode
from flask import (g,Blueprint,request,redirect,render_template as view,abort,flash,send_file,current_app)
from flask_login import current_user,login_required
from config import ROOT,IMAGES,DATA,SICK
from models import db,Audit,Batch,Inspection,Alert,Event,Weighing,capture,ACTIONS,KINDS,STATUS,Review,Account,Notice,Acknowledgement
from reports import summary,excel,weights,export_records,export_growth
from sqlalchemy.orm import contains_eager
import vision

bp=Blueprint('farm',__name__)
MEDIA=DATA/'media'

@bp.before_request
@login_required
def guard(): pass

def owned(cls):
    return cls.query.filter_by(owner=g.owner)

def get(cls,key):
    return owned(cls).filter_by(id=key).first_or_404()

def batches():
    return owned(Batch).order_by(Batch.ended.is_not(None),Batch.id).all()

def alerts():
    return Alert.query.join(Inspection).options(contains_eager(Alert.record)).filter(Inspection.owner==g.owner)

def field(k,length=40,optional=False):
    v=request.form.get(k,'').strip()
    if len(v)>length or not (v or optional): raise ValueError('请填写完整并检查文本长度')
    return v

def day(v):
    try: return date.fromisoformat(v)
    except ValueError: raise ValueError('日期格式无效')

def number(key,low,high):
    v=int(field(key))
    if not low<=v<=high: raise ValueError('数字超出允许范围')
    return v

def filtered(q):
    p=request.args
    if p.get('batch'): q=q.filter(Inspection.batch_id==get(Batch,p['batch']).id)
    if p.get('q'): q=q.filter(Inspection.name.contains(p['q'].strip(),autoescape=True))
    if p.get('kind'): q=q.filter(Inspection.kind==p['kind'])
    if p.get('result')=='bad': q=q.filter(Inspection.sick>0)
    if p.get('result')=='ok': q=q.filter(Inspection.sick==0,Inspection.total>0)
    if p.get('result')=='empty': q=q.filter(Inspection.total==0)
    if p.get('start'): q=q.filter(Inspection.at>=day(p['start']))
    if p.get('end'): q=q.filter(Inspection.at<datetime.combine(day(p['end']),datetime.max.time()))
    if p.get('source') in ['real','demo']: q=q.filter(Inspection.demo==(p['source']=='demo'))
    return q.order_by(Inspection.at.desc(),Inspection.id.desc())

def pager(q,size=12):
    return q.paginate(page=max(1,request.args.get('page',1,type=int)),per_page=size,error_out=False)

@bp.get('/')
@bp.get('/dashboard')
def home():
    days=request.args.get('days',7,type=int)
    if days not in (7,14,30): days=7
    q=filtered(owned(Inspection))
    end=date.today()
    latest=q.first()
    if latest and latest.demo and latest.at.date()<end-timedelta(days=days-1):
        end=latest.at.date()
    recent=q.filter(Inspection.at>=end-timedelta(days=days-1)).all()
    active=filtered(alerts().filter(Alert.state.in_(['pending','watch'])))
    areas=batches()
    from models import Device
    stations=Device.query.join(Batch).filter(Batch.owner==g.owner,Device.active.is_(True),Batch.ended.is_(None)).count()
    previous=q.filter(Inspection.at>=end-timedelta(days=days*2-1),Inspection.at<end-timedelta(days=days-1)).count()
    from handbook import CATEGORIES,tip_of_day
    import activity
    from livestock import home_tasks
    account=db.session.get(Account,g.owner)
    notices=activity.notices_for(account,3)
    return view('home.html',title='数据总览',data=summary(recent,days,end),days=days,end=end,
        areas=areas,rows=recent[:5],issues=active.limit(4).all(),open_count=active.count(),
        watching=active.filter(Alert.state=='watch').count(),stations=stations,previous=previous,
        tip=tip_of_day(date.today()),guide_cats=CATEGORIES,notices=notices,home_tasks=home_tasks(3))

@bp.get('/batches')
def farms():
    from insights import current
    areas=batches()
    stats={b.id:current(b) for b in areas}
    recent=owned(Inspection).filter(Inspection.at>=date.today()-timedelta(days=29)).all()
    return view('batches.html',title='养殖批次',areas=areas,stats=stats,rate=summary(recent,30)['rate'])

@bp.post('/batches')
@bp.post('/batches/<int:key>')
def save_batch(key=None):
    b=get(Batch,key) if key else Batch(owner=g.owner)
    if request.form.get('toggle') and key:
        b.ended=None if b.ended else date.today()
    else:
        entered=day(field('entered'))
        size=number('size',1,1000000)
        first=owned(Inspection).filter_by(batch_id=key).order_by(Inspection.at).first() if key else None
        if entered>min(date.today(),b.ended or date.today(),first.at.date() if first else date.today()) or any(
            x.day<entered or len(x.weights)>size for x in b.readings):
            raise ValueError('入栏日期或数量与当前日期、已有巡检或称重记录冲突')
        b.entered,b.size,b.age=entered,size,number('age',0,3650)
        b.name,b.breed,b.zone=field('name'),field('breed'),field('zone')
        db.session.add(b)
    db.session.commit()
    flash('批次已更新')
    return redirect('/batches')

@bp.get('/growth')
def growth():
    areas=batches()
    b=get(Batch,request.args['batch']) if request.args.get('batch') else next(iter(areas),None)
    if b and 'export' in request.args: return export_growth(b,g.cfg['min_gain'])
    from insights import prediction
    result,chart=prediction(b) if b else (None,None)
    return view('growth.html',title='生长档案',areas=areas,b=b,result=result,chart=chart,
                series=weights(b,g.cfg['min_gain']) if b else None)

@bp.post('/growth/<int:key>')
def save_weight(key):
    b=get(Batch,key)
    w=Weighing.query.filter_by(batch_id=key,id=request.form['id']).first_or_404() if request.form.get('id') else Weighing(batch_id=key)
    if request.form.get('delete') and w.id:
        db.session.delete(w)
    else:
        d=day(field('day'))
        if not b.entered<=d<=(b.ended or date.today()): raise ValueError('称重日期必须在养殖期内')
        try: values=[float(x) for x in re.split(r'[,，;；\s]+',field('weights',12000))]
        except ValueError: raise ValueError('请输入用逗号或空格分开的克数')
        if len(values)>min(500,b.size) or not all(0<v<=20000 for v in values):
            raise ValueError('每只体重需在 0–20000 克之间，样本不能超过入栏量或 500 只')
        w.day,w.weights,w.note=d,values,field('note',400,True)
        db.session.add(w)
    db.session.commit()
    flash('生长档案已更新')
    return redirect(f'/growth?batch={key}')

@bp.get('/images')
@bp.get('/videos')
@bp.get('/detect')
@bp.get('/live')
def detect():
    live=request.path=='/live'
    return view('detect.html' if live else 'inspection.html',title={'/live':'实时监控','/images':'图片检测','/videos':'视频检测'}.get(request.path,'开始检测'),live=live,
                areas=[b for b in batches() if not b.ended])

@bp.get('/demo-clip')
def demo_clip():
    return send_file(ROOT/'demo/sample.mp4',conditional=True)

@bp.post('/analyze')
def analyze():
    form=request.form
    b=get(Batch,form['batch']) if form.get('batch') else None
    if b and b.ended: raise ValueError('此批次已结束')
    cfg=g.cfg
    mode,conf,limit=cfg['mode'],cfg['conf'],cfg['limit']
    if g.role=='admin':
        mode=form.get('mode',mode)
        conf=float(form.get('conf',conf))
        limit=int(form.get('limit',limit))
    if mode not in ('two','single') or not .05<=conf<=.9 or limit not in (150,300,600):
        raise ValueError('检测参数无效')
    files=request.files.getlist('file')
    sample=form.get('sample')
    if sample:
        if sample not in ('healthy_00402.jpg','sick_00770.jpg','sample.mp4'): abort(404)
        files=[None]
    live=form.get('live')
    if not 1<=len(files)<=40: raise ValueError('每次请选择 1–40 个文件')
    records,errors=[],[]
    for f in files:
        name=sample or Path(f.filename).name[:255]
        ext=Path(name).suffix.lower()
        if ext not in vision.EXT or (live and ext!='.jpg'):
            errors.append(name+' 格式不支持')
            continue
        with tempfile.TemporaryDirectory(dir=MEDIA) as tmp:
            uid=uuid.uuid4().hex
            src=Path(tmp)/(uid+ext)
            movie=ext in vision.VIDEOS
            dest=Path(tmp)/(uid+'-out'+('.mp4' if movie else '.jpg'))
            saved=[]
            try:
                if sample:
                    import shutil
                    shutil.copyfile((ROOT/'demo' if movie else IMAGES)/sample,src)
                else: f.save(src)
                result=vision.analyze(src,dest,mode,conf,limit,cfg['threshold'])
                if live=='preview':
                    from base64 import b64encode
                    return dict(image=b64encode(dest.read_bytes()).decode(),total=len(result['objects']),
                        sick=sum(o['label']=='sick_chicken' for o in result['objects']),ms=result['ms'])
                for p in Path(tmp).iterdir():
                    saved.append(p.replace(MEDIA/p.name))
                if live and form.get('replay'): name=name.replace('现场巡检','演示片段')
                rec=capture(g.owner,b,'平移测试片段.mp4' if sample and movie else name,
                    'video' if movie else (('replay' if form.get('replay') else 'camera') if live else 'image'),src.name,dest.name,result)
                db.session.commit()
                records.append(dict(id=rec.id,total=rec.total,sick=rec.sick,name=rec.name))
            except Exception:
                db.session.rollback()
                for p in saved: p.unlink(missing_ok=True)
                current_app.logger.exception('文件检测失败')
                errors.append(name+' 处理失败，请检查媒体编码或运行日志')
    return dict(records=records,errors=errors)

@bp.get('/records')
def records():
    q=filtered(owned(Inspection))
    if 'export' in request.args: return export_records(q)
    page=pager(q)
    return view('records.html',title='检测记录',areas=batches(),rows=page.items,page=page)

@bp.get('/record/<int:key>')
def detail(key):
    return view('detail.html',title='检测详情',r=get(Inspection,key),areas=batches())

@bp.post('/record/<int:key>')
def revise(key):
    r=get(Inspection,key)
    if Review.query.filter_by(record_id=key).first() or (r.alert and r.alert.events) or Event.query.filter_by(evidence_id=r.id).first():
        raise ValueError('此记录已用于复核或处置，不能删除或变更批次')
    if 'delete' in request.form:
        paths={media_path(r,t) for t in ['src','result','thumb']}
        if r.frames: paths.add(vision.preview_path(media_path(r,'src')))
        demo=r.demo
        db.session.delete(r)
        db.session.commit()
        if not demo:
            with vision.preview_lock:
                for p in paths: p.unlink(missing_ok=True)
        flash('已删除检测及关联的未复核告警')
        return redirect('/records')
    b=get(Batch,request.form['batch']) if request.form.get('batch') else None
    if b and not b.entered<=r.at.date()<=(b.ended or date.today()):
        raise ValueError('巡检日期必须位于养殖周期内')
    r.batch=b
    db.session.commit()
    return redirect(f'/record/{key}')

@bp.post('/notices/<int:key>/read')
def read_notice(key):
    import activity
    n=db.session.get(Notice,key)
    account=db.session.get(Account,g.owner)
    if not n or not n.active or not activity.notice_visible(n,account): abort(404)
    code=activity.notice_code(n)
    if not Acknowledgement.query.filter_by(account=current_user.id,code=code).first():
        db.session.add(Acknowledgement(account=current_user.id,code=code))
        db.session.commit()
    flash('已标记为已读')
    return redirect('/handbook#notices')

def media_path(r,which):
    if which not in ('thumb','src','result'): abort(404)
    path=ROOT/'demo' if r.demo else MEDIA
    if which=='src':
        return (IMAGES if r.demo and not r.frames else path)/r.src
    return (path/r.result).with_suffix('.jpg') if which=='thumb' else path/r.result

@bp.get('/media/<int:key>/<which>')
def media(key,which):
    r=get(Inspection,key)
    p=media_path(r,which)
    if not p.is_file(): abort(404)
    download='download' in request.args
    if which=='src' and r.frames and not r.demo and not download:
        try:
            p=vision.playback(p,r.frames)
        except (OSError,subprocess.SubprocessError):
            current_app.logger.warning('视频预览转码失败，回退到原件 #%s',key,exc_info=True)
    return send_file(p,conditional=True,as_attachment=download)

def alert_list():
    q=filtered(alerts())
    if request.args.get('state'): q=q.filter(Alert.state==request.args['state'])
    if request.args.get('level'): q=q.filter(Inspection.sick>=3 if request.args['level']=='high' else Inspection.sick<3)
    return q

@bp.get('/alerts')
def issues():
    q=alert_list()
    if 'export' in request.args:
        return excel('告警台账',['编号','时间','批次','文件','异常数','级别','状态','复查日','处置情况'],
            ([a.id,a.record.at,a.record.batch.name if a.record.batch else '',a.record.name,a.record.sick,
            a.level,STATUS[a.state],a.due,'；'.join(f'{e.at:%Y-%m-%d %H:%M} {e.actor} {e.action} {e.note}' for e in a.events)] for a in q))
    return view('alerts.html',title='告警处置',page=pager(q),areas=batches(),actions=BULK,filters=urlencode(request.args))

BULK={k:v for k,v in ACTIONS.items() if k in ('confirm','dismiss','close','reopen')}

def apply_action(a,act,note,due,ref=None):
    _,a.state,label=ACTIONS[act]
    a.due=due
    a.revision+=1
    a.events.append(Event(actor=current_user.name,note=note,action=label,
                          evidence_id=ref.id if ref else None,due=due))

@bp.post('/alerts/bulk')
def bulk_handle():
    items=request.form.getlist('items')
    act=field('action')
    note=field('note',800)
    if act not in BULK or not 1<=len(items)<=12 or request.form.get('evidence'):
        raise ValueError('请选择本页告警和有效的批量操作，关联依据请逐条处置')
    versions={}
    for item in items:
        if not re.fullmatch(r'[1-9][0-9]{0,17}:[1-9][0-9]{0,17}',item): abort(400)
        key,version=map(int,item.split(':'))
        if key in versions: raise ValueError('告警编号重复')
        versions[key]=version
    due=request.form.get('due')
    due=day(due) if due else None
    if due and (act!='confirm' or due<date.today()): raise ValueError('请检查计划复查日期')
    states,_,label=BULK[act]
    selected=[a for a in pager(alert_list()).items if a.id in versions]
    if len(selected)!=len(versions) or any(a.state not in states.split() or
                                         a.revision!=versions[a.id] for a in selected):
        raise ValueError('选中告警的范围或状态已变化，本次未处置，请刷新后重试')
    for a in selected:
        apply_action(a,act,note,due)
    detail=f'{label} · {len(selected)} 条 · '+', '.join('#'+str(a.id) for a in selected)
    db.session.add(Audit(owner=g.owner,actor=g.actor,action='批量告警处置',resource=detail[:160]))
    db.session.commit()
    flash(f'已完成 {len(selected)} 条告警的批量处置，处置记录已逐条保存')
    params=urlencode([(k,v) for k,v in request.args.items() if k!='export'])
    return redirect('/alerts'+('?' + params if params else ''))

@bp.route('/alert/<int:key>',methods=['GET','POST'])
def handle(key):
    a=alerts().filter(Alert.id==key).first_or_404()
    r=a.record
    options=owned(Inspection).filter(Inspection.at>r.at,Inspection.batch_id==r.batch_id)
    allowed={k:v[2] for k,v in ACTIONS.items() if a.state in v[0].split()}
    if request.method=='POST':
        act=field('action')
        if act not in allowed or int(field('revision'))!=a.revision: raise ValueError('处置状态已变化，请刷新页面')
        evidence=request.form.get('evidence')
        if evidence and act not in ['close','note']: raise ValueError('只能在跟进或结案时关联复查记录')
        ref=options.filter_by(id=evidence).first_or_404() if evidence else None
        due=request.form.get('due')
        due=day(due) if due and act in ['confirm','note'] else None
        if due and due<date.today(): raise ValueError('计划复查日期不能早于今天')
        apply_action(a,act,field('note',800),due,ref)
        db.session.commit()
        flash('已保存处置记录')
        return redirect(f'/alert/{key}')
    return view('case.html',title='告警详情',a=a,r=r,allowed=allowed,options=options.order_by(Inspection.at.desc()).all())

@bp.get('/evaluation')
def evaluation():
    section=request.args.get('section','history')
    if section not in ('history','models','baseline','replay'): abort(404)
    if section!='history':
        data=json.loads((ROOT/'static/eval/stage6.json').read_text(encoding='utf8'))
        if 'export' in request.args:
            if section=='models':
                return excel('第三阶段模型对比',['集合','图数','方案','说明','阈值方式','分类阈值','异常数','异常命中','健康数',
                    '健康误报','额外异常框','异常召回率','异常F1','常规定位AP50','常规CPU毫秒每图'],
                    ([r[k] for k in ('group','images','code','name','mode','threshold','sick','hit','healthy','fp','extra','recall','f1','ap','ms')]
                     for r in data['models']))
            return excel('第四与第五阶段视频对比',['片段','秒','解码帧','采样帧','原流程原帧每秒','原编号数','新编号数',
                '原间断','新间断','续跟点','原低位移','新低位移','疑似静物','系统复跑'],
                ([r[k] for k in ('code','seconds','frames','samples','fps','ids','ids2','old','new','weak','low','low2','static')]
                 +['是' if r['code'] in data['retested'] else '否'] for r in data['clips']))
        return view('evaluation.html',title='模型评估',section=section,data=data)
    data=json.loads((ROOT/'static/eval/eval_data.json').read_text(encoding='utf8'))
    sweep=data['e2e']['thr_sweep']
    base=next(x for x in sweep if x['thr']==SICK)
    return view('evaluation.html',title='模型评估',section=section,data=data,base=base,sweep=sweep)

@bp.get('/dataset')
def dataset():
    kind=request.args.get('label','')
    if kind not in ('healthy','sick'): kind=''
    names=sorted(x.name for x in IMAGES.glob(kind+'*.jpg'))
    page=max(1,request.args.get('page',1,type=int))
    return view('dataset.html',title='数据集',names=names[12*(page-1):12*page],
                n=page,count=len(names),label=kind)

@bp.get('/sample/<name>')
def sample_image(name):
    if not re.fullmatch(r'(sick|healthy)_\d+\.jpg',name) or not (IMAGES/name).exists(): abort(404)
    if 'labels' in request.args:
        data=json.loads((IMAGES/name).with_suffix('.json').read_text(encoding='utf-8-sig'))
        return dict(shapes=data['shapes'])
    return send_file(IMAGES/name)



