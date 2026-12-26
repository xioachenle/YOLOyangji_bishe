"""养殖台账：免疫用药（含休药期）、死淘存栏、饲料耗料、任务日程与意见反馈。"""
from datetime import date, datetime, timedelta
from flask import Blueprint, g, request, abort, flash, redirect, render_template as view
from flask_login import login_required, current_user
from sqlalchemy import or_
from models import (db, Batch, Weighing, Vaccine, Medication, DeathRecord, FeedItem, FeedLog, FarmTask,
                    Feedback, VACCINE_PLAN, MED_KINDS, TASK_CATEGORIES, DEATH_CAUSES, FEEDBACK_KINDS, FEEDBACK_STATUS)
from routes import owned, get, batches, field, day, number

ledger = Blueprint('ledger', __name__)


@ledger.before_request
@login_required
def auth(): pass


def _float(key, low, high, default=0.0, label='数值'):
    v = request.form.get(key, '').strip()
    if v == '':
        return default
    try:
        n = float(v)
    except ValueError:
        raise ValueError(label + '格式无效')
    if not (n == n and low <= n <= high): raise ValueError(label + '超出允许范围')
    return n


def selected_batch():
    areas = batches()
    b = get(Batch, request.args['batch']) if request.args.get('batch') else next(iter(areas), None)
    return areas, b


def vaccine_plan(batch, today=None):
    today = today or date.today()
    done = {v.plan_key: v for v in Vaccine.query.filter_by(batch_id=batch.id).all() if v.plan_key}
    rows = []
    for key, age, name, method in VACCINE_PLAN:
        due = batch.entered + timedelta(days=age - batch.age)
        rec = done.get(key)
        if rec: state, label = 'done', '已接种'
        elif due < today: state, label = 'overdue', '已逾期'
        elif due <= today + timedelta(days=7): state, label = 'due', '7 天内到期'
        else: state, label = 'upcoming', '待接种'
        rows.append(dict(key=key, age=age, name=name, method=method, due=due, rec=rec, state=state, label=label))
    return rows


def med_state(m, today=None):
    today = today or date.today()
    if today <= m.end_day: return ('用药中', 'blue')
    if m.withdrawal_days and today <= m.withdraw_until:
        left = (m.withdraw_until - today).days
        return (f'休药期 · 剩 {left} 天', 'gold')
    return ('已结束', 'gray')


def stock_info(batch):
    recs = DeathRecord.query.filter_by(batch_id=batch.id).all()
    deaths, culls = sum(r.deaths for r in recs), sum(r.culls for r in recs)
    current = max(0, batch.size - deaths - culls)
    rate = round(100 * current / batch.size, 1) if batch.size else None
    return dict(deaths=deaths, culls=culls, current=current, rate=rate, records=recs)


def feed_summary(batch):
    uses = FeedLog.query.filter(FeedLog.owner == g.owner, FeedLog.batch_id == batch.id, FeedLog.kind == 'use').all()
    total_kg = sum(x.qty for x in uses)
    today = date.today()
    recent = [x for x in uses if x.day >= today - timedelta(days=29)]
    current = stock_info(batch)['current']
    avg_first = batch.readings[0].avg if batch.readings else None
    avg_last = batch.readings[-1].avg if batch.readings else None
    gain_kg = (avg_last - avg_first) / 1000 * current if avg_first is not None and avg_last is not None else None
    fcr = round(total_kg / gain_kg, 2) if gain_kg and gain_kg > 0 else None
    days = max(1, (today - min(x.day for x in uses)).days + 1) if uses else 0
    return dict(total=round(total_kg, 1), recent=round(sum(x.qty for x in recent), 1),
                daily=round(sum(x.qty for x in recent) / 30, 1) if recent else 0,
                avg_daily=round(total_kg / days, 1) if uses else 0,
                gain=round(gain_kg, 1) if gain_kg is not None else None, fcr=fcr, current=current,
                avg_first=avg_first, avg_last=avg_last,
                first=min((x.day for x in uses), default=None), uses=uses)


