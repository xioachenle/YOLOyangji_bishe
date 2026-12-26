"""Dual-portal checks: operator console vs user portal, handbook and behavior tracking."""
import io
import unittest
from test_system import TMP, create_app
from config import DATA
from models import db, Account, Audit, Batch, Notice
from openpyxl import load_workbook


class Portal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert str(DATA) == TMP.name
        cls.app = create_app()
        cls.app.config['TESTING'] = True

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context(): db.engine.dispose()

    def post(self, c, url, **fields):
        with c.session_transaction() as s: fields['csrf'] = s['csrf']
        return c.post(url, data=fields)

    def admin(self):
        c = self.app.test_client()
        c.get('/login')
        with c.session_transaction() as s: fields = dict(login='admin', password='admin123', csrf=s['csrf'])
        r = c.post('/login', data=fields, headers={'Accept': 'application/json'})
        self.assertEqual(r.json, {'ok': True, 'go': '/admin'})
        c.get('/admin')
        return c

    def user(self, name='demo', password='demo123'):
        c = self.app.test_client()
        c.get('/login')
        with c.session_transaction() as s: fields = dict(login=name, password=password, csrf=s['csrf'])
        r = c.post('/login', data=fields, headers={'Accept': 'application/json'})
        self.assertTrue(r.json and r.json.get('ok'))
        c.get('/')
        return c

    def test_admin_console_only(self):
        c = self.admin()
        self.assertEqual(c.get('/').headers['Location'], '/admin')
        for path in ('/images', '/videos', '/live', '/records', '/batches', '/growth', '/alerts', '/health',
                     '/environment', '/handbook', '/tracks', '/evaluation', '/dataset', '/parameters', '/users', '/logs'):
            r = c.get(path)
            self.assertEqual(r.status_code, 302, path)
            self.assertEqual(r.headers['Location'], '/admin', path)
        self.assertEqual(self.post(c, '/analyze', sample='healthy_00402.jpg').status_code, 403)
        for path in ('/admin', '/admin/users', '/admin/behavior', '/admin/activity', '/admin/data', '/admin/notices'):
            self.assertEqual(c.get(path).status_code, 200, path)
        self.assertEqual(c.get('/account').status_code, 200)
        self.assertIn('平台管理端', c.get('/admin').text)
        self.assertNotIn('href="/handbook"', c.get('/admin').text)

    def test_user_portal_and_register(self):
        c = self.user()
        for path in ('/admin', '/admin/users', '/admin/behavior', '/admin/activity', '/admin/data', '/admin/notices'):
            self.assertEqual(c.get(path).status_code, 403, path)
        # 用户端不再提供成员管理与角色权限页面，功能栏位于页面顶部
        self.assertEqual(c.get('/users').status_code, 404)
        self.assertEqual(c.get('/roles').status_code, 404)
        home = c.get('/').text
        self.assertIn('id="userNav"', home)
        self.assertIn('tnav-trigger', home)
        self.assertNotIn('class="sidebar"', home)
        self.assertNotIn('href="/users"', home)
        self.assertNotIn('href="/roles"', home)
        self.assertIn('今日养殖提醒', home)
        self.assertIn('养殖手册', home)
        self.assertIn('平台提醒', home)
        page = c.get('/handbook').text
        self.assertIn('饲料与饲喂', page)
        self.assertIn('handbook.js', page)
        self.assertIn('分阶段饲料配比', c.get('/handbook?cat=feed').text)
        meds = c.get('/handbook?cat=disease&a=disease-meds').text
        self.assertIn('产蛋期禁用', meds)
        self.assertIn('不能替代执业兽医', meds)
        # self-registration always enters the user portal
        c2 = self.app.test_client()
        c2.get('/register')
        with c2.session_transaction() as s: tok = s['csrf']
        r = c2.post('/register', data=dict(login='portal_new', password='password8', farm='新用户牧场', csrf=tok),
                    headers={'Accept': 'application/json'})
        self.assertEqual(r.json, {'ok': True, 'go': '/'})
        self.assertEqual(c2.get('/admin').status_code, 403)
        self.assertEqual(c2.get('/handbook').status_code, 200)
        self.assertIn('今日养殖提醒', c2.get('/').text)

    def test_behavior_tracking(self):
        c = self.user()
        c.get('/handbook')
        c.get('/batches')
        with self.app.app_context():
            demo = Account.query.filter_by(login='demo').one()
            actions = {a.action for a in Audit.query.filter_by(owner=demo.id).all()}
            self.assertIn('浏览页面', actions)
        a = self.admin()
        page = a.get('/admin/behavior').text
        self.assertIn('浏览页面', page)
        self.assertIn('养殖手册', page)
        self.assertIn('行为记录', a.get('/admin/users').text)
        sheet = load_workbook(io.BytesIO(a.get('/admin/behavior?export=1').data)).active
        self.assertGreater(sheet.max_row, 1)
        self.assertEqual(sheet.cell(1, 5).value, '操作')
        detail = a.get('/admin/users/%d' % demo.id)
        self.assertEqual(detail.status_code, 200)
        self.assertIn('行为与检测', detail.text)
        self.assertIn('养殖手册', a.get('/admin/behavior?user=%d&q=养殖手册' % demo.id).text)

    def test_activity_and_data_pages(self):
        a = self.admin()
        act = a.get('/admin/activity').text
        for mark in ('今日活跃 DAU', '活跃分层', '行为类型分布', '用户活跃度明细'):
            self.assertIn(mark, act)
        sheet = load_workbook(io.BytesIO(a.get('/admin/activity?export=1').data)).active
        self.assertIn('活跃分层', [c.value for c in sheet[1]])
        data = a.get('/admin/data').text
        for mark in ('累计检测', '检测类型分布', '各用户数据量', '最新用户检测', '青禾散养场'):
            self.assertIn(mark, data)
        sheet = load_workbook(io.BytesIO(a.get('/admin/data?export=1').data)).active
        self.assertIn('疑似异常只次', [c.value for c in sheet[1]])
        self.assertGreater(a.get('/admin/activity?days=7').status_code, 0)
        self.assertEqual(a.get('/admin/users?state=demo').status_code, 200)

    def test_notice_flow(self):
        a = self.admin()
        title = '测试寒潮提醒'
        self.assertEqual(self.post(a, '/admin/notices', op='create', title=title, body='检查门窗和垫料，中午短时通风。',
                                   category='weather', level='warn', pinned='1', active='1').status_code, 302)
        u = self.user()
        self.assertIn(title, u.get('/').text)
        self.assertIn(title, u.get('/handbook').text)
        with self.app.app_context(): n = Notice.query.filter_by(title=title).one()
        self.assertEqual(self.post(a, '/admin/notices?edit=%d' % n.id, op='update', id=n.id, title=title,
                                   body='更新后的内容', category='weather', level='info', active='1').status_code, 302)
        self.assertIn('更新后的内容', u.get('/handbook').text)
        updated = u.get('/handbook').text
        self.assertIn('更新后的内容', updated)
        self.assertNotIn('检查门窗和垫料', updated)
        self.assertEqual(self.post(a, '/admin/notices', op='delete', id=n.id).status_code, 302)
        self.assertNotIn(title, u.get('/').text)

    def test_disable_and_reset_password(self):
        a = self.admin()
        with self.app.app_context(): uid = Account.query.filter_by(login='nanshan').one().id
        self.assertEqual(self.post(a, '/admin/users/%d/status' % uid, action='disable').status_code, 302)
        c = self.app.test_client(); c.get('/login')
        with c.session_transaction() as s: tok = s['csrf']
        r = c.post('/login', data=dict(login='nanshan', password='demo123', csrf=tok), headers={'Accept': 'application/json'})
        self.assertFalse(r.is_json)
        with self.app.app_context():
            self.assertTrue(db.session.get(Account, uid).disabled)
            self.assertTrue(Audit.query.filter_by(action='停用用户').first())
        self.assertEqual(self.post(a, '/admin/users/%d/status' % uid, action='enable').status_code, 302)
        self.assertEqual(self.post(a, '/admin/users/%d/password' % uid, password='newpass88').status_code, 302)
        ok = self.user('nanshan', 'newpass88')
        self.assertEqual(ok.get('/').status_code, 200)
        with self.app.app_context(): self.assertFalse(db.session.get(Account, uid).disabled)


if __name__ == '__main__':
    unittest.main()
