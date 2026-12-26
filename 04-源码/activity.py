"""User behavior log helpers and aggregate analytics for the operator console.
All figures describe ordinary user-portal accounts only; the platform admin is excluded."""
from collections import defaultdict
from datetime import datetime, time, timedelta
from sqlalchemy import func
from models import (db, Account, Audit, Alert, Batch, Inspection, Reading, Weighing, Device, Review, Notice,
                    Acknowledgement, REVIEW_VERDICTS)

VIEW = '浏览页面'
EXPORT = '导出数据'

PAGE_LABELS = {
    '/': '数据总览', '/batches': '养殖批次', '/growth': '生长档案', '/images': '图片检测', '/videos': '视频检测',
    '/detect': '开始检测', '/live': '实时监控', '/records': '历史检测记录', '/alerts': '告警处置',
    '/evaluation': '模型评估', '/dataset': '数据集管理', '/logs': '操作日志', '/parameters': '检测参数配置', '/environment': '环境监测', '/history': '环境历史记录',
    '/devices': '监测设备管理', '/warnings': '智能异常预警', '/messages': '消息通知中心', '/reviews': '误判样本复核',
    '/compare': '批次对比分析', '/health': '综合健康评估', '/forecast': '生长趋势预测', '/report': '健康分析报告',
    '/tracks': '行为轨迹分析', '/handbook': '养殖手册', '/account': '个人中心', '/meds': '免疫用药档案',
    '/deaths': '死淘存栏日报', '/feed': '饲料耗料管理', '/tasks': '养殖任务日程', '/feedback': '意见反馈',
}
EXPORTS = {'/records': '巡检记录', '/alerts': '告警台账', '/growth': '生长档案', '/history': '环境记录',
           '/reviews': '人工复核', '/report': '健康分析报告', '/forecast': '生长预测回测', '/evaluation': '模型评估表'}
SKIP = {'farm.media', 'farm.sample_image', 'farm.demo_clip'}
TIERS = [('高活跃', 'green'), ('中活跃', 'blue'), ('低活跃', 'gold'), ('新用户', 'gray'), ('沉睡', 'gray')]


def log_page_view(req, response, owner, actor):
    """Record meaningful user-portal page views and exports (source of activity stats)."""
    if req.method != 'GET' or response.status_code != 200: return
    ep = req.endpoint or ''
    if ep == 'static' or ep in SKIP or req.path.startswith('/admin'): return
    now = datetime.now()
    if 'export' in req.args:
        label = EXPORTS.get(req.path)
        if not label: return
        db.session.add(Audit(owner=owner, actor=actor, at=now, action=EXPORT, resource=label + ' · ' + req.path))
        db.session.commit()
        return
    label = PAGE_LABELS.get(req.path) or ('检测详情' if ep == 'farm.detail' else '告警详情' if ep == 'farm.handle' else None)
    if not label: return
    recent = Audit.query.filter(Audit.owner == owner, Audit.actor == actor, Audit.action == VIEW,
                                Audit.resource == label, Audit.at >= now - timedelta(seconds=45)).first()
    if recent: return
    db.session.add(Audit(owner=owner, actor=actor, at=now, action=VIEW, resource=label))
    db.session.commit()


def user_accounts():
    return Account.query.filter(Account.platform.is_(False)).order_by(Account.id).all()


def _start(now, days):
    return datetime.combine((now - timedelta(days=days - 1)).date(), time.min)


def tier(row):
    if row['active_days'] >= 10: return TIERS[0]
    if row['active_days'] >= 4: return TIERS[1]
    if row['active_days'] >= 1: return TIERS[2]
    return TIERS[3] if row['age'] <= 7 else TIERS[4]


