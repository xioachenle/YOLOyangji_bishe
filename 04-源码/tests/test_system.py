"""Run from 04-源码 with -m unittest discover -s tests. No access to live data."""
import io,os,tempfile,unittest
from datetime import date,timedelta
TMP=tempfile.TemporaryDirectory()
os.environ['FARM_DATA']=TMP.name
from app import create_app
from config import ROOT,IMAGES
from models import db,Inspection,Alert,Batch,Weighing,Account
from openpyxl import load_workbook

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=create_app()
        cls.app.config.update(TESTING=True)



    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.engine.dispose()


    def setUp(self):
        ctx=self.app.app_context()
        ctx.push()
        self.addCleanup(ctx.pop)
        self.c=self.app.test_client()
        anon=self.c.get('/')
        self.assertIn('/login',anon.location)
        self.assertEqual(self.post('/login',login='demo',password='demo123').status_code,302)
        self.c.get('/')

    def post(self,url,**data):
        with self.c.session_transaction() as session: token=session['csrf']
        return self.c.post(url,data=dict(csrf=token,**data))

    def test_pages_and_export(self):
        for path in ('/','/detect','/live','/growth','/batches','/alerts','/records','/alert/1','/record/1',
                     '/evaluation','/dataset','/sample/healthy_00402.jpg?labels','/account','/records?kind=video',
                     '/?batch=1&days=30','/alerts?level=high','/media/4/result'):
            with self.c.get(path) as r: self.assertEqual(r.status_code,200,path)
        for path in ('/records?export','/growth?export','/alerts?export'):
            wb=load_workbook(io.BytesIO(self.c.get(path).data))
            self.assertGreater(wb.active.max_row,1)
        self.assertEqual(self.c.post('/logout').status_code,400)

    def test_isolation(self):
        self.post('/logout')
        self.c.get('/register')
        self.post('/register',login='visitor',password='example-password')
        self.assertEqual(self.c.get('/').status_code,200)
        for path in ['/record/1','/media/1/src','/media/1/result','/media/1/thumb','/alert/1',
                     '/growth?batch=1','/records?batch=1&export','/alerts?batch=1','/?batch=1']:
            self.assertEqual(self.c.get(path).status_code,404,path)
        for path in ['/batches/1','/growth/1','/record/1','/alert/1','/analyze']:
            self.assertEqual(self.post(path,batch='1').status_code,404,path)
        self.assertEqual(load_workbook(io.BytesIO(self.c.get('/records?export').data)).active.max_row,1)

    def test_growth(self):
        b=dict(name='Test',breed='麻鸡',zone='A',age=8,size=10,entered=str(date.today()-timedelta(days=3)))
        self.assertEqual(self.post('/batches',**b).status_code,302)
        x=Batch.query.filter_by(name='Test').one()
        url='/growth/'+str(x.id)
        row=dict(day=str(date.today()),weights='100，110, 120',note='=1+2')
        self.assertEqual(self.post(url,**row).status_code,302)
        self.assertEqual(self.post(url,**row).status_code,400)
        db.session.expire_all()
        w=x.readings[0]
        self.assertEqual(w.avg,110)
        self.assertEqual(x.days(),11)
        file=self.c.get('/growth?batch='+str(x.id)+'&export')
        self.assertEqual(load_workbook(io.BytesIO(file.data)).active['J2'].data_type,'s')
        self.assertEqual(self.post(url,id=w.id,day=row['day'],weights='nan').status_code,400)
        self.assertEqual(self.post(url,id=w.id,delete=1).status_code,302)
        self.assertEqual(self.post('/batches/'+str(x.id),toggle=1).status_code,302)
        self.assertEqual(self.post('/analyze',sample='healthy_00402.jpg',batch=x.id).status_code,400)

    def test_workflow(self):
        a=db.session.get(Alert,1)
        self.assertEqual(self.post('/alert/1',action='close',note='no',revision=a.revision).status_code,400)
        for act,state in [('dismiss','false'),('reopen','pending'),('confirm','watch'),('note','watch'),('close','done')]:
            self.assertEqual(self.post('/alert/1',action=act,note='复查',revision=a.revision).status_code,302)
            self.assertEqual(a.state,state)
        self.assertEqual(len(a.events),5)
        self.assertEqual(self.post('/record/'+str(a.record.id),delete=1).status_code,400)

    @unittest.skipUnless(os.environ.get('REAL_TEST'),'set REAL_TEST=1 for inference')
    def test_inference(self):
        files=[(io.BytesIO((IMAGES/f).read_bytes()),f) for f in ['healthy_00402.jpg','sick_00770.jpg']]
        r=self.post('/analyze',file=files+[(io.BytesIO(b'bad'),'bad.png')],batch=1)
        self.assertEqual(len(r.json['records']),2,r.json)
        self.assertEqual(len(r.json['errors']),1)
        rec=db.session.get(Inspection,r.json['records'][1]['id'])
        self.assertEqual(rec.sick,3)
        self.assertIsNotNone(rec.alert)
        self.assertEqual(rec.batch_id,1)
        total=Inspection.query.count()
        for mode in ('preview','save'):
            r=self.post('/analyze',file=(io.BytesIO((IMAGES/'healthy_00402.jpg').read_bytes()),'x.jpg'),live=mode)
            self.assertIn('image' if mode=='preview' else 'records',r.json)
        self.assertEqual(Inspection.query.count(),total+1)
        for mode in ('two','single'):
            r=self.post('/analyze',mode=mode,sample='sample.mp4')
            self.assertTrue(r.json['records'],r.json)
            rec=db.session.get(Inspection,r.json['records'][0]['id'])
            self.assertGreater(rec.total,0)
            self.assertEqual(rec.frames,60)
            self.assertTrue(rec.objects)
            with self.c.get('/media/'+str(rec.id)+'/result') as f:
                self.assertEqual(f.status_code,200)
                self.assertIn(b'avc1',f.data)
            self.assertEqual(self.post('/record/'+str(rec.id),delete=1).status_code,302)