def auto_tasks(today=None):
    today = today or date.today()
    out = []
    for b in batches():
        if b.ended: continue
        for row in vaccine_plan(b, today):
            if row['state'] in ('overdue', 'due'):
                out.append(dict(kind='vaccine', title=f"{b.name} · {row['age']} 日龄 {row['name']}",
                                detail=row['method'] + ' · ' + row['label'], due=row['due'], overdue=row['state'] == 'overdue',
                                url=f'/meds?batch={b.id}'))
        for m in Medication.query.filter_by(owner=g.owner, batch_id=b.id).all():
            if m.withdrawal_days and m.start_day <= today <= m.withdraw_until:
                left = (m.withdraw_until - today).days
                if left <= 7 or today <= m.end_day:
                    out.append(dict(kind='withdraw', title=f"{b.name} · {m.drug} 休药期至 {m.withdraw_until:%m-%d}" + (f'（剩 {left} 天）' if left > 0 else ''),
                                    detail='休药期内鸡蛋、鸡肉不得上市', due=m.withdraw_until, overdue=False, url=f'/meds?batch={b.id}'))
        last = b.readings[-1].day if b.readings else None
        ref = last or b.entered
        due = ref + timedelta(days=7)
        if today >= due:
            out.append(dict(kind='weigh', title=f"{b.name} · 抽样称重", detail=('超过 7 天未称重' if last else '还没有称重记录'),
                            due=due, overdue=today > due, url=f'/growth?batch={b.id}'))
    out.sort(key=lambda x: (not x['overdue'], x['due']))
    return out


def home_tasks(limit=3):
    today = date.today()
    auto = auto_tasks(today)
    manual = FarmTask.query.filter_by(owner=g.owner, done=False).order_by(FarmTask.due_date, FarmTask.id).all()
    items = []
    for a in auto:
        items.append(dict(title=a['title'], due=a['due'], url=a['url'], overdue=a['overdue'], auto=True))
    for t in manual:
        items.append(dict(title=t.title, due=t.due_date, url='/tasks', overdue=t.due_date < today, auto=False))
    items.sort(key=lambda x: (not x['overdue'], x['due']))
    return dict(total=len(items), overdue=sum(x['overdue'] for x in items), auto=len(auto), manual=len(manual), rows=items[:limit])


