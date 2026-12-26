"""Demo library and one-time portal separation for existing local databases.

Three kinds of accounts:
- admin (platform admin) only uses the operator console;
- ordinary registered accounts use the farm portal (the demo farm is one of them);
- a few lightweight demo farms give the console realistic activity to display.
"""
import json, random
from datetime import datetime, time, timedelta
from config import ROOT
from models import (db, Account, Audit, Batch, Weighing, Event, Notice,
                    Inspection, Device, Member, Policy, FollowUp, capture)

PAGE_LABELS = {'/': '数据总览', '/batches': '养殖批次', '/growth': '生长档案', '/images': '图片检测',
               '/videos': '视频检测', '/health': '综合健康评估', '/records': '历史检测记录',
               '/alerts': '告警处置', '/environment': '环境监测', '/handbook': '养殖手册'}

DEFAULT_NOTICES = [
    ('冬季鸡舍保温别忘通风', 'weather', 'warn', True,
     '强冷空气来袭时，先检查鸡舍门窗、挡风帘和垫料厚度，饮水槽防止结冰；保温的同时，每天中午气温较高时短时通风 10–15 分钟，避免氨气和湿气积聚。雏鸡舍第一周保持 33–35℃，之后每周平稳下降 2–3℃，降温不要过急。'),
    ('雨季球虫与垫料管理提醒', 'disease', 'tip', True,
     '连续阴雨天气垫料容易受潮，球虫和细菌也进入活跃期。每天检查垫料干湿，潮湿结块及时更换；饮水器不要漏水，发现血便、精神沉郁的鸡只立即隔离并请兽医诊断，不要自行加大用药量。'),
    ('平台使用小贴士', 'platform', 'info', False,
     '检测结果仅作外观筛查参考，疑似异常请结合原图与现场观察复核；任何药物都应在兽医指导下按说明书和体重给药，并严格遵守休药期。养殖手册中整理了饲料配比、常见病照护与四季管理要点，欢迎随时查阅。'),
]


def _account(login, name, farm, password, created, platform=False, demo=False):
    a = Account(login=login, name=name, farm=farm, platform=platform, demo=demo, created=created)
    a.set_password(password)
    db.session.add(a)
    db.session.flush()
    return a


def _notices(now):
    if Notice.query.first(): return
    for i, (title, category, level, pinned, body) in enumerate(DEFAULT_NOTICES):
        at = now - timedelta(days=8 - i * 3, hours=i)
        db.session.add(Notice(title=title, body=body, category=category, level=level, pinned=pinned,
                              author='青禾牧场平台', created=at, updated=at))