def activity_rows(accounts=None, now=None, days=30):
    now = now or datetime.now()
    today = now.date()
    accounts = list(accounts) if accounts is not None else user_accounts()
    ids = [a.id for a in accounts]
    if not ids: return []
    week = today - timedelta(days=6)
    audits = Audit.query.filter(Audit.owner.in_(ids), Audit.at >= _start(now, days)).all()
    by = defaultdict(list)
    for x in audits:
        if x.at: by[x.owner].append(x)
    last_all = dict(db.session.query(Audit.owner, func.max(Audit.at)).filter(Audit.owner.in_(ids)).group_by(Audit.owner).all())
    det_all = dict(db.session.query(Inspection.owner, func.count(Inspection.id)).filter(Inspection.owner.in_(ids)).group_by(Inspection.owner).all())
    det_recent = dict(db.session.query(Inspection.owner, func.count(Inspection.id))
                      .filter(Inspection.owner.in_(ids), Inspection.at >= _start(now, days)).group_by(Inspection.owner).all())
    batch_all = dict(db.session.query(Batch.owner, func.count(Batch.id)).filter(Batch.owner.in_(ids)).group_by(Batch.owner).all())
    pending = dict(db.session.query(Inspection.owner, func.count(Alert.id)).join(Alert, Alert.record_id == Inspection.id)
                   .filter(Inspection.owner.in_(ids), Alert.state.in_(['pending', 'watch'])).group_by(Inspection.owner).all())
    rows = []
    for a in accounts:
        xs = by.get(a.id, [])
        dates = {x.at.date() for x in xs}
        created = (a.created or now).date()
        rows.append(dict(account=a, last=last_all.get(a.id), today=today in dates, active_days=len(dates),
                         days7=len({d for d in dates if d >= week}),
                         ops=sum(1 for x in xs if x.action not in (VIEW, EXPORT)),
                         views=sum(1 for x in xs if x.action == VIEW), events=len(xs),
                         detections=det_all.get(a.id, 0), detections_30=det_recent.get(a.id, 0),
                         batches=batch_all.get(a.id, 0), pending=pending.get(a.id, 0),
                         age=max(0, (today - created).days)))
    return rows


def summary(now=None):
    now = now or datetime.now()
    rows = activity_rows(now=now)
    ids = [r['account'].id for r in rows]
    out = dict(users=len(rows), new_today=0, new_7=0, active_today=0, active_7=0, active_30=0, rate=0,
               detections=0, detections_7=0, targets=0, sick=0, alerts=0, pending=0, batches=0, open_batches=0)
    if not ids: return out
    today = now.date()
    out.update(new_today=sum((r['account'].created or now).date() == today for r in rows),
               new_7=sum((r['account'].created or now).date() >= today - timedelta(days=6) for r in rows),
               active_today=sum(r['today'] for r in rows), active_7=sum(r['days7'] > 0 for r in rows),
               active_30=sum(r['active_days'] > 0 for r in rows))
    out['rate'] = round(100 * out['active_7'] / out['users']) if out['users'] else 0
    count, targets, sick = db.session.query(func.count(Inspection.id), func.coalesce(func.sum(Inspection.total), 0),
                                            func.coalesce(func.sum(Inspection.sick), 0)).filter(Inspection.owner.in_(ids)).one()
    out.update(detections=count, targets=int(targets), sick=int(sick),
               detections_7=Inspection.query.filter(Inspection.owner.in_(ids), Inspection.at >= now - timedelta(days=7)).count(),
               alerts=Alert.query.join(Inspection, Alert.record_id == Inspection.id).filter(Inspection.owner.in_(ids)).count(),
               pending=Alert.query.join(Inspection, Alert.record_id == Inspection.id)
               .filter(Inspection.owner.in_(ids), Alert.state.in_(['pending', 'watch'])).count(),
               batches=Batch.query.filter(Batch.owner.in_(ids)).count(),
               open_batches=Batch.query.filter(Batch.owner.in_(ids), Batch.ended.is_(None)).count())
    return out


def series(days=14, now=None, owner=None):
    now = now or datetime.now()
    today = now.date()
    dates = [today - timedelta(days=days - 1 - i) for i in range(days)]
    index = {d: i for i, d in enumerate(dates)}
    start = datetime.combine(dates[0], time.min)
    accounts = user_accounts()
    ids = [a.id for a in accounts]
    active = defaultdict(set)
    events, ops, detections, sick = [0] * days, [0] * days, [0] * days, [0] * days
    if ids:
        q = db.session.query(Audit).filter(Audit.owner.in_(ids), Audit.at >= start)
        if owner is not None: q = q.filter(Audit.owner == owner)
        for x in q:
            if not x.at: continue
            i = index.get(x.at.date())
            if i is None: continue
            active[x.at.date()].add(x.owner)
            events[i] += 1
            if x.action not in (VIEW, EXPORT): ops[i] += 1
        q = db.session.query(Inspection).filter(Inspection.owner.in_(ids), Inspection.at >= start)
        if owner is not None: q = q.filter(Inspection.owner == owner)
        for x in q:
            i = index.get(x.at.date())
            if i is None: continue
            detections[i] += 1
            sick[i] += x.sick
    new = [0] * days
    for a in accounts:
        if a.created and a.created.date() in index and (owner is None or a.id == owner):
            new[index[a.created.date()]] += 1
    return dict(labels=[d.strftime('%m/%d') for d in dates], active=[len(active[d]) for d in dates], new=new,
                events=events, ops=ops, detections=detections, sick=sick)