def ledger_signals():
    """供智能异常预警合并的台账提醒：死淘突增、休药期、免疫逾期、饲料低库存、任务逾期。"""
    today = date.today()
    for b in batches():
        if b.ended: continue
        for r in DeathRecord.query.filter(DeathRecord.owner == g.owner, DeathRecord.batch_id == b.id,
                                          DeathRecord.day >= today - timedelta(days=2)).all():
            n = r.deaths + r.culls
            if n and n >= max(3, (b.size + 99) // 100):
                yield (f'dr{r.id}', 2, '死淘数量偏高', f'{b.name} · {r.day} 死淘 {n} 只（占入栏 {round(100 * n / b.size, 1)}%）', f'/deaths?batch={b.id}')
        for m in Medication.query.filter_by(owner=g.owner, batch_id=b.id).all():
            if m.withdrawal_days and m.start_day <= today <= m.withdraw_until:
                left = (m.withdraw_until - today).days
                yield (f'wd{m.id}-{today}', 2 if left <= 3 else 1, '休药期提醒',
                       f'{b.name} · {m.drug} · 休药期至 {m.withdraw_until}（剩 {left} 天），期内产品不得上市', f'/meds?batch={b.id}')
        over = [r for r in vaccine_plan(b, today) if r['state'] == 'overdue']
        if over:
            yield (f'vac{b.id}-' + ','.join(r['key'] for r in over), 2, '免疫计划逾期',
                   f"{b.name} · {'、'.join(str(r['age']) + ' 日龄 ' + r['name'] for r in over)} 尚未接种", f'/meds?batch={b.id}')
    for f in FeedItem.query.filter_by(owner=g.owner).all():
        if f.warn and f.stock <= f.warn:
            yield (f'fd{f.id}-{round(f.stock, 2)}', 1, '饲料库存偏低', f'{f.name} · 剩余 {f.stock:g} {f.unit}（预警线 {f.warn:g}）', '/feed')
    for t in FarmTask.query.filter_by(owner=g.owner, done=False).all():
        if t.due_date < today:
            yield (f'tk{t.id}-{t.due_date}', 1, '任务已逾期', f'{t.title} · 计划 {t.due_date}', '/tasks')


# ---------------------------------------------------------------- 免疫用药

@ledger.get('/meds')
def meds():
    areas, b = selected_batch()
    plan = vaccine_plan(b) if b else []
    records = Medication.query.filter_by(owner=g.owner, batch_id=b.id).order_by(Medication.start_day.desc(), Medication.id.desc()).all() if b else []
    vaccines = Vaccine.query.filter_by(owner=g.owner, batch_id=b.id).order_by(Vaccine.day.desc(), Vaccine.id.desc()).all() if b else []
    extras = [v for v in vaccines if not v.plan_key]
    rows = [(m, med_state(m)) for m in records]
    return view('meds.html', title='免疫用药档案', areas=areas, b=b, plan=plan, rows=rows, vaccines=vaccines,
                extras=extras, med_kinds=MED_KINDS)


@ledger.post('/meds/medication')
def add_medication():
    b = get(Batch, field('batch'))
    start = day(field('start_day'))
    if start > date.today() or start < b.entered: raise ValueError('开始日期须在本批次养殖期内且不晚于今天')
    if field('category') not in MED_KINDS: raise ValueError('请选择用药类别')
    m = Medication(owner=g.owner, batch_id=b.id, drug=field('drug', 80), category=field('category'),
                   dose=field('dose', 80, True), route=field('route', 24, True), start_day=start,
                   days=number('days', 1, 60), withdrawal_days=number('withdrawal_days', 0, 120),
                   note=field('note', 300, True), actor=current_user.name)
    db.session.add(m)
    db.session.commit()
    flash('已记录用药，休药期已自动计算')
    return redirect('/meds?batch=' + str(b.id))


@ledger.post('/meds/medication/<int:key>/delete')
def delete_medication(key):
    m = owned(Medication).filter_by(id=key).first_or_404()
    batch = m.batch_id
    db.session.delete(m)
    db.session.commit()
    flash('已删除用药记录')
    return redirect('/meds?batch=' + str(batch))


@ledger.post('/meds/vaccine')
def add_vaccine():
    b = get(Batch, field('batch'))
    when = day(field('day'))
    if when > date.today() or when < b.entered: raise ValueError('接种日期须在本批次养殖期内且不晚于今天')
    key = request.form.get('plan_key', '').strip()
    if key:
        row = next((r for r in VACCINE_PLAN if r[0] == key), None)
        if not row: raise ValueError('免疫计划条目无效')
        exists = Vaccine.query.filter_by(batch_id=b.id, plan_key=key).first()
        if exists: raise ValueError('该计划条目已标记为已接种')
        v = Vaccine(owner=g.owner, batch_id=b.id, plan_key=key, vaccine=row[2], method=row[3], day=when,
                    batch_no=field('batch_no', 60, True), note=field('note', 300, True), actor=current_user.name)
    else:
        v = Vaccine(owner=g.owner, batch_id=b.id, vaccine=field('vaccine', 80), method=field('method', 24, True),
                    day=when, batch_no=field('batch_no', 60, True), note=field('note', 300, True), actor=current_user.name)
    db.session.add(v)
    db.session.commit()
    flash('已记录免疫接种')
    return redirect('/meds?batch=' + str(b.id))


@ledger.post('/meds/vaccine/<int:key>/delete')
def delete_vaccine(key):
    v = owned(Vaccine).filter_by(id=key).first_or_404()
    batch = v.batch_id
    db.session.delete(v)
    db.session.commit()
    flash('已删除免疫记录')
    return redirect('/meds?batch=' + str(batch))


# ---------------------------------------------------------------- 死淘存栏

@ledger.get('/deaths')
def deaths():
    areas, b = selected_batch()
    info = stock_info(b) if b else None
    records = sorted(info['records'], key=lambda r: r.day, reverse=True) if info else []
    chart = None
    if b:
        days = [date.today() - timedelta(days=13 - i) for i in range(14)]
        by = {r.day: r for r in records}
        chart = {'labels': [d.strftime('%m/%d') for d in days], 'bars': True,
                 'series': {'死亡': [by[d].deaths if d in by else 0 for d in days],
                            '淘汰': [by[d].culls if d in by else 0 for d in days]}}
    return view('deaths.html', title='死淘存栏日报', areas=areas, b=b, info=info, rows=records,
                plot=chart, causes=DEATH_CAUSES)


@ledger.post('/deaths')
def add_death():
    b = get(Batch, field('batch'))
    d = day(field('day'))
    if d < b.entered or d > min(b.ended or date.today(), date.today()): raise ValueError('日期须在本批次养殖期内且不晚于今天')
    deaths, culls = number('deaths', 0, 1000000), number('culls', 0, 1000000)
    if deaths + culls <= 0: raise ValueError('死亡和淘汰数量不能同时为 0')
    if DeathRecord.query.filter_by(batch_id=b.id, day=d).first():
        raise ValueError('该批次当天已有死淘记录，请先删除原记录再重新登记')
    info = stock_info(b)
    if deaths + culls > info['current']: raise ValueError(f"死淘数量超过当前存栏 {info['current']} 只")
    cause = request.form.get('cause', '').strip()[:60] or ('弱雏淘汰' if not deaths else '其他')
    r = DeathRecord(owner=g.owner, batch_id=b.id, day=d, deaths=deaths, culls=culls, cause=cause,
                    note=field('note', 300, True), actor=current_user.name)
    db.session.add(r)
    db.session.commit()
    flash('已登记当日死淘，存栏已更新')
    return redirect('/deaths?batch=' + str(b.id))


@ledger.post('/deaths/<int:key>/delete')
def delete_death(key):
    r = owned(DeathRecord).filter_by(id=key).first_or_404()
    batch = r.batch_id
    db.session.delete(r)
    db.session.commit()
    flash('已删除死淘记录')
    return redirect('/deaths?batch=' + str(batch))


# ---------------------------------------------------------------- 饲料耗料

@ledger.get('/feed')
def feed():
    areas, b = selected_batch()
    items = FeedItem.query.filter_by(owner=g.owner).order_by(FeedItem.id).all()
    logs = FeedLog.query.filter_by(owner=g.owner)
    if b: logs = logs.filter(or_(FeedLog.batch_id == b.id, FeedLog.batch_id.is_(None)))
    logs = logs.order_by(FeedLog.day.desc(), FeedLog.id.desc()).limit(30).all()
    summary = feed_summary(b) if b else None
    chart = None
    if b:
        days = [date.today() - timedelta(days=13 - i) for i in range(14)]
        by = {}
        for x in summary['uses']:
            by[x.day] = by.get(x.day, 0) + x.qty
        chart = {'labels': [d.strftime('%m/%d') for d in days], 'bars': True,
                 'series': {'耗料 kg': [round(by.get(d, 0), 1) for d in days]}}
    stock_total = round(sum(f.stock for f in items), 1)
    value_total = round(sum(f.stock * (f.price or 0) for f in items), 1)
    feeds = {f.id: f for f in items}
    edit = owned(FeedItem).filter_by(id=request.args['edit']).first_or_404() if request.args.get('edit') else None
    return view('feed.html', title='饲料耗料管理', areas=areas, b=b, items=items, logs=logs, summary=summary,
                plot=chart, stock_total=stock_total, value_total=value_total, feeds=feeds, edit=edit)


@ledger.post('/feed/item')
def save_feed():
    key = request.form.get('id', '').strip()
    name = field('name', 50)
    spec = field('spec', 30, True)
    unit = field('unit', 10) if request.form.get('unit') else 'kg'
    price = _float('price', 0, 100000, 0, '单价')
    warn = _float('warn', 0, 10000000, 0, '库存预警线')
    if key:
        f = owned(FeedItem).filter_by(id=int(key)).first_or_404()
        f.name, f.spec, f.unit, f.price, f.warn = name, spec, unit, price, warn
        f.updated = datetime.now()
        msg = '饲料信息已更新'
    else:
        stock = _float('stock', 0, 10000000, 0, '初始库存')
        f = FeedItem(owner=g.owner, name=name, spec=spec, unit=unit, stock=stock, price=price, warn=warn,
                     note=field('note', 200, True), updated=datetime.now())
        db.session.add(f)
        msg = '已新增饲料'
    db.session.commit()
    flash(msg)
    return redirect('/feed')


@ledger.post('/feed/log')
def add_feed_log():
    f = get(FeedItem, field('feed'))
    kind = field('kind')
    if kind not in ('in', 'use'): abort(400)
    qty = _float('qty', 0.01, 1000000, 0, '数量')
    day_ = day(field('day'))
    if day_ > date.today(): raise ValueError('日期不能晚于今天')
    b = get(Batch, field('batch')) if request.form.get('batch') else None
    if kind == 'use' and f.stock < qty:
        raise ValueError(f'库存不足：{f.name} 当前剩余 {f.stock:g} {f.unit}')
    f.stock = round(f.stock + qty if kind == 'in' else f.stock - qty, 2)
    f.updated = datetime.now()
    db.session.add(FeedLog(owner=g.owner, feed_id=f.id, batch_id=b.id if b else None, day=day_, qty=qty, kind=kind,
                           note=field('note', 200, True), actor=current_user.name))
    db.session.commit()
    flash(('已入库 ' if kind == 'in' else '已登记耗料 ') + f'{qty:g} {f.unit}')
    return redirect('/feed' + ('?batch=' + str(b.id) if b else ''))


@ledger.post('/feed/log/<int:key>/delete')
def delete_feed_log(key):
    x = owned(FeedLog).filter_by(id=key).first_or_404()
    f = db.session.get(FeedItem, x.feed_id)
    if x.kind == 'in':
        if f.stock < x.qty: raise ValueError('当前库存不足以冲销这笔入库记录')
        f.stock = round(f.stock - x.qty, 2)
    else:
        f.stock = round(f.stock + x.qty, 2)
    f.updated = datetime.now()
    db.session.delete(x)
    db.session.commit()
    flash('已删除流水并回补库存')
    return redirect('/feed')


@ledger.post('/feed/item/<int:key>/delete')
def delete_feed(key):
    f = owned(FeedItem).filter_by(id=key).first_or_404()
    if FeedLog.query.filter_by(feed_id=f.id).first():
        raise ValueError('该饲料已有出入库流水，不能删除；可将库存预警线设为 0')
    db.session.delete(f)
    db.session.commit()
    flash('已删除饲料')
    return redirect('/feed')


# ---------------------------------------------------------------- 任务日程

@ledger.get('/tasks')
def tasks():
    today = date.today()
    auto = auto_tasks(today)
    pending = FarmTask.query.filter_by(owner=g.owner, done=False).order_by(FarmTask.due_date, FarmTask.id).all()
    done = FarmTask.query.filter_by(owner=g.owner, done=True).order_by(FarmTask.done_at.desc(), FarmTask.id.desc()).limit(15).all()
    return view('tasks.html', title='养殖任务日程', auto=auto, pending=pending, done=done, today=today,
                areas=batches(), categories=TASK_CATEGORIES)


@ledger.post('/tasks')
def add_task():
    b = get(Batch, field('batch')) if request.form.get('batch') else None
    cat = request.form.get('category', 'other')
    if cat not in TASK_CATEGORIES: raise ValueError('请选择任务分类')
    t = FarmTask(owner=g.owner, batch_id=b.id if b else None, title=field('title', 80), category=cat,
                 due_date=day(field('due_date')), note=field('note', 300, True), actor=current_user.name)
    db.session.add(t)
    db.session.commit()
    flash('已添加任务')
    return redirect('/tasks')


@ledger.post('/tasks/<int:key>/toggle')
def toggle_task(key):
    t = owned(FarmTask).filter_by(id=key).first_or_404()
    t.done = not t.done
    t.done_at = datetime.now() if t.done else None
    db.session.commit()
    flash('任务已完成' if t.done else '任务已恢复为待办')
    return redirect('/tasks')


@ledger.post('/tasks/<int:key>/delete')
def delete_task(key):
    t = owned(FarmTask).filter_by(id=key).first_or_404()
    db.session.delete(t)
    db.session.commit()
    flash('已删除任务')
    return redirect('/tasks')


# ---------------------------------------------------------------- 意见反馈

@ledger.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if request.method == 'POST':
        cat = request.form.get('category', 'suggest')
        if cat not in FEEDBACK_KINDS: raise ValueError('请选择反馈类型')
        row = Feedback(owner=g.owner, actor=current_user.login, category=cat, title=field('title', 80),
                       body=field('body', 1000), contact=field('contact', 60, True))
        db.session.add(row)
        db.session.commit()
        flash('反馈已提交，平台管理员回复后会显示在本页')
        return redirect('/feedback')
    rows = Feedback.query.filter_by(owner=g.owner).order_by(Feedback.created.desc(), Feedback.id.desc()).all()
    return view('feedback.html', title='意见反馈', rows=rows, kinds=FEEDBACK_KINDS, status=FEEDBACK_STATUS)
