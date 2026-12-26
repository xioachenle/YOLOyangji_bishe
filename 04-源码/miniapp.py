"""微信小程序端 JSON 接口（扩展模块，前缀 /api/mp）。

小程序只是放在手机上的操作入口：拍照或选图后通过 wx.uploadFile 上传到本机，
仍由 vision.py 调用原有 YOLO 权重推理。本模块负责签名 token 鉴权、数据裁剪、
权限校验与操作日志（写入 audit 表，口径与网页端一致）。

- 登录取 token（30 天有效）；改密或管理员重置密码后旧 token 自动失效。
- 只服务用户端（场主 / 养殖管理员 / 饲养员），平台管理员请使用网页端。
- 角色规则沿用网页端：饲养员可提交检测、录入称重，不能处置告警。
- 媒体地址通过 ?token= 鉴权，因为小程序的 <image>/<video> 不能附加请求头。
"""
from datetime import date, datetime, timedelta
from functools import wraps
from hashlib import sha256
from pathlib import Path
import re, secrets, subprocess

from flask import Blueprint, current_app, g, jsonify, request, send_file
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from control import ROLES, policy
from models import (db, Account, Member, Batch, Weighing, Inspection, Alert, Event, Device, Reading, Audit,
                    Notice, Acknowledgement, ACTIONS, KINDS, STATUS, NOTICE_KINDS, NOTICE_LEVELS)

miniapp = Blueprint('miniapp', __name__, url_prefix='/api/mp')
TOKEN_SALT = 'farm-miniapp-token'
TOKEN_MAX_AGE = 30 * 24 * 3600
VIEW = '浏览页面'


# ------------------------------------------------------------------ token 鉴权
def _serializer():
    return URLSafeTimedSerializer(current_app.secret_key, salt=TOKEN_SALT)


def _fingerprint(account):
    # 携带口令哈希摘要：账号重置或修改密码后，已签发的小程序 token 自动失效。
    return sha256(account.password.encode()).hexdigest()[:16]


def issue_token(account):
    return _serializer().dumps({'uid': account.id, 'sig': _fingerprint(account)})


def _token():
    head = request.headers.get('Authorization', '')
    if head.startswith('Bearer '):
        return head[7:].strip()
    return request.args.get('token', '')