def recent_actions(limit=12, owner=None):
    q = db.session.query(Audit, Account).join(Account, Audit.owner == Account.id).filter(Account.platform.is_(False))
    if owner is not None: q = q.filter(Audit.owner == owner)
    return q.order_by(Audit.at.desc(), Audit.id.desc()).limit(limit).all()


def top_actions(days=30, now=None, limit=8):
    now = now or datetime.now()
    return (db.session.query(Audit.action, func.count(Audit.id)).join(Account, Audit.owner == Account.id)
            .filter(Account.platform.is_(False), Audit.at >= now - timedelta(days=days))
            .group_by(Audit.action).order_by(func.count(Audit.id).desc()).limit(limit).all())


def data_overview(days=14, now=None):
    now = now or datetime.now()
    accounts = user_accounts()
    ids = [a.id for a in accounts]
    out = dict(inspections=0, targets=0, sick=0, alerts=0, pending=0, batches=0, open_batches=0,
               weighings=0, devices=0, readings=0, kinds={}, rows=[], recent=[], series=series(days, now))
    if not ids: return out
    count, targets, sick = db.session.query(func.count(Inspection.id), func.coalesce(func.sum(Inspection.total), 0),
                                            func.coalesce(func.sum(Inspection.sick), 0)).filter(Inspection.owner.in_(ids)).one()
    out.update(inspections=count, targets=int(targets), sick=int(sick),
               alerts=Alert.query.join(Inspection, Alert.record_id == Inspection.id).filter(Inspection.owner.in_(ids)).count(),
               pending=Alert.query.join(Inspection, Alert.record_id == Inspection.id)
               .filter(Inspection.owner.in_(ids), Alert.state.in_(['pending', 'watch'])).count(),
               batches=Batch.query.filter(Batch.owner.in_(ids)).count(),
               open_batches=Batch.query.filter(Batch.owner.in_(ids), Batch.ended.is_(None)).count(),
               weighings=Weighing.query.join(Batch, Weighing.batch_id == Batch.id).filter(Batch.owner.in_(ids)).count(),
               devices=Device.query.filter(Device.owner.in_(ids)).count(),
               readings=Reading.query.join(Device, Reading.device_id == Device.id).filter(Device.owner.in_(ids)).count(),
               kinds=dict(db.session.query(Inspection.kind, func.count(Inspection.id)).filter(Inspection.owner.in_(ids)).group_by(Inspection.kind).all()))
    stats = {o: (c, int(t), int(s)) for o, c, t, s in db.session.query(
        Inspection.owner, func.count(Inspection.id), func.coalesce(func.sum(Inspection.total), 0),
        func.coalesce(func.sum(Inspection.sick), 0)).filter(Inspection.owner.in_(ids)).group_by(Inspection.owner).all()}
    alerts_by = dict(db.session.query(Inspection.owner, func.count(Alert.id)).join(Alert, Alert.record_id == Inspection.id)
                     .filter(Inspection.owner.in_(ids)).group_by(Inspection.owner).all())
    for r in activity_rows(accounts, now=now):
        c, t, s = stats.get(r['account'].id, (0, 0, 0))
        r.update(detections=c, targets=t, sick=s, rate=round(100 * (t - s) / t, 1) if t else None,
                 alerts=alerts_by.get(r['account'].id, 0))
        out['rows'].append(r)
    out['recent'] = (db.session.query(Inspection, Account).join(Account, Inspection.owner == Account.id)
                     .filter(Account.platform.is_(False)).order_by(Inspection.at.desc(), Inspection.id.desc()).limit(8).all())
    return out


