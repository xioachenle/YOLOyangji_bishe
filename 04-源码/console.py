"""Operator console (管理端). Only platform administrators can enter.
It never runs detection itself; it reviews user-portal behavior, data and activity."""
from collections import Counter
from datetime import date, datetime, timedelta
from uuid import uuid4
from flask import Blueprint, abort, flash, redirect, render_template as view, request
from flask_login import current_user, login_required
from sqlalchemy import false, func, or_
from models import (db, Account, Audit, Batch, Inspection, Alert, Member, Notice, Article, Feedback,
                    NOTICE_KINDS, NOTICE_LEVELS, NOTICE_AUDIENCES, KINDS, REVIEW_VERDICTS, FEEDBACK_KINDS, FEEDBACK_STATUS)
from routes import field, day, pager
from reports import excel
import activity

console = Blueprint('console', __name__, url_prefix='/admin')


@console.before_request
def guard():
    if not current_user.is_authenticated:
        return redirect('/login')
    if not current_user.platform:
        abort(403)


def _user(key):
    u = db.session.get(Account, key)
    if not u or u.platform: abort(404)
    return u


def _days(default=14):
    d = request.args.get('days', default, type=int)
    return d if d in (7, 14, 30) else default


def _audit(action, resource):
    db.session.add(Audit(owner=current_user.id, actor=current_user.login, action=action, resource=resource[:160]))


@console.get('/')
@console.get('')
def home():
    days = _days(14)
    now = datetime.now()
    s = activity.summary(now)
    ranking = activity.activity_rows(now=now)
    for r in ranking: r['tier'] = activity.tier(r)
    ranking.sort(key=lambda r: (-r['active_days'], -r['ops'], -(r['last'].timestamp() if r['last'] else 0)))
    return view('console/home.html', title='管理总览', s=s, series=activity.series(days, now), days=days,
                ranking=ranking[:5], recent=activity.recent_actions(8), now=now)