def _resolve(token):
    try:
        data = _serializer().loads(token, max_age=TOKEN_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None
    if not isinstance(data, dict):
        return None
    account = db.session.get(Account, data.get('uid'))
    if not account or account.platform:
        return None
    if not secrets.compare_digest(_fingerprint(account), str(data.get('sig', ''))):
        return None
    return account


def api(fn):
    """解析 token 并设置 g.account / g.owner / g.role / g.actor / g.cfg，规则同网页端 control.access。"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _token()
        account = _resolve(token) if token else None
        if not account:
            return jsonify(ok=False, code='unauthorized', error='登录已失效，请重新登录'), 401
        if account.disabled:
            return jsonify(ok=False, code='disabled', error='账号已停用，请联系平台管理员'), 403
        member = db.session.get(Member, account.id)
        if member and not member.active:
            return jsonify(ok=False, code='disabled', error='账号已停用，请联系平台管理员'), 403
        g.account = account
        g.owner = member.owner if member else account.id
        g.role = member.role if member else 'admin'
        g.actor = account.login
        g.portal = 'miniapp'
        g.cfg = policy(g.owner)
        return fn(*args, **kwargs)
    return wrapper


# ------------------------------------------------------------------ 统一 JSON 错误
@miniapp.errorhandler(ValueError)
def _value_error(error):
    db.session.rollback()
    return jsonify(ok=False, error=str(error)), 400


@miniapp.errorhandler(IntegrityError)
def _integrity(error):
    db.session.rollback()
    return jsonify(ok=False, error='记录重复或状态已变化，请刷新后重试'), 400


@miniapp.errorhandler(StaleDataError)
def _stale(error):
    db.session.rollback()
    return jsonify(ok=False, error='处置状态已变化，请刷新页面'), 409


@miniapp.errorhandler(413)
def _too_large(error):
    return jsonify(ok=False, error='本次文件合计超过 300 MB'), 413


@miniapp.errorhandler(Exception)
def _unexpected(error):
    from werkzeug.exceptions import HTTPException
    if isinstance(error, HTTPException):
        message = {404: '找不到数据或无权访问', 405: '请求方式不支持', 413: '本次文件合计超过 300 MB'}.get(error.code)
        return jsonify(ok=False, error=message or error.description or '请求失败'), error.code
    db.session.rollback()
    current_app.logger.exception('小程序接口异常: %s %s', request.method, request.path)
    return jsonify(ok=False, error='服务器处理失败，请稍后重试'), 500


# ------------------------------------------------------------------ 通用小工具
def body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def missing(message='找不到数据或无权访问'):
    return jsonify(ok=False, error=message), 404


def forbidden(message='当前角色没有此操作权限'):
    return jsonify(ok=False, error=message), 403


def iso(value):
    return value.isoformat() if value else None


def stamp(value, fmt='%Y-%m-%d %H:%M'):
    return value.strftime(fmt) if value else None


def text(value, length, label, optional=False):
    value = str(value if value is not None else '').strip()
    if len(value) > length or (not value and not optional):
        raise ValueError(f'请填写{label}并检查长度')
    return value


def day_of(value, label='日期'):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise ValueError(label + '格式无效')


def pick_batch(key, required=False):
    if key in (None, ''):
        if required:
            raise ValueError('请选择养殖批次')
        return None
    try:
        key = int(key)
    except (TypeError, ValueError):
        raise ValueError('批次参数无效')
    batch = Batch.query.filter_by(owner=g.owner, id=key).first()
    if not batch:
        raise ValueError('找不到该养殖批次')
    return batch


def all_batches():
    return Batch.query.filter_by(owner=g.owner).order_by(Batch.ended.is_not(None), Batch.id).all()


def batch_brief(b):
    return dict(id=b.id, name=b.name, breed=b.breed, zone=b.zone, entered=iso(b.entered), age=b.age,
                size=b.size, days=b.days(), ended=bool(b.ended))


def log_action(action, resource):
    db.session.add(Audit(owner=g.owner, actor=g.actor, action=action, resource=resource[:160]))
    db.session.commit()


def log_view(label):
    """页面浏览口径与网页端 activity.log_page_view 一致：同一页面 45 秒内只记一次。"""
    now = datetime.now()
    recent = Audit.query.filter(Audit.owner == g.owner, Audit.actor == g.actor, Audit.action == VIEW,
                                Audit.resource == label, Audit.at >= now - timedelta(seconds=45)).first()
    if recent:
        return
    db.session.add(Audit(owner=g.owner, actor=g.actor, at=now, action=VIEW, resource=label))
    db.session.commit()


# ------------------------------------------------------------------ 数据裁剪
def alert_brief(a):
    return dict(id=a.id, state=a.state, state_label=STATUS.get(a.state, a.state), level=a.level)


def event_brief(e):
    return dict(id=e.id, action=e.action, actor=e.actor, note=e.note, at=stamp(e.at), due=iso(e.due),
                evidence_id=e.evidence_id)


def record_brief(r):
    alert = r.alert
    return dict(id=r.id, name=r.name, kind=r.kind, kind_label=KINDS.get(r.kind, r.kind), mode=r.mode, scheme=r.scheme,
                at=stamp(r.at), date=r.at.strftime('%Y-%m-%d'), total=r.total, sick=r.sick, healthy=r.healthy,
                rate=r.rate, ms=r.ms, frames=r.frames, demo=bool(r.demo), conf=r.conf,
                batch_id=r.batch_id, batch_name=r.batch.name if r.batch else '',
                alert=alert_brief(alert) if alert else None,
                thumb=f'/api/mp/media/{r.id}/thumb', result=f'/api/mp/media/{r.id}/result')


def alert_view(a):
    r = a.record
    return dict(id=a.id, record_id=r.id, state=a.state, state_label=STATUS.get(a.state, a.state), level=a.level,
                due=iso(a.due), revision=a.revision, sick=r.sick, total=r.total, name=r.name,
                kind=r.kind, kind_label=KINDS.get(r.kind, r.kind), at=stamp(r.at), date=r.at.strftime('%Y-%m-%d'),
                batch_id=r.batch_id, batch_name=r.batch.name if r.batch else '',
                thumb=f'/api/mp/media/{r.id}/thumb', result=f'/api/mp/media/{r.id}/result',
                events=[event_brief(e) for e in a.events],
                actions=[dict(action=k, label=v[2]) for k, v in ACTIONS.items() if a.state in v[0].split()])


def _read_notice_codes():
    rows = db.session.query(Acknowledgement.code).filter(Acknowledgement.account == g.account.id,
                                                         Acknowledgement.code.like('notice-%')).all()
    return {code for code, in rows}


def notice_brief(n, read=None):
    from activity import notice_code
    read = _read_notice_codes() if read is None else read
    return dict(id=n.id, title=n.title, body=n.body, category=n.category,
                category_label=NOTICE_KINDS.get(n.category, n.category),
                level=n.level, level_label=NOTICE_LEVELS.get(n.level, n.level), pinned=bool(n.pinned),
                created=stamp(n.created, '%Y-%m-%d'), read=notice_code(n) in read)


def _session_payload(account):
    member = db.session.get(Member, account.id)
    role = member.role if member else 'admin'
    owner = db.session.get(Account, member.owner if member else account.id) or account
    return dict(token=issue_token(account),
                user=dict(id=account.id, login=account.login, name=account.name, farm=owner.farm,
                          role=role, role_label=ROLES.get(role, role), owner=owner.id, demo=bool(account.demo),
                          can_handle=role in ('admin', 'manager')))


# ------------------------------------------------------------------ 账号
@miniapp.post('/login')
def login():
    data = body()
    username = str(data.get('login', '')).strip()
    password = str(data.get('password', ''))
    u = Account.query.filter_by(login=username).first()
    m = db.session.get(Member, u.id) if u else None
    if not u or not u.verify(password) or (m and not m.active):
        return jsonify(ok=False, error='账号或密码不正确'), 401
    if u.platform:
        return jsonify(ok=False, error='平台管理员请使用网页端管理后台'), 403
    if u.disabled:
        return jsonify(ok=False, error='账号已停用，请联系平台管理员'), 403
    payload = _session_payload(u)
    db.session.add(Audit(owner=payload['user']['owner'], actor=u.login, action='登录', resource='小程序 · 登录'))
    db.session.commit()
    return jsonify(ok=True, **payload)


@miniapp.post('/register')
def register():
    data = body()
    username = str(data.get('login', '')).strip()
    password = str(data.get('password', ''))
    farm = str(data.get('farm', '')).strip()[:40] or '我的养殖场'
    if not re.fullmatch(r'[\w.-]{3,32}', username) or not 8 <= len(password) <= 100:
        raise ValueError('账号需 3–32 个字符，密码需 8–100 位')
    if Account.query.filter_by(login=username).first():
        raise ValueError('账号已存在，请更换名称')
    u = Account(login=username, name=username[:30], farm=farm)
    u.set_password(password)
    db.session.add(u)
    db.session.commit()
    payload = _session_payload(u)
    db.session.add(Audit(owner=u.id, actor=u.login, action='登录', resource='小程序 · 注册并登录'))
    db.session.commit()
    return jsonify(ok=True, **payload)


@miniapp.get('/me')
@api
def me():
    payload = _session_payload(g.account)
    payload.pop('token', None)
    return jsonify(ok=True, **payload)


@miniapp.post('/logout')
@api
def logout():
    log_action('退出登录', '小程序 · 退出登录')
    return jsonify(ok=True)


# ------------------------------------------------------------------ 总览
@miniapp.get('/home')
@api
def home():
    from reports import summary
    from handbook import tip_of_day
    from livestock import home_tasks
    import activity
    days = request.args.get('days', 7, type=int)
    if days not in (7, 14, 30):
        days = 7
    batch = pick_batch(request.args.get('batch'))
    q = Inspection.query.filter_by(owner=g.owner)
    if batch:
        q = q.filter(Inspection.batch_id == batch.id)
    q = q.order_by(Inspection.at.desc(), Inspection.id.desc())
    end = date.today()
    latest = q.first()
    if latest and latest.demo and latest.at.date() < end - timedelta(days=days - 1):
        end = latest.at.date()
    recent = q.filter(Inspection.at >= end - timedelta(days=days - 1)).all()
    previous = q.filter(Inspection.at >= end - timedelta(days=days * 2 - 1),
                        Inspection.at < end - timedelta(days=days - 1)).count()
    open_q = Alert.query.join(Inspection).filter(Inspection.owner == g.owner, Alert.state.in_(['pending', 'watch']))
    if batch:
        open_q = open_q.filter(Inspection.batch_id == batch.id)
    open_alerts = sorted(open_q.all(), key=lambda a: (a.record.at, a.id), reverse=True)
    areas = all_batches()
    stations = Device.query.join(Batch).filter(Batch.owner == g.owner, Device.active.is_(True),
                                               Batch.ended.is_(None)).count()
    stats = summary(recent, days, end)
    tip = tip_of_day(date.today())
    tasks = home_tasks(3)
    notices = activity.notices_for(g.account, 3)
    read = _read_notice_codes()
    owner = db.session.get(Account, g.owner) or g.account
    log_view('小程序·数据总览')
    return jsonify(ok=True, today=iso(date.today()), days=days, end=iso(end),
        user=dict(name=g.account.name, farm=owner.farm, role=g.role, role_label=ROLES.get(g.role, g.role)),
        tip=dict(tag=tip['tag'], text=tip['text']),
        stats=dict(inspections=stats['tasks'], previous=previous, total=stats['total'], healthy=stats['healthy'],
                   sick=stats['sick'], rate=stats['rate'], alerts_open=len(open_alerts),
                   pending=sum(a.state == 'pending' for a in open_alerts),
                   watching=sum(a.state == 'watch' for a in open_alerts),
                   batches=len(areas), open_batches=sum(not b.ended for b in areas),
                   size_total=sum(b.size for b in areas if not b.ended), stations=stations),
        trend=dict(labels=stats['dates'], counts=stats['counts'], good=stats['good'], bad=stats['bad'],
                   rates=stats['rates']),
        areas=[batch_brief(b) for b in areas],
        rows=[record_brief(r) for r in recent[:5]],
        issues=[dict(id=a.id, record_id=a.record_id, level=a.level, state=a.state,
                     state_label=STATUS.get(a.state, a.state), sick=a.record.sick, total=a.record.total,
                     at=stamp(a.record.at), batch=a.record.batch.name if a.record.batch else '', due=iso(a.due),
                     thumb=f'/api/mp/media/{a.record_id}/thumb') for a in open_alerts[:4]],
        tasks=dict(total=tasks['total'], overdue=tasks['overdue'],
                   rows=[dict(title=x['title'], due=iso(x['due']), overdue=x['overdue'], auto=x['auto'])
                         for x in tasks['rows']]),
        notices=[notice_brief(n, read) for n in notices])


# ------------------------------------------------------------------ 养殖批次与生长档案
@miniapp.get('/batches')
@api
def batch_list():
    from insights import current
    rows = []
    for b in all_batches():
        s = current(b)
        rows.append(dict(**batch_brief(b), avg=s['avg'], rate=s['rate'], score=s['score'], pending=s['pending'],
                         total=s['total'], sick=s['sick'], gain=s['gain'], samples=len(b.readings),
                         simulated=bool(s['simulated']), tips=s['tips']))
    log_view('小程序·养殖批次')
    return jsonify(ok=True, batches=rows)


@miniapp.get('/growth')
@api
def growth():
    from insights import prediction
    from reports import weights
    areas = all_batches()
    b = pick_batch(request.args.get('batch')) or next((x for x in areas if not x.ended), None) or next(iter(areas), None)
    out = dict(ok=True, areas=[batch_brief(x) for x in areas], batch=None, rows=[], chart=None, prediction=None,
               review=None, goal=g.cfg['goal'], min_gain=g.cfg['min_gain'], today=iso(date.today()))
    if not b:
        return jsonify(**out)
    result, chart = prediction(b)
    review = weights(b, g.cfg['min_gain'])
    rows = []
    for i, w in enumerate(b.readings):
        rows.append(dict(id=w.id, day=iso(w.day), age=b.days(w.day), avg=w.avg, count=len(w.weights),
                         note=w.note or '', demo=bool(w.demo), gain=review['changes'][i],
                         state=review['states'][i], target=review['refs'][i]))
    out.update(batch=batch_brief(b), rows=rows,
        chart=dict(labels=[str(x) for x in chart['labels']], series=chart['series']),
        review=dict(alert=review['alert'], streak=review['streak'], simulated=bool(review['simulated'])),
        prediction=dict(count=result['count'], gain=result['gain'], week=result['week'],
                        fortnight=result['fortnight'], eta=result['eta'],
                        dates=[iso(d) for d in result.get('dates', [])], mae=result['mae'], rmse=result['rmse'],
                        bias=result['bias'],
                        details=[dict(start=iso(d['start']), end=iso(d['end']), span=d['span'],
                                      estimate=d['estimate'], actual=d['actual'], error=d['error'],
                                      absolute=d['absolute']) for d in result['details'][-4:]],
                        fixed={str(k): dict(mae=v['mae'], rmse=v['rmse'], bias=v['bias'], n=len(v['details']))
                               for k, v in result['fixed'].items()}))
    log_view('小程序·生长档案')
    return jsonify(**out)


@miniapp.post('/growth')
@api
def add_weight():
    data = body()
    b = pick_batch(data.get('batch'), required=True)
    if b.ended:
        raise ValueError('该批次已结束，不能录入称重')
    d = day_of(data.get('day'), '称重日期')
    if not b.entered <= d <= date.today():
        raise ValueError('称重日期必须在养殖期内且不晚于今天')
    raw = str(data.get('weights', '')).strip()
    try:
        values = [float(x) for x in re.split(r'[,，;；\s]+', raw) if x]
    except ValueError:
        raise ValueError('请输入用逗号或空格分开的克数')
    if not values or len(values) > min(500, b.size) or not all(0 < v <= 20000 for v in values):
        raise ValueError('每只体重需在 0–20000 克之间，样本不能超过入栏量或 500 只')
    note = str(data.get('note', '')).strip()
    if len(note) > 400:
        raise ValueError('备注最多 400 字')
    if Weighing.query.filter_by(batch_id=b.id, day=d).first():
        raise ValueError('该批次当天已有称重记录，请更换日期或在网页端编辑')
    w = Weighing(batch_id=b.id, day=d, weights=values, note=note)
    db.session.add(w)
    db.session.commit()
    summary = f'小程序 · {b.name} · {d} · {len(values)} 只 · 均重 {w.avg} g'
    log_action('更新称重', summary)
    return jsonify(ok=True, id=w.id)


# ------------------------------------------------------------------ 检测
@miniapp.post('/analyze')
@api
def analyze():
    """复用网页端 /analyze 的推理与入库逻辑；小程序每次上传 1 张（或 1 段）文件。"""
    import vision
    from routes import analyze as run
    ext = str(request.form.get('ext', '')).lower()
    ext = ext if ext.startswith('.') else ('.' + ext if ext else '')
    for f in request.files.getlist('file'):
        # 个别机型临时文件没有扩展名：按客户端提供的原始扩展名校验
        if ext in vision.EXT and Path(f.filename or '').suffix.lower() not in vision.EXT:
            f.filename = 'phone' + ext
    result = run()
    if not isinstance(result, dict):
        raise ValueError('检测未返回结果，请重试')
    records = []
    for item in result.get('records', []):
        r = Inspection.query.filter_by(owner=g.owner, id=item['id']).first()
        if r:
            records.append(record_brief(r))
    if records:
        log_action('提交检测', '小程序 · 巡检 #' + ', '.join(str(r['id']) for r in records))
    return jsonify(ok=True, records=records, errors=result.get('errors', []))


@miniapp.get('/records')
@api
def records():
    q = Inspection.query.filter_by(owner=g.owner)
    b = pick_batch(request.args.get('batch'))
    if b:
        q = q.filter(Inspection.batch_id == b.id)
    kind = request.args.get('kind', '')
    if kind in KINDS:
        q = q.filter(Inspection.kind == kind)
    result = request.args.get('result', '')
    if result == 'bad':
        q = q.filter(Inspection.sick > 0)
    elif result == 'ok':
        q = q.filter(Inspection.sick == 0, Inspection.total > 0)
    elif result == 'empty':
        q = q.filter(Inspection.total == 0)
    size = 10
    page = max(1, request.args.get('page', 1, type=int))
    total = q.count()
    rows = q.order_by(Inspection.at.desc(), Inspection.id.desc()).offset((page - 1) * size).limit(size).all()
    log_view('小程序·检测记录')
    return jsonify(ok=True, records=[record_brief(r) for r in rows], page=page, size=size, total=total,
                   has_more=page * size < total)


@miniapp.get('/record/<int:key>')
@api
def record(key):
    r = Inspection.query.filter_by(owner=g.owner, id=key).first()
    if not r:
        return missing('找不到该检测记录')
    objects = [dict(label=t.label, label_text='疑似异常' if t.label == 'sick_chicken' else '健康',
                    sick=t.label == 'sick_chicken', confidence=round(t.confidence, 3),
                    det_conf=None if t.det_conf is None else round(t.det_conf, 3),
                    track_id=t.track_id, box=[t.x1, t.y1, t.x2, t.y2]) for t in r.objects]
    objects.sort(key=lambda o: (not o['sick'], -o['confidence']))
    out = record_brief(r)
    out.update(src=f'/api/mp/media/{r.id}/src', objects=objects,
               alert=alert_view(r.alert) if r.alert else None)
    log_view('小程序·检测详情')
    return jsonify(ok=True, record=out)


@miniapp.get('/media/<int:key>/<which>')
@api
def media(key, which):
    import vision
    from routes import media_path
    r = Inspection.query.filter_by(owner=g.owner, id=key).first()
    if not r or which not in ('thumb', 'src', 'result'):
        return missing('找不到该文件')
    try:
        p = media_path(r, which)
    except Exception:
        return missing('找不到该文件')
    if not p.is_file():
        return missing('文件不存在')
    if which == 'src' and r.frames and not r.demo:
        try:
            p = vision.playback(p, r.frames)
        except (OSError, subprocess.SubprocessError):
            current_app.logger.warning('视频预览转码失败，回退到原件 #%s', key, exc_info=True)
    return send_file(p, conditional=True)


# ------------------------------------------------------------------ 告警处置
@miniapp.get('/alerts')
@api
def alerts():
    q = Alert.query.join(Inspection).filter(Inspection.owner == g.owner)
    state = request.args.get('state', '')
    if state in STATUS:
        q = q.filter(Alert.state == state)
    level = request.args.get('level', '')
    if level == 'high':
        q = q.filter(Inspection.sick >= 3)
    elif level == 'normal':
        q = q.filter(Inspection.sick < 3)
    size = 10
    page = max(1, request.args.get('page', 1, type=int))
    total = q.count()
    rows = q.order_by(Inspection.at.desc(), Alert.id.desc()).offset((page - 1) * size).limit(size).all()
    out = []
    for a in rows:
        r = a.record
        last = a.events[-1] if a.events else None
        out.append(dict(id=a.id, record_id=r.id, level=a.level, state=a.state,
                        state_label=STATUS.get(a.state, a.state), due=iso(a.due), revision=a.revision,
                        sick=r.sick, total=r.total, name=r.name, kind=r.kind, kind_label=KINDS.get(r.kind, r.kind),
                        at=stamp(r.at), batch_id=r.batch_id, batch_name=r.batch.name if r.batch else '',
                        thumb=f'/api/mp/media/{r.id}/thumb', events=len(a.events),
                        last=event_brief(last) if last else None))
    counts = {k: 0 for k in ['all', *STATUS]}
    for st, n in db.session.query(Alert.state, func.count(Alert.id)).join(Inspection).filter(
            Inspection.owner == g.owner).group_by(Alert.state).all():
        counts[st] = n
        counts['all'] += n
    log_view('小程序·告警处置')
    return jsonify(ok=True, alerts=out, counts=counts, page=page, size=size, total=total,
                   has_more=page * size < total, states=[dict(key=k, label=v) for k, v in STATUS.items()])


@miniapp.get('/alert/<int:key>')
@api
def alert_item(key):
    a = Alert.query.join(Inspection).filter(Inspection.owner == g.owner, Alert.id == key).first()
    if not a:
        return missing('找不到该告警')
    log_view('小程序·告警详情')
    return jsonify(ok=True, alert=alert_view(a), today=iso(date.today()),
                   can_handle=g.role in ('admin', 'manager'))


@miniapp.post('/alert/<int:key>')
@api
def alert_handle(key):
    if g.role not in ('admin', 'manager'):
        return forbidden()
    a = Alert.query.join(Inspection).filter(Inspection.owner == g.owner, Alert.id == key).first()
    if not a:
        return missing('找不到该告警')
    data = body()
    act = str(data.get('action', ''))
    allowed = {k: v[2] for k, v in ACTIONS.items() if a.state in v[0].split()}
    if act not in allowed:
        raise ValueError('当前状态不能执行该操作，请刷新后重试')
    try:
        revision = int(data.get('revision'))
    except (TypeError, ValueError):
        raise ValueError('缺少处置版本号，请刷新后重试')
    if revision != a.revision:
        raise ValueError('处置状态已变化，请刷新页面')
    note = text(data.get('note'), 800, '处置说明')
    due = day_of(data.get('due'), '计划复查日期') if data.get('due') and act in ('confirm', 'note') else None
    if due and due < date.today():
        raise ValueError('计划复查日期不能早于今天')
    _, a.state, label = ACTIONS[act]
    a.due = due
    a.revision += 1
    a.events.append(Event(actor=g.account.name, note=note, action=label, due=due))
    db.session.add(Audit(owner=g.owner, actor=g.actor, action='告警处置',
                         resource=f'小程序 · #{a.id} {label} · {note}'[:160]))
    db.session.commit()
    return jsonify(ok=True, alert=alert_view(a))


# ------------------------------------------------------------------ 环境监测
@miniapp.get('/environment')
@api
def environment():
    from operations import devices_for_owner, readings, issues, FIELDS, SOURCES
    devices = devices_for_owner()
    selected = None
    if request.args.get('device'):
        try:
            wanted = int(request.args['device'])
        except (TypeError, ValueError):
            raise ValueError('设备参数无效')
        selected = next((d for d in devices if d.id == wanted), None)
        if not selected:
            raise ValueError('找不到该监测设备')
    elif devices:
        selected = next((d for d in devices if d.active and not d.batch.ended), devices[0])
    all_readings = readings()
    out = []
    for d in devices:
        x = all_readings.filter(Reading.device_id == d.id).first()
        out.append(dict(id=d.id, name=d.name, batch_id=d.batch_id, batch_name=d.batch.name, source=d.source,
                        source_label=SOURCES.get(d.source, d.source), active=bool(d.active),
                        ended=bool(d.batch.ended),
                        latest=dict(id=x.id, at=stamp(x.at), values=x.values, issues=issues(x.values, g.cfg))
                        if x else None))
    rows = all_readings.filter(Reading.device_id == selected.id).limit(48).all()[::-1] if selected else []
    log_view('小程序·环境监测')
    return jsonify(ok=True, devices=out, selected=selected.id if selected else None,
        metrics=[dict(key=k, name=v[0], unit=v[1]) for k, v in FIELDS.items()],
        readings=[dict(id=x.id, at=stamp(x.at), values=x.values, issues=issues(x.values, g.cfg)) for x in rows],
        chart=dict(labels=[x.at.strftime('%m-%d %H:%M') for x in rows],
                   series={k: [x.values.get(k) for x in rows] for k in FIELDS}),
        limits=dict(low=g.cfg['low'], high=g.cfg['high'], wet=g.cfg['wet'], gas=g.cfg['gas'],
                    carbon=g.cfg['carbon']),
        now=stamp(datetime.now()))


# ------------------------------------------------------------------ 平台提醒
@miniapp.get('/notices')
@api
def notices():
    import activity
    read = _read_notice_codes()
    rows = activity.notices_for(g.account)
    log_view('小程序·平台提醒')
    return jsonify(ok=True, notices=[notice_brief(n, read) for n in rows])


@miniapp.post('/notices/<int:key>/read')
@api
def notice_read(key):
    import activity
    n = db.session.get(Notice, key)
    if not n or not n.active or not activity.notice_visible(n, g.account):
        return missing('找不到该提醒')
    code = activity.notice_code(n)
    if not Acknowledgement.query.filter_by(account=g.account.id, code=code).first():
        db.session.add(Acknowledgement(account=g.account.id, code=code))
        db.session.commit()
    return jsonify(ok=True)