# ---------------------------------------------------------------- 平台提醒的定向推送与已读

def _is_active(account, now, days=30):
    return db.session.query(Audit.id).filter(Audit.owner == account.id, Audit.at >= now - timedelta(days=days)).first() is not None


def notice_visible(n, account, now=None):
    now = now or datetime.now()
    audience = getattr(n, 'audience', 'all') or 'all'
    if audience == 'all': return True
    if audience == 'demo': return bool(account.demo)
    if audience == 'user': return n.user_id == account.id
    if audience == 'new': return account.created is not None and (now - account.created).days <= 7
    if audience == 'sleeping': return not _is_active(account, now, 30)
    return True


def notices_for(account, limit=None, now=None):
    rows = Notice.query.filter_by(active=True).order_by(Notice.pinned.desc(), Notice.created.desc()).all()
    rows = [n for n in rows if notice_visible(n, account, now)]
    return rows[:limit] if limit else rows


def notice_code(n):
    stamp = int(n.updated.timestamp()) if n.updated else 0
    return f'notice-{n.id}-{stamp}'


def notice_recipients(n, accounts=None, now=None):
    accounts = accounts if accounts is not None else user_accounts()
    return sum(1 for a in accounts if notice_visible(n, a, now))


def notice_read_count(n):
    return db.session.query(func.count(Acknowledgement.id)).filter(Acknowledgement.code == notice_code(n)).scalar() or 0


# ---------------------------------------------------------------- 留存与生命周期

def _rate(dates, created, days):
    return any(1 <= (d - created).days <= days for d in dates)


def retention(now=None, weeks=8):
    now = now or datetime.now()
    today = now.date()
    accounts = user_accounts()
    dates = defaultdict(set)
    for owner, at in db.session.query(Audit.owner, Audit.at).filter(Audit.owner.in_([a.id for a in accounts])).all() if accounts else []:
        if at: dates[owner].add(at.date())
    def monday(d): return d - timedelta(days=d.weekday())
    this_week = monday(today)
    cohorts = []
    for i in range(weeks - 1, -1, -1):
        start = this_week - timedelta(weeks=i); end = start + timedelta(days=6)
        members = [a for a in accounts if a.created and start <= a.created.date() <= end]
        if not members: continue
        cells = []
        for w in range(5):
            ws, we = start + timedelta(weeks=w), start + timedelta(weeks=w, days=6)
            if ws > today: cells.append(None); continue
            active = sum(1 for a in members if any(ws <= d <= we and d >= a.created.date() for d in dates.get(a.id, ())))
            cells.append(round(100 * active / len(members)))
        cohorts.append(dict(start=start, end=end, size=len(members), cells=cells))
    rates = []
    for label, days in [('次日留存', 1), ('7 日留存', 7), ('30 日留存', 30)]:
        eligible = [a for a in accounts if a.created and (today - a.created.date()).days >= days]
        active = sum(1 for a in eligible if (_rate(dates.get(a.id, ()), a.created.date(), 1) if days == 1 else _rate(dates.get(a.id, ()), a.created.date(), days)))
        rates.append(dict(label=label, active=active, total=len(eligible), rate=round(100 * active / len(eligible)) if eligible else None))
    # 新用户行为漏斗：注册 → 7 日内浏览页面 → 7 日内阅读养殖手册 → 30 日内提交检测
    audits = Audit.query.filter(Audit.owner.in_([a.id for a in accounts])).all() if accounts else []
    views = defaultdict(set); handbooks = defaultdict(set)
    for x in audits:
        if not x.at: continue
        off = (x.at.date() - next((a.created.date() for a in accounts if a.id == x.owner and a.created), x.at.date())).days
        if 0 <= off <= 7:
            if x.action == VIEW: views[x.owner].add(x.at.date())
            if x.action == VIEW and x.resource == '养殖手册': handbooks[x.owner].add(x.at.date())
    first_det = dict(db.session.query(Inspection.owner, func.min(Inspection.at)).filter(Inspection.owner.in_([a.id for a in accounts])).group_by(Inspection.owner).all()) if accounts else {}
    total = len(accounts)
    funnel = [('注册用户', total)]
    funnel.append(('7 日内浏览页面', sum(1 for a in accounts if views.get(a.id))))
    funnel.append(('7 日内阅读养殖手册', sum(1 for a in accounts if handbooks.get(a.id))))
    funnel.append(('30 日内提交检测', sum(1 for a in accounts if a.id in first_det and a.created and (first_det[a.id].date() - a.created.date()).days <= 30)))
    rows = activity_rows(now=now)
    sleeping = []
    for r in rows:
        if r['active_days'] == 0:
            r['tier'] = tier(r); sleeping.append(r)
    sleeping.sort(key=lambda r: -(r['last'].timestamp() if r['last'] else 0))
    return dict(weeks=weeks, cohorts=cohorts, rates=rates, funnel=[(n, c, round(100 * c / total) if total else 0) for n, c in funnel],
                sleeping=sleeping, total=total)