@console.get('/users')
def users():
    q = (request.args.get('q') or '').strip()
    state = request.args.get('state', '')
    sort = request.args.get('sort', 'new')
    all_accounts = activity.user_accounts()
    counts = dict(all=len(all_accounts), active=sum(not a.disabled for a in all_accounts),
                  disabled=sum(a.disabled for a in all_accounts), demo=sum(a.demo for a in all_accounts))
    accounts = all_accounts
    if q:
        needle = q.lower()
        accounts = [a for a in accounts if needle in (a.login + ' ' + a.name + ' ' + a.farm).lower()]
    if state == 'active': accounts = [a for a in accounts if not a.disabled]
    elif state == 'disabled': accounts = [a for a in accounts if a.disabled]
    elif state == 'demo': accounts = [a for a in accounts if a.demo]
    rows = activity.activity_rows(accounts)
    for r in rows: r['tier'] = activity.tier(r)
    if sort == 'active':
        rows.sort(key=lambda r: (-(r['last'].timestamp() if r['last'] else 0), -r['active_days']))
    elif sort == 'detect':
        rows.sort(key=lambda r: (-r['detections'], -r['ops']))
    else:
        rows.sort(key=lambda r: (-(r['account'].created.timestamp() if r['account'].created else 0), -r['account'].id))
    page = max(1, request.args.get('page', 1, type=int))
    size = 12
    total = len(rows)
    pages = max(1, (total + size - 1) // size)
    return view('console/users.html', title='用户管理', rows=rows[(page - 1) * size:page * size], total=total,
                page=page, pages=pages, q=q, state=state, sort=sort, counts=counts)


@console.post('/users/<int:key>/status')
def user_status(key):
    u = _user(key)
    disable = request.form.get('action') == 'disable'
    u.disabled = disable
    _audit('停用用户' if disable else '启用用户', u.login + ' · ' + u.farm)
    db.session.commit()
    flash(('已停用 ' if disable else '已启用 ') + u.name + '（' + u.login + '）的账号')
    return redirect('/admin/users')


@console.post('/users/<int:key>/password')
def user_password(key):
    u = _user(key)
    password = request.form.get('password', '')
    if not 8 <= len(password) <= 100: raise ValueError('新密码需为 8–100 位')
    u.set_password(password)
    _audit('重置用户密码', u.login + ' · ' + u.farm)
    db.session.commit()
    flash('已重置 ' + u.login + ' 的登录密码')
    return redirect('/admin/users')


@console.get('/users/<int:key>')
def user_detail(key):
    u = _user(key)
    now = datetime.now()
    row = activity.activity_rows([u], now=now)[0]
    row['tier'] = activity.tier(row)
    alerts_total = Alert.query.join(Inspection, Alert.record_id == Inspection.id).filter(Inspection.owner == u.id).count()
    batches = Batch.query.filter_by(owner=u.id).order_by(Batch.id).all()
    recent = Inspection.query.filter_by(owner=u.id).order_by(Inspection.at.desc(), Inspection.id.desc()).limit(8).all()
    history = pager(Audit.query.filter_by(owner=u.id).order_by(Audit.at.desc(), Audit.id.desc()), 10)
    return view('console/user.html', title='用户详情', u=u, row=row, series=activity.series(30, now, owner=u.id),
                batches=batches, recent=recent, history=history, alerts_total=alerts_total, now=now)


@console.get('/behavior')
def behavior():
    accounts = activity.user_accounts()
    amap = {a.id: a for a in accounts}
    ids = list(amap)
    q = Audit.query.filter(Audit.owner.in_(ids)) if ids else Audit.query.filter(false())
    if request.args.get('user', type=int):
        q = q.filter(Audit.owner == request.args['user'])
    if request.args.get('action'):
        q = q.filter(Audit.action == request.args['action'])
    if request.args.get('start'):
        q = q.filter(Audit.at >= day(request.args['start']))
    if request.args.get('end'):
        q = q.filter(Audit.at <= datetime.combine(day(request.args['end']), datetime.max.time()))
    if request.args.get('q'):
        q = q.filter(Audit.resource.contains(request.args['q'].strip(), autoescape=True))
    q = q.order_by(Audit.at.desc(), Audit.id.desc())
    actions = sorted({a for a, in db.session.query(Audit.action).filter(Audit.owner.in_(ids)).distinct()} ) if ids else []
    if 'export' in request.args:
        return excel('用户行为记录', ['时间', '用户', '账号', '养殖场', '操作', '对象'],
                     ([x.at.strftime('%Y-%m-%d %H:%M:%S') if x.at else '', amap[x.owner].name, amap[x.owner].login,
                       amap[x.owner].farm, x.action, x.resource] for x in q))
    return view('console/behavior.html', title='行为记录', page=pager(q, 20), users=accounts, amap=amap,
                actions=actions, filters=request.args)


@console.get('/activity')
def activity_view():
    days = _days(30)
    now = datetime.now()
    rows = activity.activity_rows(now=now)
    for r in rows: r['tier'] = activity.tier(r)
    rows.sort(key=lambda r: (-r['active_days'], -r['ops'], -(r['last'].timestamp() if r['last'] else 0)))
    s = activity.summary(now)
    tiers = Counter(r['tier'][0] for r in rows)
    tier_order = ['高活跃', '中活跃', '低活跃', '新用户', '沉睡']
    top = activity.top_actions(30, now)
    top_chart = {'labels': [t[0] for t in top], 'series': {'次数': [t[1] for t in top]}, 'bars': True}
    tier_chart = {'labels': tier_order, 'series': {'用户数': [tiers.get(n, 0) for n in tier_order]}, 'bars': True}
    if 'export' in request.args:
        return excel('用户活跃度', ['用户', '账号', '养殖场', '活跃分层', '注册日期', '近 7 日活跃天数', '近 30 日活跃天数',
                                '近 30 日操作次数', '近 30 日页面浏览', '累计检测', '最近活跃', '账号状态'],
                     ([r['account'].name, r['account'].login, r['account'].farm, r['tier'][0],
                       r['account'].created.strftime('%Y-%m-%d') if r['account'].created else '',
                       r['days7'], r['active_days'], r['ops'], r['views'], r['detections'],
                       r['last'].strftime('%Y-%m-%d %H:%M') if r['last'] else '从未活跃',
                       '已停用' if r['account'].disabled else '正常'] for r in rows))
    return view('console/activity.html', title='用户活跃度', rows=rows, s=s, days=days, now=now,
                series=activity.series(days, now), top=activity.top_actions(30, now),
                top_chart=top_chart, tier_chart=tier_chart,
                tiers=[(name, tiers.get(name, 0)) for name in tier_order])


@console.get('/data')
def data_view():
    days = _days(14)
    now = datetime.now()
    o = activity.data_overview(days, now)
    for r in o['rows']: r['tier'] = activity.tier(r)
    o['rows'].sort(key=lambda r: (-r['detections'], -r['targets']))
    kind_rows = [(KINDS.get(k, k), o['kinds'].get(k, 0)) for k in ('image', 'video', 'camera', 'replay')]
    if 'export' in request.args:
        return excel('用户数据统计', ['用户', '账号', '养殖场', '批次', '巡检次数', '检出只次', '疑似异常只次',
                                  '外观健康率 (%)', '告警数', '未结告警', '账号状态', '注册日期'],
                     ([r['account'].name, r['account'].login, r['account'].farm, r['batches'], r['detections'],
                       r['targets'], r['sick'], r['rate'] if r['rate'] is not None else '',
                       r['alerts'], r['pending'], '已停用' if r['account'].disabled else '正常',
                       r['account'].created.strftime('%Y-%m-%d') if r['account'].created else ''] for r in o['rows']))
    return view('console/data.html', title='数据统计', o=o, days=days, now=now, kind_rows=kind_rows)


@console.route('/notices', methods=['GET', 'POST'])
def notices():
    if request.method == 'POST':
        op = request.form.get('op', 'create')
        if op == 'delete':
            n = db.session.get(Notice, int(field('id')))
            if not n: abort(404)
            title = n.title
            db.session.delete(n)
            _audit('删除提醒', title)
            db.session.commit()
            flash('提醒已删除')
            return redirect('/admin/notices')
        title, body = field('title', 80), field('body', 2000)
        category, level = field('category'), field('level')
        if category not in NOTICE_KINDS or level not in NOTICE_LEVELS:
            raise ValueError('请检查提醒分类和级别')
        audience = request.form.get('audience', 'all') or 'all'
        if audience not in NOTICE_AUDIENCES: raise ValueError('请选择推送对象')
        target_id = None
        if audience == 'user':
            target = db.session.get(Account, request.form.get('user_id', type=int))
            if not target or target.platform: raise ValueError('请选择指定用户')
            target_id = target.id
        pinned, active = bool(request.form.get('pinned')), bool(request.form.get('active'))
        if op == 'create':
            db.session.add(Notice(title=title, body=body, category=category, level=level, pinned=pinned,
                                  active=active, audience=audience, user_id=target_id, author=current_user.name))
            _audit('发布提醒', title)
        else:
            n = db.session.get(Notice, int(field('id')))
            if not n: abort(404)
            n.title, n.body, n.category, n.level = title, body, category, level
            n.pinned, n.active, n.audience, n.user_id = pinned, active, audience, target_id
            n.updated = datetime.now()
            _audit('更新提醒', title)
        db.session.commit()
        flash('提醒已保存，用户端首页与养殖手册将同步显示')
        return redirect('/admin/notices')
    edit = db.session.get(Notice, request.args.get('edit', type=int)) if request.args.get('edit', type=int) else None
    items = Notice.query.order_by(Notice.active.desc(), Notice.pinned.desc(), Notice.created.desc()).all()
    accounts = activity.user_accounts()
    stats = {n.id: dict(recipients=activity.notice_recipients(n, accounts), read=activity.notice_read_count(n)) for n in items}
    return view('console/notices.html', title='提醒公告', items=items, edit=edit, kinds=NOTICE_KINDS, levels=NOTICE_LEVELS,
                audiences=NOTICE_AUDIENCES, users=accounts, stats=stats)


@console.get('/retention')
def retention():
    now = datetime.now()
    r = activity.retention(now)
    cohort_chart = {'labels': ['第 1 周', '第 2 周', '第 3 周', '第 4 周', '第 5 周'], 'series': {}}
    for c in r['cohorts']:
        cohort_chart['series'][f"{c['start'].strftime('%m/%d')} 注册（{c['size']} 人）"] = [v for v in c['cells']]
    funnel_chart = {'labels': [x[0] for x in r['funnel']], 'series': {'用户数': [x[1] for x in r['funnel']]}, 'bars': True}
    if 'export' in request.args:
        return excel('用户留存分析', ['注册周（周一起）', '新增用户', '第 1 周 (%)', '第 2 周 (%)', '第 3 周 (%)', '第 4 周 (%)', '第 5 周 (%)'],
                     ([str(c['start']), c['size'], *[v if v is not None else '' for v in c['cells']]] for c in r['cohorts']))
    return view('console/retention.html', title='留存分析', r=r, cohort_chart=cohort_chart, funnel_chart=funnel_chart, now=now)


@console.get('/modelops')
def modelops():
    days = _days(14)
    now = datetime.now()
    o = activity.model_ops(now, days)
    trend_chart = {'labels': o['series']['labels'], 'series': {'检测次数': o['series']['counts'], '疑似异常只次': o['series']['sick']}}
    ms_chart = {'labels': o['series']['labels'], 'series': {'平均耗时 (ms)': o['series']['ms']}}
    verdict_chart = {'labels': [REVIEW_VERDICTS[k] for k in ('fp', 'fn', 'ok', 'unsure')], 'bars': True,
                     'series': {'复核数': [o[k] for k in ('fp', 'fn', 'ok', 'unsure')]}}
    mode_chart = {'labels': list(o['modes'].keys()), 'series': {'检测次数': list(o['modes'].values())}, 'bars': True}
    if 'export' in request.args:
        return excel('模型运营监控', ['用户', '账号', '养殖场', '检测次数', '平均耗时 (ms)', '疑似异常只次', '人工复核数',
                                  '误报 (fp)', '漏检 (fn)', '判断一致', '待补拍'],
                     ([r['account'].name, r['account'].login, r['account'].farm, r['detections'],
                       r['avg_ms'] if r['avg_ms'] is not None else '', r['sick'], r['count'], r['fp'], r['fn'], r['ok'], r['unsure']]
                      for r in o['rows']))
    return view('console/modelops.html', title='模型运营监控', o=o, days=days, review_labels=REVIEW_VERDICTS,
                trend_chart=trend_chart, ms_chart=ms_chart, verdict_chart=verdict_chart, mode_chart=mode_chart, now=now)


@console.route('/handbook', methods=['GET', 'POST'])
def handbook_admin():
    from handbook import CATEGORIES, sections_to_text, text_to_sections
    keys = [c['key'] for c in CATEGORIES]
    if request.method == 'POST':
        op = request.form.get('op', 'create')
        if op == 'delete':
            a = db.session.get(Article, int(field('id')))
            if not a: abort(404)
            if a.active and Article.query.filter_by(active=True).count() <= 1:
                raise ValueError('至少保留一篇上架的手册文章')
            title = a.title
            db.session.delete(a)
            _audit('删除手册文章', title)
            db.session.commit()
            flash('文章已从养殖手册移除')
            return redirect('/admin/handbook')
        if op == 'toggle':
            a = db.session.get(Article, int(field('id')))
            if not a: abort(404)
            if a.active and Article.query.filter_by(active=True).count() <= 1:
                raise ValueError('至少保留一篇上架的手册文章')
            a.active = not a.active; a.edited = datetime.now()
            _audit('上架手册文章' if a.active else '下架手册文章', a.title)
            db.session.commit()
            flash('已更新上架状态')
            return redirect('/admin/handbook')
        cat = field('category')
        if cat not in keys: raise ValueError('请选择有效的分类')
        title, summary = field('title', 100), field('summary', 400, True)
        try: minutes = int(request.form.get('minutes', 4) or 4)
        except ValueError: raise ValueError('阅读时长需为整数')
        if not 1 <= minutes <= 60: raise ValueError('阅读时长需在 1–60 分钟之间')
        import re
        tags = [t.strip() for t in re.split(r'[,，、\s]+', request.form.get('tags', '')) if t.strip()][:6]
        sections = text_to_sections(request.form.get('body', ''))
        if not sections: raise ValueError('请填写正文内容')
        refs = []
        for line in request.form.get('refs', '').splitlines():
            if '|' in line:
                name, url = line.split('|', 1)
                if name.strip() and url.strip(): refs.append([name.strip()[:120], url.strip()[:300]])
        updated = field('updated', 20, True) or date.today().isoformat()
        tip, warn = field('tip', 500, True), field('warn', 600, True)
        if op == 'create':
            maxsort = db.session.query(func.max(Article.sort)).scalar() or 0
            db.session.add(Article(slug='art-' + uuid4().hex[:8], category=cat, title=title, summary=summary, minutes=minutes,
                                   tags=tags, sections=sections, tip=tip or None, warn=warn or None, refs=refs,
                                   sort=maxsort + 1, active=True, views=0, updated=updated, edited=datetime.now()))
            _audit('新增手册文章', title)
        else:
            a = db.session.get(Article, int(field('id')))
            if not a: abort(404)
            a.category, a.title, a.summary, a.minutes = cat, title, summary, minutes
            a.tags, a.sections, a.tip, a.warn, a.refs, a.updated = tags, sections, tip or None, warn or None, refs, updated
            a.edited = datetime.now()
            _audit('更新手册文章', title)
        db.session.commit()
        flash('手册文章已保存，用户端养殖手册同步生效')
        return redirect('/admin/handbook')
    edit = db.session.get(Article, request.args.get('edit', type=int)) if request.args.get('edit', type=int) else None
    rows = Article.query.order_by(Article.active.desc(), Article.sort, Article.id).all()
    edit_text = sections_to_text(edit.sections or []) if edit else ''
    edit_refs = '\n'.join(f'{r[0]} | {r[1]}' for r in (edit.refs or []) if len(r) >= 2) if edit else ''
    return view('console/handbook.html', title='手册管理', rows=rows, edit=edit, edit_text=edit_text, edit_refs=edit_refs,
                cats=CATEGORIES)


@console.route('/feedback', methods=['GET', 'POST'])
def feedback_admin():
    if request.method == 'POST':
        f = db.session.get(Feedback, int(field('id')))
        if not f: abort(404)
        status = field('status')
        if status not in FEEDBACK_STATUS: raise ValueError('状态无效')
        reply = field('reply', 1000, True)
        f.status = status
        if reply:
            f.reply = reply; f.replied_by = current_user.name; f.replied_at = datetime.now()
        f.updated = datetime.now()
        _audit('回复用户反馈' if reply else '更新反馈状态', f.title)
        db.session.commit()
        flash('反馈已更新，用户端可查看回复')
        return redirect('/admin/feedback')
    q = Feedback.query
    if request.args.get('status'): q = q.filter(Feedback.status == request.args['status'])
    if request.args.get('category'): q = q.filter(Feedback.category == request.args['category'])
    if request.args.get('q'):
        kw = request.args['q'].strip()
        q = q.filter(or_(Feedback.title.contains(kw, autoescape=True), Feedback.body.contains(kw, autoescape=True)))
    q = q.order_by(Feedback.created.desc(), Feedback.id.desc())
    counts = {k: Feedback.query.filter_by(status=k).count() for k in FEEDBACK_STATUS}
    amap = {a.id: a for a in activity.user_accounts()}
    return view('console/feedback.html', title='用户反馈', page=pager(q, 8), amap=amap, kinds=FEEDBACK_KINDS,
                statuses=FEEDBACK_STATUS, counts=counts, total=Feedback.query.count())
