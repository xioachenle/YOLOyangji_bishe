"""Integration tests using the same isolated config as test_system."""
import re,io,unittest
from test_system import TMP, create_app
from config import DATA
from models import db,Account,Device,Member,Reading,Audit,Motion,Inspection,Review,Policy,FollowUp
from openpyxl import load_workbook
from control import DEFAULTS

class Workspace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert str(DATA)==TMP.name
        cls.app=create_app()
        cls.app.config['TESTING']=True

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.engine.dispose()

    def login(self,name='demo',password='demo123',signup=False):
        c=self.app.test_client()
        c.get('/login')
        self.assertEqual(self.post(c,'/register' if signup else '/login',login=name,password=password).status_code,302)
        c.get('/')
        return c

    def post(self,c,url,**data):
        with c.session_transaction() as s: data['csrf']=s['csrf']
        return c.post(url,data=data)

    def setUp(self):
        self.c=self.login()

    def test_navigation(self):
        nav=self.c.get('/').text.split('<nav',1)[1].split('</nav>')[0]
        paths=re.findall('href="([^"]+)"',nav)
        self.assertEqual(len(set(paths)),30)
        self.assertNotIn('/users',paths)
        self.assertNotIn('/roles',paths)
        for path in ('/tasks','/meds','/deaths','/feed','/feedback'):
            self.assertIn(path,paths)
        self.assertNotIn('/map',paths)
        self.assertNotIn('场区地图',self.c.get('/').text)
        self.assertEqual(self.c.get('/map').status_code,404)
        for path in paths:
            self.assertEqual(self.c.get(path).status_code,200,path)
        for path in ('/report?days=1','/health?batch=4','/history?device=2','/forecast?batch=4'):
            self.assertEqual(self.c.get(path).status_code,200)
        for path in ('/history?export','/reviews?export','/report?days=7&export'):
            self.assertTrue(load_workbook(io.BytesIO(self.c.get(path).data)).active.max_row)
        with self.app.app_context():
            self.assertTrue(db.session.get(Motion,4).data['paths'])

    def test_navigation_assets(self):
        page=self.c.get('/account')
        self.assertIn('no-store',page.headers['Cache-Control'])
        self.assertNotIn('echarts.min.js',page.text)
        self.assertIn('echarts.min.js',self.c.get('/growth').text)
        asset=re.search(r'src="(/static/app[.]js[?]v=[0-9a-f]+)"',page.text)[1]
        with self.c.get(asset) as js:
            self.assertIn('immutable',js.headers['Cache-Control'])
        with self.c.get('/static/app.js?v=old') as old:
            self.assertNotIn('immutable',old.headers['Cache-Control'])
        self.assertEqual(self.app.test_client().get('/static/missing.js').status_code,404)

    def test_cross_farm(self):
        outsider=self.login('other_admin','password8',True)
        for path in ('/growth?batch=1','/report?batch=1&export','/environment?device=1','/tracks?record=4',
                     '/reviews?record=2','/history?device=1&export','/forecast?batch=1'):
            self.assertEqual(outsider.get(path).status_code,404,path)
        for path in ('/environment','/devices','/reviews'):
            self.assertEqual(self.post(outsider,path,id=1,record=1,device=1).status_code,404)
        for path in ('/forecast','/environment','/history','/tracks','/report','/compare','/health','/reviews'):
            self.assertEqual(outsider.get(path).status_code,200,path)

    def test_roles(self):
        # 用户端已移除成员管理与角色权限页面；旧版遗留成员账号仍按原权限规则生效。
        self.assertEqual(self.c.get('/users').status_code,404)
        self.assertEqual(self.c.get('/roles').status_code,404)
        self.assertEqual(self.post(self.c,'/users',login='staff',name='小林',role='keeper',password='password8').status_code,404)
        with self.app.app_context():
            owner=Account.query.filter_by(login='demo').one()
            a=Account(login='staff',name='小林',farm=owner.farm)
            a.set_password('password8')
            db.session.add(a); db.session.flush()
            db.session.add(Member(id=a.id,owner=owner.id,role='keeper'))
            db.session.commit(); id=a.id
        staff=self.login('staff','password8')
        self.assertIn('松林区',staff.get('/batches').text)
        self.assertEqual(staff.get('/parameters').status_code,403)
        self.assertEqual(staff.get('/logs').status_code,403)
        self.assertEqual(staff.get('/users').status_code,404)
        self.assertEqual(staff.get('/roles').status_code,404)
        for path in ['/growth/1','/devices','/reviews','/record/1','/alert/1','/batches','/parameters']:
            self.assertEqual(self.post(staff,path,id=1).status_code,403,path)
        with self.app.app_context():
            m=db.session.get(Member,id); m.role='manager'; db.session.commit()
        self.assertEqual(staff.get('/logs').status_code,200)
        self.assertEqual(staff.get('/parameters').status_code,403)
        with self.app.app_context():
            m=db.session.get(Member,id); m.active=False; db.session.commit()
        self.assertIn('/login',staff.get('/records').location)

    def test_device(self):
        raw=dict(temp=25,humid=75,lux=12,nh3=10,co2=670)
        self.post(self.c,'/devices',name='manual station',batch=1,source='manual')
        with self.app.app_context():
            mid=Device.query.filter_by(name='manual station').one().id
        self.assertEqual(self.post(self.c,'/environment',device=mid,**raw).status_code,302)
        bad=dict(raw,temp='NaN')
        self.assertEqual(self.post(self.c,'/environment',device=mid,**bad).status_code,400)
        res=self.post(self.c,'/devices',name='sensor station',batch=1,source='sensor')
        key=re.search('<code class="title">([^<]+)',res.text)[1]
        with self.app.app_context():
            id=Device.query.filter_by(name='sensor station').one().id
        c=self.app.test_client()
        url=f'/api/devices/{id}/readings'
        self.assertEqual(c.post(url,json=raw).status_code,403)
        self.assertEqual(c.post(url,headers={'X-Device-Key':key},json=raw).status_code,200)
        self.post(self.c,'/devices',id=id)
        self.assertEqual(c.post(url,headers={'X-Device-Key':key},json=raw).status_code,400)

    def test_observations(self):
        page=self.c.get('/warnings').text
        code=re.search('name="code" value="([^"]+)"',page)[1]
        self.assertEqual(self.post(self.c,'/warnings',code=code,note='follow').status_code,302)
        self.assertIn('follow',self.c.get('/warnings').text)
        self.assertIn('count-dot unread',self.c.get('/account').text)
        self.post(self.c,'/messages',code='all')
        self.assertNotIn('count-dot unread',self.c.get('/account').text)
        self.assertIn('未读 0',self.c.get('/messages').text)
        self.assertEqual(self.post(self.c,'/reviews',record=2,verdict='fn',note='核实位置').status_code,302)
        self.assertEqual(self.post(self.c,'/record/2',delete=1).status_code,400)
        self.assertIn('核实位置',self.c.get('/reviews?record=2').text)

    def test_parameters(self):
        c=self.c
        self.assertEqual(self.post(c,'/parameters',**dict(DEFAULTS,low=40,high=20)).status_code,400)
        self.assertEqual(self.post(c,'/parameters',**dict(DEFAULTS,threshold=.23)).status_code,302)
        self.assertIn('0.23',c.get('/videos').text)
        self.post(c,'/parameters',reset=1)
        self.assertIn('0.15',c.get('/videos').text)

