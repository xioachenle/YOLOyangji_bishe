"""养殖台账（免疫用药/死淘/饲料/任务/反馈）与管理端（手册/反馈/留存/模型运营/精准推送）测试。"""
import io
import unittest
from datetime import date, timedelta
from test_system import TMP, create_app
from config import DATA
from models import (db, Account, Batch, Vaccine, Medication, DeathRecord, FeedItem, FeedLog, FarmTask,
                    Feedback, Article, Notice, Review, Audit)
from openpyxl import load_workbook

PW = 'password8'


class Modules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert str(DATA) == TMP.name
        cls.app = create_app()
        cls.app.config['TESTING'] = True

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context(): db.engine.dispose()

    def post(self, c, path, **fields):
        with c.session_transaction() as s: fields['csrf'] = s['csrf']
        return c.post(path, data=fields)

    def signin(self, name, pw):
        c = self.app.test_client()
        c.get('/login')
        with c.session_transaction() as s: fields = dict(login=name, password=pw, csrf=s['csrf'])
        r = c.post('/login', data=fields, headers={'Accept': 'application/json'})
        c.get('/')
        self.assertTrue(r.json and r.json.get('ok'), (name, r.status_code))
        return c

    def admin(self):
        c = self.app.test_client()
        c.get('/login')
        with c.session_transaction() as s: fields = dict(login='admin', password='admin123', csrf=s['csrf'])
        r = c.post('/login', data=fields, headers={'Accept': 'application/json'})
        self.assertEqual(r.json.get('go'), '/admin')
        c.get('/admin')
        return c

    def register(self, name, farm='测试牧场'):
        c = self.app.test_client()
        c.get('/register')
        with c.session_transaction() as s: fields = dict(login=name, password=PW, farm=farm, csrf=s['csrf'])
        r = c.post('/register', data=fields, headers={'Accept': 'application/json'})
        self.assertTrue(r.json and r.json.get('ok'), (name, r.status_code, r.data[:200]))
        c.get('/')
        return c

    def batch(self, c, name, size=100, days=0, age=7):
        entered = date.today() - timedelta(days=days)
        r = self.post(c, '/batches', name=name, breed='三黄鸡', zone='A区', age=age, size=size, entered=str(entered))
        self.assertEqual(r.status_code, 302)
        with self.app.app_context():
            return Batch.query.filter_by(name=name).one().id

    def test_seed_and_pages(self):
        c = self.signin('demo', 'demo123')
        for path, mark in [('/tasks', '系统自动提醒'), ('/meds', '免疫计划与接种记录'), ('/deaths', '死淘存栏日报'),
                           ('/feed', '饲料耗料管理'), ('/feedback', '意见反馈'), ('/handbook', '养殖手册')]:
            r = c.get(path)
            self.assertEqual(r.status_code, 200, path)
            self.assertIn(mark, r.text, path)
        home = c.get('/').text
        self.assertIn('今日待办', home)
        self.assertIn('hr-task', home)
        with self.app.app_context():
            self.assertGreaterEqual(Article.query.count(), 12)
            self.assertGreaterEqual(Review.query.count(), 3)
            self.assertGreaterEqual(Feedback.query.count(), 1)
            self.assertGreaterEqual(FeedItem.query.count(), 3)
        # 用户端访问管理端新页面
        for path in ('/admin/retention', '/admin/modelops', '/admin/handbook', '/admin/feedback'):
            self.assertEqual(c.get(path).status_code, 403, path)
        # 管理端被引导回管理总览，不能进入台账页
        a = self.admin()
        for path in ('/tasks', '/meds', '/deaths', '/feed', '/feedback'):
            r = a.get(path)
            self.assertEqual(r.status_code, 302, path)
            self.assertEqual(r.headers['Location'], '/admin')

    def test_medication_and_vaccine(self):
        c = self.register('mod_med', '用药牧场')
        bid = self.batch(c, '用药批次')
        today = date.today()
        self.assertEqual(self.post(c, '/meds/medication', batch=bid, drug='恩诺沙星可溶性粉', category='antibiotic',
                                   dose='每升水 0.1 g', route='饮水', start_day=str(today), days=3, withdrawal_days=8).status_code, 302)
        with self.app.app_context():
            m = Medication.query.filter_by(batch_id=bid).one()
            self.assertEqual(m.withdraw_until, today + timedelta(days=10))
            rid = m.id
        self.assertIn('恩诺沙星可溶性粉', c.get('/meds?batch=%d' % bid).text)
        self.assertIn('休药期提醒', c.get('/warnings').text)
        # 其他养殖场不能访问
        other = self.signin('demo', 'demo123')
        self.assertEqual(other.get('/meds?batch=%d' % bid).status_code, 404)
        # 免疫计划条目
        self.assertEqual(self.post(c, '/meds/vaccine', batch=bid, plan_key='nd-ib-7', day=str(today)).status_code, 302)
        self.assertEqual(self.post(c, '/meds/vaccine', batch=bid, plan_key='nd-ib-7', day=str(today)).status_code, 400)
        with self.app.app_context():
            v = Vaccine.query.filter_by(batch_id=bid, plan_key='nd-ib-7').one()
            self.assertEqual(v.vaccine, '新城疫 + 传支（H120）二联弱毒苗')
            vid = v.id
        self.assertIn('已接种', c.get('/meds?batch=%d' % bid).text)
        self.assertEqual(self.post(c, '/meds/vaccine/%d/delete' % vid).status_code, 302)
        self.assertEqual(self.post(c, '/meds/medication/%d/delete' % rid).status_code, 302)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Medication, rid))

    def test_death_stock_and_signal(self):
        c = self.register('mod_death', '死淘牧场')
        bid = self.batch(c, '死淘批次', size=100)
        today = date.today()
        self.assertEqual(self.post(c, '/deaths', batch=bid, day=str(today), deaths=200, culls=0, cause='其他').status_code, 400)
        self.assertEqual(self.post(c, '/deaths', batch=bid, day=str(today), deaths=10, culls=2, cause='疾病死亡').status_code, 302)
        self.assertEqual(self.post(c, '/deaths', batch=bid, day=str(today), deaths=1, culls=0, cause='其他').status_code, 400)
        page = c.get('/deaths?batch=%d' % bid).text
        self.assertIn('88', page)
        self.assertIn('死淘数量偏高', c.get('/warnings').text)
        with self.app.app_context():
            r = DeathRecord.query.filter_by(batch_id=bid).one()
            rid = r.id
        self.assertEqual(self.post(c, '/deaths/%d/delete' % rid).status_code, 302)
        with self.app.app_context():
            self.assertIsNone(db.session.get(DeathRecord, rid))

    def test_feed_stock_and_fcr(self):
        c = self.register('mod_feed', '饲料牧场')
        start = date.today() - timedelta(days=10)
        bid = self.batch(c, '饲料批次', size=100, days=10)
        self.assertEqual(self.post(c, '/growth/%d' % bid, day=str(start), weights='100').status_code, 302)
        self.assertEqual(self.post(c, '/growth/%d' % bid, day=str(date.today()), weights='200').status_code, 302)
        self.assertEqual(self.post(c, '/feed/item', name='测试配合料', spec='2 号', unit='kg', stock=100, price=3.2, warn=20).status_code, 302)
        with self.app.app_context(): fid = FeedItem.query.filter_by(name='测试配合料').one().id
        self.assertEqual(self.post(c, '/feed/log', feed=fid, kind='use', qty=30, day=str(date.today()), batch=bid).status_code, 302)
        with self.app.app_context(): self.assertEqual(db.session.get(FeedItem, fid).stock, 70)
        # 耗料 30 kg，增重 (200-100)/1000*100 = 10 kg → 料肉比 3.0
        page = c.get('/feed?batch=%d' % bid).text
        self.assertIn('3.0', page)
        self.assertIn('生长期配合料', page)
        self.assertEqual(self.post(c, '/feed/log', feed=fid, kind='use', qty=80, day=str(date.today()), batch=bid).status_code, 400)
        self.assertEqual(self.post(c, '/feed/log', feed=fid, kind='in', qty=50, day=str(date.today())).status_code, 302)
        with self.app.app_context(): self.assertEqual(db.session.get(FeedItem, fid).stock, 120)
        # 删除耗料流水后回补库存
        with self.app.app_context(): log = FeedLog.query.filter_by(feed_id=fid, kind='use').one(); lid = log.id
        self.assertEqual(self.post(c, '/feed/log/%d/delete' % lid).status_code, 302)
        with self.app.app_context(): self.assertEqual(db.session.get(FeedItem, fid).stock, 150)
        # 低库存预警
        self.assertEqual(self.post(c, '/feed/item', name='玉米', unit='kg', stock=10, price=2.6, warn=40).status_code, 302)
        self.assertIn('饲料库存偏低', c.get('/warnings').text)

    def test_tasks_and_feedback(self):
        c = self.register('mod_task', '任务牧场')
        bid = self.batch(c, '任务批次', days=10)
        self.assertIn('免疫计划逾期', c.get('/warnings').text)
        today = date.today()
        self.assertEqual(self.post(c, '/tasks', title='检查围网', category='inspect', batch=bid, due_date=str(today - timedelta(days=1))).status_code, 302)
        with self.app.app_context(): t = FarmTask.query.filter_by(title='检查围网').one(); tid = t.id
        self.assertIn('检查围网', c.get('/tasks').text)
        self.assertIn('任务已逾期', c.get('/warnings').text)
        self.assertEqual(self.post(c, '/tasks/%d/toggle' % tid).status_code, 302)
        with self.app.app_context(): self.assertTrue(db.session.get(FarmTask, tid).done)
        self.assertEqual(self.post(c, '/tasks/%d/delete' % tid).status_code, 302)
        # 反馈闭环
        self.assertEqual(self.post(c, '/feedback', category='suggest', title='希望增加夜间模式', body='夜间巡栏时屏幕有点亮').status_code, 302)
        with self.app.app_context(): f = Feedback.query.filter_by(title='希望增加夜间模式').one(); fbid = f.id
        self.assertIn('希望增加夜间模式', c.get('/feedback').text)
        a = self.admin()
        self.assertEqual(self.post(a, '/admin/feedback', id=fbid, status='resolved', reply='感谢建议，已记录并排期。').status_code, 302)
        with self.app.app_context():
            f = db.session.get(Feedback, fbid)
            self.assertEqual((f.status, f.reply), ('resolved', '感谢建议，已记录并排期。'))
        page = c.get('/feedback').text
        self.assertIn('感谢建议，已记录并排期。', page)
        self.assertIn('已解决', page)
        self.assertIn('希望增加夜间模式', a.get('/admin/feedback?status=resolved').text)

    def test_handbook_admin(self):
        a = self.admin()
        body = '## 小标题\n\n第一段内容\n\n- 要点一\n- 要点二\n\n| 列一 | 列二 |\n| a | b |'
        self.assertEqual(self.post(a, '/admin/handbook', op='create', category='feed', title='测试手册文章', summary='摘要',
                                   minutes=3, tags='测试、标签', body=body, tip='小贴士', warn='安全提示',
                                   refs='农业农村部 | https://example.com', updated='2026-12-25', active='1').status_code, 302)
        with self.app.app_context():
            art = Article.query.filter_by(title='测试手册文章').one()
            aid, slug = art.id, art.slug
            self.assertEqual(art.sections[0]['h'], '小标题')
            self.assertEqual(art.sections[0]['table']['rows'], [['a', 'b']])
        u = self.signin('demo', 'demo123')
        page = u.get('/handbook?cat=feed&a=' + slug).text
        self.assertIn('测试手册文章', page)
        self.assertIn('要点二', page)
        self.assertIn('https://example.com', page)
        with self.app.app_context():
            before = db.session.get(Article, aid).views
        u.get('/handbook?cat=feed&a=' + slug)
        with self.app.app_context():
            self.assertEqual(db.session.get(Article, aid).views, before + 1)
        self.assertEqual(self.post(a, '/admin/handbook', op='toggle', id=aid).status_code, 302)
        self.assertNotIn('测试手册文章', u.get('/handbook?cat=feed').text)
        self.assertEqual(self.post(a, '/admin/handbook', op='toggle', id=aid).status_code, 302)
        self.assertEqual(self.post(a, '/admin/handbook', op='delete', id=aid).status_code, 302)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Article, aid))

    def test_admin_retention_modelops_notices(self):
        a = self.admin()
        for path in ('/admin/retention', '/admin/modelops'):
            r = a.get(path)
            self.assertEqual(r.status_code, 200, path)
            sheet = load_workbook(io.BytesIO(a.get(path + '?export=1').data)).active
            self.assertGreater(sheet.max_row, 1, path)
        ret = a.get('/admin/retention').text
        for mark in ('次日留存', '留存曲线', '新用户行为漏斗', '注册队列留存明细', '沉睡 / 未激活用户'):
            self.assertIn(mark, ret)
        ops = a.get('/admin/modelops').text
        for mark in ('平均推理耗时', '人工复核结论分布', '检测方案使用分布', '各用户模型使用与复核情况', '最近人工复核记录'):
            self.assertIn(mark, ops)
        self.assertIn('误报', ops)
        # 精准推送：演示账号专属
        self.assertEqual(self.post(a, '/admin/notices', op='create', title='仅演示账号可见', body='演示专属提醒',
                                   category='farm', level='tip', audience='demo', active='1').status_code, 302)
        demo = self.signin('demo', 'demo123')
        self.assertIn('仅演示账号可见', demo.get('/').text)
        self.assertIn('仅演示账号可见', demo.get('/handbook').text)
        newbie = self.register('mod_target', '目标牧场')
        self.assertNotIn('仅演示账号可见', newbie.get('/').text)
        with self.app.app_context(): nid = Notice.query.filter_by(title='仅演示账号可见').one().id
        # 已读回执
        self.assertEqual(self.post(demo, '/notices/%d/read' % nid).status_code, 302)
        self.assertIn('已读', demo.get('/handbook').text)
        newbie.get('/meds')
        with self.app.app_context():
            uid2 = Account.query.filter_by(login='mod_target').one().id
            self.assertTrue(Audit.query.filter_by(owner=uid2, action='浏览页面', resource='免疫用药档案').first())
        admin_page = a.get('/admin/notices').text
        self.assertIn('已读 1 人', admin_page)
        self.assertIn('送达', admin_page)
        # 指定用户推送
        with self.app.app_context(): uid = Account.query.filter_by(login='mod_target').one().id
        self.assertEqual(self.post(a, '/admin/notices', op='create', title='只给目标牧场', body='定向消息',
                                   category='platform', level='info', audience='user', user_id=uid, active='1').status_code, 302)
        self.assertIn('只给目标牧场', newbie.get('/').text)
        self.assertNotIn('只给目标牧场', demo.get('/').text)


if __name__ == '__main__':
    unittest.main()
