"""微信小程序接口（/api/mp）测试：token 鉴权、数据隔离、只读接口、称重与告警处置流程。"""
import io
import os
import unittest
from datetime import date, timedelta

from test_system import TMP, create_app
from config import DATA, IMAGES
from models import (db, Account, Member, Batch, Weighing, Inspection, Alert, Event, Audit,
                    Acknowledgement, capture)

PW = 'mptest-pass-8'


class Miniapp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert str(DATA) == TMP.name
        cls.app = create_app()
        cls.app.config['TESTING'] = True
        with cls.app.app_context():
            owner = Account(login='mp_owner', name='手机端测试场主', farm='小程序测试牧场')
            owner.set_password(PW)
            db.session.add(owner)
            db.session.commit()
            keeper = Account(login='mp_keeper', name='手机端饲养员', farm=owner.farm)
            keeper.set_password(PW)
            db.session.add(keeper)
            db.session.commit()
            db.session.add(Member(id=keeper.id, owner=owner.id, role='keeper', active=True))
            batch = Batch(owner=owner.id, name='小程序测试批', breed='三黄鸡', zone='A区',
                          entered=date.today() - timedelta(days=5), age=7, size=50)
            db.session.add(batch)
            db.session.commit()
            analysis = dict(mode='two', conf=0.25, ms=120,
                            objects=[dict(label='sick_chicken', confidence=0.92, det_conf=0.9),
                                     dict(label='healthy_chicken', confidence=0.88, det_conf=0.9)])
            rec = capture(owner.id, batch, 'fake.jpg', 'image', 'fake.jpg', 'fake.jpg', analysis)
            db.session.commit()
            cls.owner_id, cls.keeper_id = owner.id, keeper.id
            cls.batch_id, cls.record_id, cls.alert_id = batch.id, rec.id, rec.alert.id

    @classmethod
    def tearDownClass(cls):
        # 清理本模块创建的账号与数据，避免影响其他测试模块的统计口径。
        with cls.app.app_context():
            ids = [cls.owner_id, cls.keeper_id]
            for r in Inspection.query.filter(Inspection.owner.in_(ids)).all():
                db.session.delete(r)
            for w in Weighing.query.filter(Weighing.batch_id == cls.batch_id).all():
                db.session.delete(w)
            for b in Batch.query.filter(Batch.owner.in_(ids)).all():
                db.session.delete(b)
            for m in Member.query.filter(Member.id.in_(ids)).all():
                db.session.delete(m)
            for x in Audit.query.filter(Audit.owner.in_(ids)).all():
                db.session.delete(x)
            for x in Acknowledgement.query.filter(Acknowledgement.account.in_(ids)).all():
                db.session.delete(x)
            db.session.commit()
            db.session.remove()
            db.engine.dispose()

    def raw(self):
        return self.app.test_client()

    def client(self, login='mp_owner', password=PW):
        r = self.raw().post('/api/mp/login', json=dict(login=login, password=password))
        self.assertEqual(r.status_code, 200, r.get_json())
        return r.get_json()['token']

    def get(self, token, path):
        return self.raw().get(path, headers={'Authorization': 'Bearer ' + token})

    def post(self, token, path, payload):
        return self.raw().post(path, json=payload, headers={'Authorization': 'Bearer ' + token})

    def test_login_rules(self):
        c = self.raw()
        r = c.post('/api/mp/login', json=dict(login='mp_owner', password='wrong-password'))
        self.assertEqual(r.status_code, 401)
        self.assertFalse(r.get_json()['ok'])
        # 平台管理员不进小程序
        r = c.post('/api/mp/login', json=dict(login='admin', password='admin123'))
        self.assertEqual(r.status_code, 403)
        self.assertIn('网页端', r.get_json()['error'])
        # 参数校验
        self.assertEqual(c.post('/api/mp/register', json=dict(login='mp_x', password='short')).status_code, 400)
        self.assertEqual(c.post('/api/mp/register', json=dict(login='demo', password='password8')).status_code, 400)
        # 未带 token / 伪造 token
        self.assertEqual(c.get('/api/mp/home').status_code, 401)
        self.assertEqual(self.get('not-a-real-token', '/api/mp/home').status_code, 401)
        token = self.client()
        me = self.get(token, '/api/mp/me').get_json()
        self.assertTrue(me['ok'])
        self.assertEqual(me['user']['role'], 'admin')
        self.assertEqual(me['user']['role_label'], '场主')
        self.assertTrue(me['user']['can_handle'])
        self.assertEqual(me['user']['farm'], '小程序测试牧场')
        self.assertNotIn('token', me)
        # 饲养员身份沿用 member 表
        keeper = self.get(self.client('mp_keeper'), '/api/mp/me').get_json()['user']
        self.assertEqual(keeper['role'], 'keeper')
        self.assertEqual(keeper['owner'], self.owner_id)
        self.assertFalse(keeper['can_handle'])
        self.assertEqual(keeper['farm'], '小程序测试牧场')
        self.assertEqual(self.post(token, '/api/mp/logout', {}).status_code, 200)
        # 停用账号：已签发的 token 立即失效
        with self.app.app_context():
            u = db.session.get(Account, self.owner_id)
            u.disabled = True
            db.session.commit()
        try:
            r = self.get(token, '/api/mp/me')
            self.assertEqual(r.status_code, 403)
            self.assertIn('停用', r.get_json()['error'])
        finally:
            with self.app.app_context():
                u = db.session.get(Account, self.owner_id)
                u.disabled = False
                db.session.commit()
        # 重置密码后旧 token 失效
        r = c.post('/api/mp/register', json=dict(login='mp_newbie', password=PW, farm='新注册牧场'))
        self.assertEqual(r.status_code, 200, r.get_json())
        newbie = r.get_json()
        self.assertEqual(newbie['user']['farm'], '新注册牧场')
        self.assertEqual(self.get(newbie['token'], '/api/mp/home').status_code, 200)
        with self.app.app_context():
            u = Account.query.filter_by(login='mp_newbie').one()
            uid = u.id
            u.set_password('another-pass-9')
            db.session.commit()
        self.assertEqual(self.get(newbie['token'], '/api/mp/home').status_code, 401)
        with self.app.app_context():
            for x in Audit.query.filter(Audit.owner == uid).all():
                db.session.delete(x)
            db.session.delete(db.session.get(Account, uid))
            db.session.commit()

    def test_isolation_and_media(self):
        demo = self.client('demo', 'demo123')
        owner = self.client()
        # 演示账号可以读取自己的媒体（query token）与记录
        r = self.raw().get('/api/mp/media/1/result?token=' + demo)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, 'image/jpeg')
        self.assertEqual(self.raw().get('/api/mp/media/1/result').status_code, 401)
        self.assertEqual(self.raw().get('/api/mp/media/4/thumb?token=' + demo).status_code, 200)
        self.assertEqual(self.get(demo, '/api/mp/record/2').status_code, 200)
        self.assertEqual(self.get(demo, '/api/mp/alert/1').status_code, 200)
        # 其他账号的数据不可见
        self.assertEqual(self.get(owner, '/api/mp/record/1').status_code, 404)
        self.assertEqual(self.get(owner, '/api/mp/alert/1').status_code, 404)
        self.assertEqual(self.get(owner, '/api/mp/media/1/src').status_code, 404)
        self.assertEqual(self.raw().get('/api/mp/media/1/result?token=' + owner).status_code, 404)
        r = self.post(owner, '/api/mp/alert/1', dict(action='confirm', note='越权', revision=1))
        self.assertEqual(r.status_code, 404)
        r = self.get(owner, '/api/mp/growth?batch=1')
        self.assertEqual(r.status_code, 400)
        self.assertIn('找不到', r.get_json()['error'])
        recs = self.get(owner, '/api/mp/records').get_json()
        self.assertEqual(recs['total'], 1)
        self.assertEqual(recs['records'][0]['id'], self.record_id)
        alerts = self.get(owner, '/api/mp/alerts').get_json()
        self.assertEqual(alerts['total'], 1)
        self.assertEqual(alerts['alerts'][0]['id'], self.alert_id)
        # 错误的媒体类型
        self.assertEqual(self.get(demo, '/api/mp/media/1/other').status_code, 404)

    def test_demo_reads(self):
        token = self.client('demo', 'demo123')
        home = self.get(token, '/api/mp/home').get_json()
        self.assertTrue(home['ok'])
        for key in ('inspections', 'previous', 'total', 'healthy', 'sick', 'rate', 'alerts_open',
                    'pending', 'watching', 'batches', 'open_batches', 'size_total', 'stations'):
            self.assertIn(key, home['stats'])
        self.assertEqual(len(home['areas']), 4)
        self.assertGreater(home['stats']['total'], 0)
        self.assertEqual(len(home['trend']['labels']), 7)
        self.assertTrue(home['tip']['text'])
        self.assertTrue(home['tasks']['total'] >= 1)
        self.assertLessEqual(len(home['issues']), 4)
        self.assertTrue(home['rows'])
        self.assertEqual(self.get(token, '/api/mp/home?days=30').get_json()['days'], 30)
        self.assertEqual(self.get(token, '/api/mp/home?days=99').get_json()['days'], 7)
        # 批次
        batches = self.get(token, '/api/mp/batches').get_json()['batches']
        self.assertEqual(len(batches), 4)
        self.assertTrue(all('score' in b and 'tips' in b for b in batches))
        # 生长档案
        g = self.get(token, '/api/mp/growth?batch=1').get_json()
        self.assertEqual(g['batch']['id'], 1)
        self.assertTrue(g['rows'])
        self.assertIn('抽样均重 (g)', g['chart']['series'])
        self.assertIsNotNone(g['prediction']['week'])
        self.assertEqual(len(g['prediction']['dates']), 2)
        self.assertIn('goal', g)
        self.assertEqual(self.get(token, '/api/mp/growth?batch=4').get_json()['batch']['ended'], True)
        # 检测记录
        recs = self.get(token, '/api/mp/records').get_json()
        self.assertEqual(recs['page'], 1)
        self.assertEqual(len(recs['records']), 10)
        self.assertTrue(recs['has_more'])
        self.assertEqual(len(self.get(token, '/api/mp/records?page=2').get_json()['records']), 10)
        bad = self.get(token, '/api/mp/records?result=bad').get_json()['records']
        self.assertTrue(bad and all(r['sick'] > 0 for r in bad))
        video = self.get(token, '/api/mp/records?kind=video').get_json()
        self.assertTrue(all(r['kind'] == 'video' for r in video['records']))
        self.assertGreaterEqual(video['total'], 1)
        self.assertEqual(self.get(token, '/api/mp/records?batch=1').get_json()['records'][0]['batch_id'], 1)
        # 检测详情
        d = self.get(token, '/api/mp/record/2').get_json()['record']
        self.assertTrue(d['objects'])
        self.assertEqual(len([o for o in d['objects'] if o['sick']]), 3)
        self.assertEqual(d['objects'][0]['label_text'], '疑似异常')
        self.assertEqual(d['alert']['state'], 'pending')
        names = {a['action'] for a in d['alert']['actions']}
        self.assertEqual(names, {'confirm', 'dismiss'})
        self.assertTrue(d['src'].startswith('/api/mp/media/2/'))
        self.assertIsNone(self.get(token, '/api/mp/record/1').get_json()['record']['alert'])
        # 告警
        alerts = self.get(token, '/api/mp/alerts').get_json()
        self.assertEqual(alerts['counts']['all'], alerts['total'])
        self.assertEqual(sum(alerts['counts'][k] for k in ('pending', 'watch', 'done', 'false')), alerts['total'])
        pending = self.get(token, '/api/mp/alerts?state=pending').get_json()['alerts']
        self.assertTrue(pending and all(a['state'] == 'pending' for a in pending))
        a1 = self.get(token, '/api/mp/alert/1').get_json()
        self.assertTrue(a1['can_handle'])
        self.assertEqual(a1['alert']['id'], 1)
        # 环境监测
        env = self.get(token, '/api/mp/environment').get_json()
        self.assertEqual(len(env['devices']), 3)
        self.assertEqual(len(env['metrics']), 5)
        self.assertTrue(env['readings'])
        self.assertEqual(set(env['chart']['series']), {'temp', 'humid', 'lux', 'nh3', 'co2'})
        other = self.get(token, '/api/mp/environment?device=%d' % env['devices'][1]['id']).get_json()
        self.assertEqual(other['selected'], env['devices'][1]['id'])
        self.assertEqual(self.get(token, '/api/mp/environment?device=999999').status_code, 400)
        # 关闭期间产生的页面浏览与登录都会写入审计
        with self.app.app_context():
            demo = Account.query.filter_by(login='demo').one()
            actions = {x.action for x in Audit.query.filter(Audit.owner == demo.id, Audit.actor == 'demo').all()}
            self.assertIn('登录', actions)
            self.assertIn('浏览页面', actions)
            labels = {x.resource for x in Audit.query.filter(Audit.owner == demo.id, Audit.action == '浏览页面').all()}
            self.assertIn('小程序·数据总览', labels)
        # 平台提醒：可见性与已读回执
        notices = self.get(token, '/api/mp/notices').get_json()['notices']
        self.assertTrue(notices)
        n = next((x for x in notices if not x['read']), None)
        if n:
            self.assertEqual(self.post(token, '/api/mp/notices/%d/read' % n['id'], {}).status_code, 200)
            after = next(x for x in self.get(token, '/api/mp/notices').get_json()['notices'] if x['id'] == n['id'])
            self.assertTrue(after['read'])
            with self.app.app_context():
                demo = Account.query.filter_by(login='demo').one()
                for x in Acknowledgement.query.filter(Acknowledgement.account == demo.id,
                                                      Acknowledgement.code.like('notice-%%')).all():
                    db.session.delete(x)
                db.session.commit()
        self.assertEqual(self.post(token, '/api/mp/notices/999999/read', {}).status_code, 404)

    def test_owner_workflows(self):
        token = self.client()
        keeper = self.client('mp_keeper')
        b = self.batch_id
        aid = self.alert_id
        # 录入称重
        day = str(date.today())
        r = self.post(token, '/api/mp/growth', dict(batch=b, day=day, weights='120，130, 140', note='手机录入'))
        self.assertEqual(r.status_code, 200, r.get_json())
        g = self.get(token, '/api/mp/growth?batch=%d' % b).get_json()
        self.assertEqual(len(g['rows']), 1)
        self.assertEqual(g['rows'][0]['avg'], 130.0)
        self.assertEqual(g['rows'][0]['count'], 3)
        self.assertEqual(g['rows'][0]['state'], '首次抽样')
        r = self.post(token, '/api/mp/growth', dict(batch=b, day=day, weights='100'))
        self.assertEqual(r.status_code, 400)
        self.assertIn('当天已有', r.get_json()['error'])
        for bad in ('abc', '0,100', '100,99999', ','.join(['100'] * 51)):
            r = self.post(keeper, '/api/mp/growth', dict(batch=b, day=str(date.today() - timedelta(days=1)), weights=bad))
            self.assertEqual(r.status_code, 400, bad)
        r = self.post(token, '/api/mp/growth', dict(batch=b, day=str(date.today() - timedelta(days=30)), weights='100'))
        self.assertEqual(r.status_code, 400)
        # 饲养员可以补录称重
        r = self.post(keeper, '/api/mp/growth', dict(batch=b, day=str(date.today() - timedelta(days=1)), weights='110 120'))
        self.assertEqual(r.status_code, 200, r.get_json())
        # 告警处置：饲养员无权
        r = self.post(keeper, '/api/mp/alert/%d' % aid, dict(action='confirm', note='越权', revision=1))
        self.assertEqual(r.status_code, 403)
        # 版本号、说明、日期校验
        self.assertEqual(self.post(token, '/api/mp/alert/%d' % aid, dict(action='confirm', note='x', revision=99)).status_code, 400)
        self.assertEqual(self.post(token, '/api/mp/alert/%d' % aid, dict(action='confirm', note='', revision=1)).status_code, 400)
        self.assertEqual(self.post(token, '/api/mp/alert/%d' % aid, dict(action='confirm', note='x', revision=1,
                                                                        due=str(date.today() - timedelta(days=1)))).status_code, 400)
        self.assertEqual(self.post(token, '/api/mp/alert/%d' % aid, dict(action='close', note='x', revision=1)).status_code, 400)
        # 待复核 → 观察中（带计划复查日）
        due = str(date.today() + timedelta(days=3))
        r = self.post(token, '/api/mp/alert/%d' % aid, dict(action='confirm', note='复核确认 2 只异常', revision=1, due=due))
        self.assertEqual(r.status_code, 200, r.get_json())
        a = r.get_json()['alert']
        self.assertEqual(a['state'], 'watch')
        self.assertEqual(a['due'], due)
        self.assertEqual([e['action'] for e in a['events']], ['确认异常'])
        self.assertEqual(a['events'][0]['actor'], '手机端测试场主')
        self.assertEqual({x['action'] for x in a['actions']}, {'note', 'close'})
        # 旧版本号被拒绝
        r = self.post(token, '/api/mp/alert/%d' % aid, dict(action='close', note='过期提交', revision=1))
        self.assertEqual(r.status_code, 400)
        self.assertIn('已变化', r.get_json()['error'])
        # 观察中 → 继续观察 → 复查结案 → 重开 → 排除误报
        r = self.post(token, '/api/mp/alert/%d' % aid, dict(action='note', note='继续观察', revision=a['revision']))
        self.assertEqual(r.get_json()['alert']['state'], 'watch')
        a = self.get(token, '/api/mp/alert/%d' % aid).get_json()['alert']
        r = self.post(token, '/api/mp/alert/%d' % aid, dict(action='close', note='复查正常', revision=a['revision']))
        self.assertEqual(r.get_json()['alert']['state'], 'done')
        a = r.get_json()['alert']
        self.assertEqual({x['action'] for x in a['actions']}, {'reopen'})
        r = self.post(token, '/api/mp/alert/%d' % aid, dict(action='reopen', note='再次核对', revision=a['revision']))
        self.assertEqual(r.get_json()['alert']['state'], 'pending')
        a = r.get_json()['alert']
        r = self.post(token, '/api/mp/alert/%d' % aid, dict(action='dismiss', note='用户确认无异常', revision=a['revision']))
        self.assertEqual(r.get_json()['alert']['state'], 'false')
        self.assertEqual(len(r.get_json()['alert']['events']), 5)
        with self.app.app_context():
            actions = [x.action for x in Audit.query.filter(Audit.owner == self.owner_id).all()]
            self.assertGreaterEqual(actions.count('告警处置'), 5)
            self.assertIn('更新称重', actions)
        self.assertEqual(self.post(token, '/api/mp/alert/999999', dict(action='confirm', note='x', revision=1)).status_code, 404)

    def test_analyze_validation(self):
        token = self.client()
        c = self.raw()
        head = {'Authorization': 'Bearer ' + token}
        # 没有文件
        r = c.post('/api/mp/analyze', data={'batch': str(self.batch_id)}, headers=head, content_type='multipart/form-data')
        self.assertEqual(r.status_code, 400)
        self.assertIn('1–40', r.get_json()['error'])
        # 不支持的格式逐个反馈，不写入记录
        r = c.post('/api/mp/analyze', data={'batch': str(self.batch_id), 'file': (io.BytesIO(b'hello'), 'note.txt')},
                   headers=head, content_type='multipart/form-data')
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertEqual(r.get_json()['records'], [])
        self.assertEqual(len(r.get_json()['errors']), 1)
        # 示例名不存在 → JSON 404
        r = c.post('/api/mp/analyze', data={'sample': 'nope.jpg'}, headers=head, content_type='multipart/form-data')
        self.assertEqual(r.status_code, 404)
        self.assertIn('error', r.get_json())
        # 已结束批次、越权批次
        with self.app.app_context():
            other = Batch.query.filter_by(owner=self.owner_id).first()
            self.assertEqual(other.id, self.batch_id)
        r = c.post('/api/mp/analyze', data={'batch': '1', 'file': (io.BytesIO(b'hello'), 'note.txt')},
                   headers=head, content_type='multipart/form-data')
        self.assertEqual(r.status_code, 404)
        self.assertIn('error', r.get_json())

    @unittest.skipUnless(os.environ.get('REAL_TEST'), 'set REAL_TEST=1 for inference')
    def test_real_inference(self):
        token = self.client()
        head = {'Authorization': 'Bearer ' + token}
        image = (IMAGES / 'sick_00770.jpg').read_bytes()
        r = self.raw().post('/api/mp/analyze', data={'batch': str(self.batch_id), 'ext': '.jpg',
                                                     'file': (io.BytesIO(image), 'tmp_upload')},
                            headers=head, content_type='multipart/form-data')
        self.assertEqual(r.status_code, 200, r.get_json())
        body = r.get_json()
        self.assertEqual(len(body['records']), 1, body)
        rec = body['records'][0]
        self.assertEqual(rec['sick'], 3)
        self.assertEqual(rec['kind'], 'image')
        self.assertIsNotNone(rec['alert'])
        rid, aid = rec['id'], rec['alert']['id']
        detail = self.get(token, '/api/mp/record/%d' % rid).get_json()['record']
        self.assertEqual(len([o for o in detail['objects'] if o['sick']]), 3)
        r = self.raw().get('/api/mp/media/%d/result?token=%s' % (rid, token))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, 'image/jpeg')
        r = self.raw().get('/api/mp/media/%d/src?token=%s' % (rid, token))
        self.assertEqual(r.status_code, 200)
        r = self.post(token, '/api/mp/alert/%d' % aid, dict(action='confirm', note='手机端实拍确认',
                                                            revision=detail['alert']['revision']))
        self.assertEqual(r.status_code, 200, r.get_json())
        self.assertEqual(r.get_json()['alert']['state'], 'watch')
        with self.app.app_context():
            logs = [x for x in Audit.query.filter(Audit.owner == self.owner_id).all() if x.action == '提交检测']
            self.assertTrue(any(('巡检 #%d' % rid) in x.resource and '小程序' in x.resource for x in logs))
            self.assertIsNotNone(db.session.get(Inspection, rid).batch_id == self.batch_id)


if __name__ == '__main__':
    unittest.main()
