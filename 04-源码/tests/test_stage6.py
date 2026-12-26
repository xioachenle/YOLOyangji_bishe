"""Growth and evaluation checks. test_system selects a disposable FARM_DATA first."""
from datetime import date,timedelta
from types import SimpleNamespace
import io,unittest
import test_workspace
from openpyxl import load_workbook
from models import Batch,db
from reports import weights
from insights import backtest,prediction
from flask import g

def batch(values,ended=False):
    origin=date(2026,1,1)
    readings=[SimpleNamespace(day=origin+timedelta(days=d),avg=w,demo=False) for d,w in values]
    return SimpleNamespace(readings=readings,days=lambda d:(d-origin).days+1,ended=ended)

class GrowthMath(unittest.TestCase):
    def test_states(self):
        rows=[(0,100),(3,125),(6,145),(10,185)]
        self.assertIsNone(weights(batch([]),10)['alert'])
        self.assertIsNone(weights(batch(rows[:2]),10)['alert'])
        self.assertEqual(weights(batch(rows[:3]),10)['alert'],'增重偏慢')
        result=weights(batch(rows),10)
        self.assertEqual(result['refs'],[None,130,155,185])
        self.assertEqual(result['states'],['首次抽样','低于目标','低于目标','达标'])
        self.assertEqual(result['streak'],0)
        self.assertEqual(weights(batch(rows),11)['streak'],3)
        self.assertEqual(weights(batch([(0,100),(30,399.9)]),10)['streak'],1)

    def test_decline(self):
        b=batch([(0,200),(4,180)])
        b.readings[0].demo=True
        self.assertTrue(weights(b,10)['simulated'])
        self.assertEqual(weights(b,10)['alert'],'均重下降，请复称')
        b.ended=True
        self.assertIsNone(weights(b,10)['alert'])

    def test_rolling(self):
        rows=batch([(0,100),(2,120),(5,150),(9,210)]).readings
        self.assertIsNone(backtest(rows[:3])['mae'])
        out=backtest(rows)
        self.assertEqual((out['mae'],out['rmse'],out['bias']),(20,20,-20))
        self.assertEqual(out['details'][0]['span'],4)
        self.assertEqual(out['details'][0]['estimate'],190)
        rows=batch([(i,100+i*10) for i in range(9)]).readings
        rows[0].avg=500
        rows[0].demo=True
        out=backtest(rows)
        self.assertTrue(out['details'][0]['demo'])
        self.assertFalse(out['details'][-1]['demo'])
        self.assertEqual(out['details'][-1]['count'],6)
        self.assertEqual(out['details'][-1]['error'],0)

    def test_fixed_horizons(self):
        rows=batch([(0,100),(3,130),(7,170),(14,300),(21,310)]).readings
        weekly=backtest(rows,7)
        fortnight=backtest(rows,14)
        self.assertEqual(len(weekly['details']),2)
        self.assertEqual(weekly['details'][0]['error'],-60)
        self.assertEqual(len(fortnight['details']),1)
        self.assertEqual(fortnight['mae'],0)
        self.assertIsNone(backtest(rows,8)['mae'])

class StageSix(unittest.TestCase):
    login=test_workspace.Workspace.login
    post=test_workspace.Workspace.post

    @classmethod
    def setUpClass(cls):
        cls.app=test_workspace.create_app()
        cls.app.config['TESTING']=True

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context(): db.engine.dispose()

    def test_future(self):
        with self.app.test_request_context():
            g.cfg={'goal':260}
            b=batch([(0,100),(2,120),(5,150),(9,190)])
            out,chart=prediction(b)
            self.assertEqual((out['week'],out['fortnight'],out['eta']),(260,330,'2026-01-17'))
            self.assertEqual(chart['labels'],[1,3,6,10,17,24])
            b.ended=True
            out,_=prediction(b)
            self.assertIsNone(out['week'])
            self.assertEqual(out['mae'],0)
            self.assertIsNone(prediction(batch([(0,200),(1,100),(2,50)]))[0]['week'])

    def sheet(self,c,path):
        return load_workbook(io.BytesIO(c.get(path).data)).active

    def test_alert_cycle(self):
        c=self.login('growth_test','password9',True)
        start=date.today()-timedelta(days=8)
        self.assertEqual(self.post(c,'/batches',name='复称测试',breed='麻鸡',zone='A',age=2,size=20,entered=start).status_code,302)
        with self.app.app_context(): key=Batch.query.filter_by(name='复称测试').one().id
        def weigh(i,v):
            self.assertEqual(self.post(c,f'/growth/{key}',day=start+timedelta(days=i),weights=str(v)).status_code,302)
        weigh(0,100)
        weigh(2,90)
        for path in ('/growth','/messages','/warnings'):
            self.assertIn('均重下降，请复称',c.get(path).text)
        weigh(4,100)
        self.assertIn('增重偏慢',c.get('/warnings').text)
        weigh(6,120)
        self.assertNotIn('增重偏慢',c.get('/warnings').text)
        report=c.get(f'/report?batch={key}&end={start+timedelta(days=2)}').text
        self.assertIn('最近抽样均重下降',report)
        self.assertNotIn('最近抽样均重下降',c.get('/report').text)
        self.assertEqual(self.sheet(c,'/growth?export')['N5'].value,'达标')
        self.assertEqual(self.sheet(c,'/forecast?export')['E2'].value,2)
        self.assertEqual(c.get('/forecast?batch=1&export').status_code,404)

    def test_results(self):
        c=self.login()
        for key,mark in [('history','179 张'),('models','3 / 20'),('baseline','8.17'),('replay','59.8')]:
            url='/evaluation?section='+key
            response=c.get(url)
            self.assertEqual(response.status_code,200)
            self.assertIn(mark,response.text)
            if key!='history':
                sheet=self.sheet(c,url+'&export=1')
                self.assertEqual(sheet.max_row,45 if key=='models' else 13)
                if key=='replay':
                    self.assertEqual(sum(x.value for x in sheet['I'][1:]),410)
        self.assertEqual(c.get('/evaluation?section=unknown').status_code,404)