def _main_demo(now):
    rng = random.Random(142)
    demo = _account('demo', '示范场主', '青禾散养场', 'demo123', now - timedelta(days=45), demo=True)
    areas = []
    for i, (name, breed, zone, n, days) in enumerate([
            ('林下春羽', '三黄鸡', '松林区', 360, 88), ('果园青脚', '青脚麻鸡', '果园区', 245, 71),
            ('河畔乌羽', '乌骨鸡', '溪畔区', 180, 49), ('坡地金羽', '芦花鸡', '南坡区', 300, 163)]):
        b = Batch(owner=demo.id, name=name, breed=breed, zone=zone, entered=now.date() - timedelta(days=days),
                  age=7, size=n, ended=now.date() - timedelta(days=16) if i == 3 else None, demo=True)
        db.session.add(b)
        areas.append(b)
        for j in range(0, days - (16 if i == 3 else 0) + 1, 7):
            weights = [round((105 + j * (14 + i) + .03 * j * j) * rng.uniform(.87, 1.14)) for _ in range(12)]
            b.readings.append(Weighing(day=b.entered + timedelta(days=j), weights=weights,
                                       note=rng.choice(['上午抽样，采食正常', '午后巡栏，活动正常', '晨间称重，记录体重差异']), demo=True))
    items = json.loads((ROOT / 'demo/cases.json').read_text(encoding='utf8'))
    order = [0, 1, 2, len(items) - 1, 3, 4, 6, 5]
    rest = [i for i in range(len(items)) if i not in order]
    rng.shuffle(rest)
    case = 0
    recs = []
    for i, k in enumerate(order + rest):
        obj = items[k].copy()
        name = obj.pop('name')
        video = bool(obj['frames'])
        day = 0 if i < 6 else (1 + (i - 6) // 4 if i < 30 else 7 + (i - 30) * 23 // 50)
        at = now - timedelta(days=day, minutes=5 + (i % 6) * 18 if not day else rng.randint(0, 400))
        b = areas[3 if day >= 19 and i % 3 == 1 else i % 3]
        rec = capture(demo.id, b, '平移测试片段.mp4' if video else name, 'video' if video else 'image',
                      name, 'tracked.mp4' if video else name, obj, at, True)
        recs.append(rec)
        if rec.alert:
            a = rec.alert
            case += 1
            if case in (1, 2, 4): continue
            a.state = 'watch' if case in (3, 5) else ('done' if case % 3 else 'false')
            if a.state == 'watch': a.due = now.date() + timedelta(days=1 if case == 3 else -1)
            for step, (act, note) in enumerate([('排除误报', '回看原图，遮挡导致轮廓不完整，复核后排除。')] if a.state == 'false'
                                               else [('确认异常', '已核对标注位置，记录活动情况并安排复查。')] +
                                               ([('复查结案', '再次巡检，未见持续外观异常。')] if a.state == 'done' else [])):
                a.events.append(Event(action=act, note=note, actor='示范场主', due=a.due,
                                      at=min(now, at + timedelta(minutes=10 + step * 60)), demo=True))
    return demo, areas, recs


def _events(recs, areas, now):
    events = {}
    today = now.date()
    for rec in recs:
        off = (today - rec.at.date()).days
        if 0 <= off < 30:
            events.setdefault(off, []).append(('提交检测', f'巡检 #{rec.id}'))
    for b in areas:
        for w in b.readings:
            off = (today - w.day).days
            if 0 <= off < 30:
                events.setdefault(off, []).append(('更新称重', b.name))
    return events


def _activity(user, now, rng, offsets, events=None):
    """Write demo-only behavior history (login, page views and real demo operations)."""
    today = now.date()
    for off in sorted(offsets):
        day = today - timedelta(days=off)
        if off == 0:
            t = max(datetime.combine(day, time(0, 0)) + timedelta(seconds=1), now - timedelta(minutes=rng.randint(40, 110)))
        else:
            t = datetime.combine(day, time(8, 10)) + timedelta(minutes=rng.randint(0, 90))

        def add(action, resource, gap=None):
            nonlocal t
            if t > now - timedelta(seconds=3): t = now - timedelta(seconds=3)
            db.session.add(Audit(owner=user.id, actor=user.login, at=t, action=action, resource=resource))
            t += timedelta(minutes=gap if gap is not None else rng.randint(1, 7), seconds=rng.randint(2, 50))

        add('登录', '/login', 2)
        for page in rng.sample(list(PAGE_LABELS), rng.randint(2, 4)):
            add('浏览页面', PAGE_LABELS[page])
        for action, resource in (events or {}).get(off, []):
            add(action, resource, 3)
        if rng.random() < .75: add('退出登录', '/logout', 0)


def _demo_history(demo, now, rng, events):
    """Backfill activity for days without records so the console trends are readable."""
    existing = {x.at.date() for x in Audit.query.filter_by(owner=demo.id).all() if x.at}
    wanted = {off for off in range(30) if off in range(0, 9) or rng.random() < .55}
    wanted.add(0)
    offsets = [off for off in wanted if now.date() - timedelta(days=off) not in existing]
    _activity(demo, now, rng, offsets, events)


PEERS = [
    dict(login='linye', name='林野', farm='林野散养合作社', days=24,
         batches=[('坡地麻鸡', '青脚麻鸡', '北坡区', 160, 60), ('林间乌鸡', '乌骨鸡', '林西区', 120, 35)],
         cases=[0, 8, 1, 10, 3, 2], case_days=[20, 17, 13, 9, 5, 1],
         active=[0, 1, 2, 4, 5, 7, 8, 10, 12, 13, 15, 17, 18, 20, 22, 23]),
    dict(login='qingyuan', name='清源', farm='清源林下养殖场', days=13,
         batches=[('果园林鸡', '三黄鸡', '果园区', 220, 48)],
         cases=[4, 5, 9], case_days=[11, 6, 2], active=[0, 1, 3, 4, 6, 7, 9, 10, 11, 12]),
    dict(login='nanshan', name='南山', farm='南山坡地鸡舍', days=4,
         batches=[('新栏雏鸡', '三黄鸡', '东坡区', 300, 21)],
         cases=[6, 7], case_days=[3, 0], active=[0, 1, 2, 3]),
]


def _peer_demos(now):
    rng = random.Random(27)
    items = json.loads((ROOT / 'demo/cases.json').read_text(encoding='utf8'))
    for p in PEERS:
        u = _account(p['login'], p['name'], p['farm'], 'demo123', now - timedelta(days=p['days']), demo=True)
        areas = []
        for bname, breed, zone, size, age in p['batches']:
            b = Batch(owner=u.id, name=bname, breed=breed, zone=zone, entered=now.date() - timedelta(days=age),
                      age=7, size=size, demo=True)
            db.session.add(b)
            areas.append(b)
            for j in range(0, age + 1, 7):
                weights = [round((105 + j * (15 + len(areas)) + .03 * j * j) * rng.uniform(.88, 1.13)) for _ in range(12)]
                b.readings.append(Weighing(day=b.entered + timedelta(days=j), weights=weights, note='日常抽样称重', demo=True))
        recs = []
        for k, idx in enumerate(p['cases']):
            obj = items[idx].copy()
            name = obj.pop('name')
            at = now - timedelta(days=p['case_days'][k], minutes=rng.randint(30, 240))
            rec = capture(u.id, areas[k % len(areas)], name, 'image', name, name, obj, at, True)
            if rec.alert and k % 2 == 0:
                rec.alert.state = 'watch'
                rec.alert.events.append(Event(action='确认异常', note='已核对标注，安排复查。', actor=u.name,
                                              at=at + timedelta(minutes=35), demo=True))
            recs.append(rec)
        db.session.flush()
        _activity(u, now, rng, p['active'], _events(recs, areas, now))


def seed():
    if Account.query.first(): return
    now = datetime.now()
    _account('admin', '平台管理员', '青禾牧场平台', 'admin123', now - timedelta(days=60), platform=True)
    demo, areas, recs = _main_demo(now)
    db.session.flush()
    _peer_demos(now)
    _notices(now)
    _demo_history(demo, now, random.Random(31), _events(recs, areas, now))
    db.session.commit()


def ensure_portals():
    """Existing databases: mark admin as the platform console account, move its
    demo farm data to a dedicated demo user account (once)."""
    admin = Account.query.filter_by(login='admin').first()
    now = datetime.now()
    if admin and not admin.platform:
        demo = Account.query.filter_by(login='demo').first()
        if not demo:
            demo = _account('demo', '示范场主', '青禾散养场', 'demo123', now - timedelta(days=45), demo=True)
            for model in (Batch, Inspection, Device):
                model.query.filter_by(owner=admin.id).update({'owner': demo.id})
            Member.query.filter_by(owner=admin.id).update({'owner': demo.id})
            FollowUp.query.filter_by(owner=admin.id).update({'owner': demo.id})
            Audit.query.filter_by(owner=admin.id).update({'owner': demo.id, 'actor': demo.login})
            p = db.session.get(Policy, admin.id)
            if p:
                if db.session.get(Policy, demo.id): db.session.delete(p)
                else: p.id = demo.id
        admin.platform = True
        admin.name = '平台管理员'
        admin.farm = '青禾牧场平台'
        if not admin.created: admin.created = now - timedelta(days=60)
        db.session.commit()
    if admin and not Notice.query.first():
        _notices(now)
        db.session.commit()


def ensure_peers():
    demo = Account.query.filter_by(login='demo').first()
    if not demo or Account.query.filter_by(login='linye').first(): return
    now = datetime.now()
    _peer_demos(now)
    recs = Inspection.query.filter_by(owner=demo.id).all()
    _demo_history(demo, now, random.Random(31), _events(recs, Batch.query.filter_by(owner=demo.id).all(), now))
    db.session.commit()


def _articles_seed():
    from handbook import ARTICLES
    from models import Article
    if Article.query.first(): return
    for i, a in enumerate(ARTICLES):
        db.session.add(Article(slug=a['id'], category=a['cat'], title=a['title'], summary=a['summary'],
                               minutes=a.get('minutes', 4), tags=a.get('tags', []), sections=a.get('sections', []),
                               tip=a.get('tip'), warn=a.get('warn'), refs=[list(r) for r in a.get('refs', [])],
                               sort=i, active=True, views=0, updated=a.get('updated', '')))


def _vaccines_for(batch, owner, now, skip=()):
    from models import VACCINE_PLAN, Vaccine
    for key, age, name, method in VACCINE_PLAN:
        due = batch.entered + timedelta(days=age - batch.age)
        if due > now.date() or (batch.id, key) in skip: continue
        db.session.add(Vaccine(owner=owner, batch_id=batch.id, plan_key=key, vaccine=name, method=method, day=due,
                               batch_no='2026-%03d' % (10 + batch.id), note='按免疫程序完成', actor='示范场主'))


def _demo_ledger(now):
    from models import (Vaccine, Medication, DeathRecord, FeedItem, FeedLog, FarmTask, Feedback, Review)
    demo = Account.query.filter_by(login='demo').first()
    if not demo: return
    rng = random.Random(88)
    today = now.date()
    batches = Batch.query.filter_by(owner=demo.id, demo=True).order_by(Batch.id).all()
    active = [b for b in batches if not b.ended]
    # 免疫记录：第二个批次故意漏掉 60 日龄加强针，用于演示逾期提醒
    for i, b in enumerate(batches):
        _vaccines_for(b, demo.id, now, {(b.id, 'nd-60')} if i == 1 else set())
    if batches:
        b0 = active[0] if active else batches[0]
        b1 = active[1] if len(active) > 1 else b0
        meds = [
            (b0, '恩诺沙星可溶性粉', 'antibiotic', '每升水 0.1 g，按说明兑水', '饮水', 2, 5, 8, '呼吸道可疑，按兽医建议使用；休药期内鸡蛋、鸡肉不得上市'),
            (b1, '益生菌 + 电解多维', 'vitamin', '按说明拌料', '拌料', 1, 7, 0, '转群应激，补充营养与电解质'),
            (batches[1] if len(batches) > 1 else b0, '阿莫西林可溶性粉', 'antibiotic', '每升水 0.2 g', '饮水', 25, 4, 7, '轻微肠炎，疗程已结束且已过休药期'),
        ]
        for b, drug, cat, dose, route, ago, days, wd, note in meds:
            db.session.add(Medication(owner=demo.id, batch_id=b.id, drug=drug, category=cat, dose=dose, route=route,
                                      start_day=today - timedelta(days=ago), days=days, withdrawal_days=wd,
                                      note=note, actor='示范场主'))
    causes = ['弱雏淘汰', '意外死亡', '疾病死亡', '天气应激']
    for b in active:
        for off in range(0, 20, 2):
            d = today - timedelta(days=off)
            if d < b.entered: continue
            deaths, culls = rng.choice([0, 0, 1, 0, 2]), rng.choice([0, 0, 1])
            if b is active[1] and off == 6:
                deaths, culls, cause = 6, 1, '疾病死亡'
            else:
                cause = rng.choice(causes) if deaths else '弱雏淘汰'
            if deaths or culls:
                db.session.add(DeathRecord(owner=demo.id, batch_id=b.id, day=d, deaths=deaths, culls=culls,
                                           cause=cause, note='日常巡栏登记', actor='示范场主'))
    feeds = [('雏鸡育雏料', '1 号破碎料', 180, 3.4, 50), ('生长期配合料', '2 号颗粒料', 420, 3.1, 80), ('玉米（能量料）', '散装', 25, 2.6, 40)]
    demo_feeds = []
    for name, spec, stock, price, warn in feeds:
        f = FeedItem(owner=demo.id, name=name, spec=spec, unit='kg', stock=stock, price=price, warn=warn,
                     note='示范场饲料库存', updated=now - timedelta(hours=2))
        db.session.add(f); demo_feeds.append(f)
    db.session.flush()
    for b in active:
        span = min(120, (today - b.entered).days)
        for off in range(span + 1):
            d = today - timedelta(days=off)
            if d < b.entered: continue
            age_on = (d - b.entered).days + b.age
            item = demo_feeds[0] if age_on < 28 else (demo_feeds[2] if rng.random() < .12 else demo_feeds[1])
            rate = 0.045 + 0.04 * min(1, age_on / 70)
            db.session.add(FeedLog(owner=demo.id, feed_id=item.id, batch_id=b.id, day=d,
                                   qty=round(b.size * rate * rng.uniform(.9, 1.1), 1), kind='use',
                                   note='早晚归巢补饲', actor='示范场主', created=now - timedelta(days=off, hours=3)))
    db.session.add(FeedLog(owner=demo.id, feed_id=demo_feeds[1].id, batch_id=None, day=today - timedelta(days=4), qty=200,
                           kind='in', note='新到货入库', actor='示范场主', created=now - timedelta(days=4, hours=5)))
    tasks = [('检查北坡区围网和遮雨棚', 'inspect', 0, '大风后巡看，有破损及时修补'),
             ('联系兽医回访果园区青脚麻鸡', 'health', 2, '恩诺沙星疗程结束后复诊'),
             ('整理本月抽样称重记录', 'weigh', 5, '核对生长档案里的异常记录')]
    for title, cat, due, note in tasks:
        db.session.add(FarmTask(owner=demo.id, batch_id=None, title=title, category=cat, due_date=today + timedelta(days=due),
                                note=note, actor='示范场主'))
    db.session.add(FarmTask(owner=demo.id, batch_id=batches[0].id if batches else None, title='清洗全部饮水器',
                            category='clean', due_date=today - timedelta(days=1), note='每周例行清洗消毒',
                            done=True, done_at=now - timedelta(days=1, hours=2), actor='示范场主'))
    fb = [('detect', '建议增加检测耗时统计', '视频检测有时比较慢，希望能看到每次识别的耗时。', 'working',
           '感谢建议，已纳入模型运营统计，后续会在检测结果中展示耗时。', 1),
          ('content', '手册里免疫程序能否按地区区分', '不同地区疫病流行不同，建议注明以当地兽医要求为准。', 'pending', None, 0)]
    for cat, title, body, status, reply, ago in fb:
        db.session.add(Feedback(owner=demo.id, actor=demo.login, category=cat, title=title, body=body, status=status,
                                reply=reply, replied_by='平台管理员' if reply else None,
                                replied_at=(now - timedelta(days=ago)) if reply else None,
                                created=now - timedelta(days=ago + 1), updated=now - timedelta(days=ago)))
    recs = Inspection.query.filter_by(owner=demo.id).order_by(Inspection.id).all()
    sick = [r for r in recs if r.sick > 0][:3]
    healthy = [r for r in recs if r.total > 0 and r.sick == 0][:2]
    picks = [(sick[0] if sick else None, 'fp', '原图遮挡导致轮廓不完整，复核后排除。'),
             (sick[1] if len(sick) > 1 else None, 'ok', '标注位置与现场观察一致，确为外观异常。'),
             (sick[2] if len(sick) > 2 else None, 'fn', '同批次后续巡检发现同类异常，已补记漏检位置。'),
             (healthy[0] if healthy else None, 'ok', '健康群整体状态良好，判断一致。'),
             (healthy[1] if len(healthy) > 1 else None, 'unsure', '光线偏暗，建议补拍后再复核。')]
    for i, (rec, verdict, note) in enumerate(picks):
        if rec is None: continue
        at = min(now - timedelta(hours=2 + i * 3), rec.at + timedelta(hours=3 + i))
        db.session.add(Review(record_id=rec.id, at=at, actor='示范场主', verdict=verdict, note=note))
    peers = Account.query.filter(Account.demo.is_(True), Account.platform.is_(False), Account.id != demo.id).all()
    for u in peers:
        pb = Batch.query.filter_by(owner=u.id).order_by(Batch.id).all()
        for b in pb: _vaccines_for(b, u.id, now)
        if pb:
            b = pb[0]
            db.session.add(DeathRecord(owner=u.id, batch_id=b.id, day=today - timedelta(days=2), deaths=1, culls=0,
                                       cause='意外死亡', note='日常登记', actor=u.name))
            db.session.add(FeedItem(owner=u.id, name='全价配合料', spec='颗粒料', unit='kg', stock=96, price=3.2, warn=30,
                                    updated=now - timedelta(hours=3)))
        db.session.add(FarmTask(owner=u.id, batch_id=pb[0].id if pb else None, title='例行巡栏与记录', category='inspect',
                                due_date=today, note='检查采食与饮水', actor=u.name))
        db.session.add(Feedback(owner=u.id, actor=u.login, category='suggest', title='希望增加饲料库存提醒',
                                body='饲料快用完时能提醒一下就好了。', status='resolved',
                                reply='已上线饲料耗料管理模块，支持设置库存预警线。', replied_by='平台管理员',
                                replied_at=now - timedelta(days=2), created=now - timedelta(days=4), updated=now - timedelta(days=2)))
        pr = Inspection.query.filter_by(owner=u.id).first()
        if pr:
            db.session.add(Review(record_id=pr.id, at=min(now, pr.at + timedelta(hours=2)), actor=u.name,
                                  verdict='ok' if pr.sick == 0 else 'fp', note='演示复核记录：结合原图人工确认。'))


def ensure_content():
    """Seed handbook articles and demo ledger data once, for both fresh and upgraded databases."""
    from models import FeedItem
    _articles_seed()
    if not FeedItem.query.first():
        _demo_ledger(datetime.now())
    db.session.commit()