# ---------------------------------------------------------------- 模型运营监控

def model_ops(now=None, days=14):
    now = now or datetime.now()
    today = now.date()
    accounts = user_accounts()
    ids = [a.id for a in accounts]
    out = dict(inspections=0, targets=0, sick=0, avg_ms=None, reviews=0, fp=0, fn=0, ok=0, unsure=0,
               modes={}, rows=[], recent=[], series=dict(labels=[], counts=[], ms=[], sick=[]))
    if not ids: return out
    inspections = Inspection.query.filter(Inspection.owner.in_(ids)).all()
    c, t, s = db.session.query(func.count(Inspection.id), func.coalesce(func.sum(Inspection.total), 0),
                               func.coalesce(func.sum(Inspection.sick), 0)).filter(Inspection.owner.in_(ids)).one()
    ms = [x.ms for x in inspections if x.ms is not None]
    modes = {}
    for x in inspections:
        key = '单阶段' if x.mode == 'single' else ('两阶段 + ByteTrack' if x.frames else '两阶段')
        modes[key] = modes.get(key, 0) + 1
    reviews = (db.session.query(Review, Inspection, Account).join(Inspection, Review.record_id == Inspection.id)
               .join(Account, Inspection.owner == Account.id).filter(Account.platform.is_(False))
               .order_by(Review.at.desc(), Review.id.desc()).all())
    verdict = {k: 0 for k in REVIEW_VERDICTS}
    per = {}
    for rv, ins, acc in reviews:
        verdict[rv.verdict] = verdict.get(rv.verdict, 0) + 1
        d = per.setdefault(acc.id, dict(count=0, fp=0, fn=0, ok=0, unsure=0))
        d['count'] += 1
        if rv.verdict in d: d[rv.verdict] += 1
    det_by = dict(db.session.query(Inspection.owner, func.count(Inspection.id)).filter(Inspection.owner.in_(ids)).group_by(Inspection.owner).all())
    ms_by = dict(db.session.query(Inspection.owner, func.avg(Inspection.ms)).filter(Inspection.owner.in_(ids), Inspection.ms.isnot(None)).group_by(Inspection.owner).all())
    sick_by = dict(db.session.query(Inspection.owner, func.coalesce(func.sum(Inspection.sick), 0)).filter(Inspection.owner.in_(ids)).group_by(Inspection.owner).all())
    rows = []
    for a in accounts:
        d = per.get(a.id, dict(count=0, fp=0, fn=0, ok=0, unsure=0))
        rows.append(dict(account=a, detections=det_by.get(a.id, 0), avg_ms=round(ms_by[a.id], 1) if ms_by.get(a.id) is not None else None,
                         sick=int(sick_by.get(a.id, 0)), **d))
    rows.sort(key=lambda r: (-r['detections'], -(r['avg_ms'] or 0)))
    labels, counts, avg_ms, sick_series = [], [], [], []
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        ds = [x for x in inspections if x.at and x.at.date() == d]
        labels.append(d.strftime('%m/%d')); counts.append(len(ds)); sick_series.append(sum(x.sick for x in ds))
        m = [x.ms for x in ds if x.ms is not None]
        avg_ms.append(round(sum(m) / len(m), 1) if m else 0)
    out.update(inspections=int(c), targets=int(t), sick=int(s), avg_ms=round(sum(ms) / len(ms), 1) if ms else None,
               reviews=len(reviews), **verdict, modes=modes, rows=rows, recent=reviews[:8],
               series=dict(labels=labels, counts=counts, ms=avg_ms, sick=sick_series))
    return out
