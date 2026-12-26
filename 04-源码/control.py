"""Farm membership, role checks and operation history."""
import re
from flask import Blueprint, g, request, abort, flash, redirect, render_template as view
from flask_login import current_user, login_required
from models import db, Account, Member, Audit, Policy
from routes import field, pager
from config import SICK

control=Blueprint('control',__name__)
ROLES={'admin':'场主','manager':'养殖管理员','keeper':'饲养员','platform':'平台管理员'}
DEFAULTS=dict(mode='two',conf=.25,threshold=SICK,limit=300,
    min_gain=10,goal=2000,gap=3,risk=10,low=10,high=32,wet=85,gas=20,carbon=2000,
    appearance=40,growth=30,environment=20,follow=10)
# Server-side enforcement covers direct requests and form submissions.
ADMIN={'control.parameters'}
MANAGE={'farm.save_batch','farm.handle','farm.bulk_handle','farm.revise','ops.devices','ops.review'}
ACTIONS={'login':'登录','logout':'退出登录','profile':'修改资料','farm.save_batch':'更新批次',
 'farm.save_weight':'更新称重','farm.analyze':'提交检测','farm.revise':'修改巡检',
 'farm.handle':'告警处置','control.parameters':'更新参数',
 'ops.devices':'设备管理','ops.ingest':'设备上报','ops.environment':'环境采集','ops.review':'样本复核',
 'ops.warnings':'预警跟进'}

def policy(owner):
    p=db.session.get(Policy,owner)
    return {**DEFAULTS,**(p.values if p else {})}

def install(app):
    app.register_blueprint(control)

    @app.before_request
    def access():
        if request.endpoint=='static' or not current_user.is_authenticated: return
        if current_user.platform:
            g.portal='admin'
            g.role='platform'
            g.owner=current_user.id
            g.actor=current_user.login
            g.cfg=policy(g.owner)
            ep=request.endpoint or ''
            if ep.startswith('console.') or ep in ('logout','profile','static'): return
            if request.method in ('GET','HEAD'): return redirect('/admin')
            abort(403)
        g.portal='user'
        member=db.session.get(Member,current_user.id)
        g.role=member.role if member else 'admin'
        g.owner=member.owner if member else current_user.id
        g.actor=current_user.login
        g.cfg=policy(g.owner)
        if request.endpoint in ADMIN and g.role!='admin': abort(403)
        if g.role=='keeper':
            if request.endpoint=='control.logs' or (request.method=='POST' and
                (request.endpoint in MANAGE or (request.endpoint=='farm.save_weight' and
                (request.form.get('delete') or request.form.get('id'))))): abort(403)

    @app.after_request
    def record(response):
        if request.method=='GET' and g.get('portal')=='user':
            from activity import log_page_view
            log_page_view(request,response,g.owner,g.actor)
            return response
        ep=request.endpoint
        if request.method!='POST' or ep not in ACTIONS or response.status_code not in (200,302):
            return response
        if ep=='login':
            if not g.get('signed_in') or not current_user.is_authenticated: return response
            member=db.session.get(Member,current_user.id)
            g.owner=member.owner if member else current_user.id
            g.actor=current_user.login
        if not hasattr(g,'owner'): return response
        detail=request.path
        if ep=='farm.analyze':
            if request.form.get('live')=='preview': return response
            ids=[str(x['id']) for x in response.get_json().get('records',[])]
            if not ids: return response
            detail='巡检 #'+', '.join(ids)
        db.session.add(Audit(owner=g.owner,actor=g.actor,action='消息已读' if request.path=='/messages' else ACTIONS[ep],
            resource=getattr(g,'detail',detail)[:160]))
        db.session.commit()
        return response

    @app.context_processor
    def role_context():
        if not hasattr(g,'role'): return {}
        return dict(admin=g.role=='admin',manage=g.role not in ('keeper','platform'),role=ROLES[g.role],
            platform_admin=g.role=='platform',
            farm_name=db.session.get(Account,g.owner).farm,cfg=g.cfg)

@control.before_request
@login_required
def auth(): pass

# 用户端不再提供成员管理与角色分配页面：账号管理统一由管理端 /admin/users 完成。
# 旧版本已创建的养殖管理员 / 饲养员（member）账号仍按原有权限规则运行。
@control.get('/logs')
def logs():
    q=Audit.query.filter_by(owner=g.owner)
    if request.args.get('type')!='all': q=q.filter(Audit.action!='浏览页面')
    if request.args.get('q'): q=q.filter(Audit.actor.contains(request.args['q'],autoescape=True))
    return view('team.html',title='操作日志',page=pager(q.order_by(Audit.id.desc()),18))

BOUNDS={'conf':('目标置信度',.05,.9),'threshold':('疑似异常阈值',.01,.99),
 'min_gain':('最低日增重 (g)',1,500),'goal':('目标均重 (g)',1,20000),
 'gap':('巡检间隔 (天)',1,90),'risk':('异常占比上限 (%)',1,100),
 'low':('最低温 (℃)',-40,60),'high':('最高温 (℃)',-40,60),'wet':('湿度上限 (%)',1,100),
 'gas':('氨气上限 (ppm)',1,1000),'carbon':('CO₂ 上限 (ppm)',1,50000),
 'appearance':('外观权重',1,100),'growth':('增重权重',1,100),
 'environment':('环境权重',1,100),'follow':('处置权重',1,100)}

@control.route('/parameters',methods=['GET','POST'])
def parameters():
    if request.method=='POST':
        vals=DEFAULTS.copy()
        if not request.form.get('reset'):
            for key,(label,low,high) in BOUNDS.items():
                v=(float if key in ('threshold','conf') else int)(field(key))
                if not low<=v<=high: raise ValueError(label+'超出允许范围')
                vals[key]=v
            vals.update(mode=field('mode'),limit=int(field('limit')))
            if vals['low']>=vals['high'] or vals['mode'] not in ('two','single') or vals['limit'] not in (150,300,600):
                raise ValueError('请检查温度范围和检测方案')
        db.session.merge(Policy(id=g.owner,values=vals))
        db.session.commit()
        flash('参数已保存，既有检测结果保持不变')
        return redirect('/parameters')
    return view('team.html',title='检测参数配置',bounds=BOUNDS)

