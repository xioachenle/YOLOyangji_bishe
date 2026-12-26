"""Regression coverage for the handoff build. All fixtures are temporary."""
import io
import os
import socket
import sqlite3
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
from test_system import TMP,create_app
from config import DATA
from models import Alert,Audit,Account,capture,db
from openpyxl import load_workbook
import storage

class Handoff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert DATA==Path(TMP.name)
        cls.app=create_app()
        cls.app.config.update(TESTING=True)

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.engine.dispose()

    def post(self,c,path,**fields):
        with c.session_transaction() as session:
            fields['csrf']=session['csrf']
        return c.post(path,data=fields,headers={'Accept':'application/json'})

    def login(self,name,register=False):
        client=self.app.test_client()
        client.get('/login')
        response=self.post(client,'/register' if register else '/login',login=name,password='test-login8')
        self.assertTrue(response.json['ok'])
        client.get('/')
        return client

    def setUp(self):
        self.name='eighth'+self._testMethodName[5:20]
        self.c=self.login(self.name,True)
        with self.app.app_context():
            self.owner=Account.query.filter_by(login=self.name).one().id
            for i in range(2):
                capture(self.owner,None,f'stage8-{i}.jpg','image','test.jpg','test.jpg',
                    dict(mode='two',conf=.25,objects=[dict(label='sick_chicken',confidence=.75),
                                                     dict(label='healthy_chicken',confidence=.95)]))
            db.session.commit()
            self.ids=[r.id for r in Alert.query.order_by(Alert.id.desc()).limit(2)]
        self.items=[f'{n}:1' for n in self.ids]

    def test_logins(self):
        self.post(self.c,'/logout')
        self.c.get('/login')
        failed=self.post(self.c,'/login',login=self.name,password='bad')
        self.assertFalse(failed.is_json)
        c=self.login(self.name)
        self.post(c,'/login',login=self.name,password='ignored')
        c=self.app.test_client()
        c.get('/login')
        with c.session_transaction() as s: csrf=s['csrf']
        self.assertEqual(c.post('/login',data=dict(login=self.name,password='test-login8',csrf=csrf,live='preview')).status_code,302)
        with self.app.app_context():
            self.assertEqual(Audit.query.filter_by(actor=self.name,action='登录').count(),3)

    def test_role_limits(self):
        from models import Member
        with self.app.app_context():
            owner=db.session.get(Account,self.owner)
            for role in ('keeper','manager'):
                a=Account(login='bulk'+role,name='成员',farm=owner.farm)
                a.set_password('test-login8')
                db.session.add(a); db.session.flush()
                db.session.add(Member(id=a.id,owner=owner.id,role=role))
            db.session.commit()
        for role in ('keeper','manager'):
            c=self.login('bulk'+role)
            self.assertEqual('id="bulk-form"' in c.get('/alerts').text,role=='manager')
            r=self.post(c,'/alerts/bulk',action='dismiss',items=self.items,note='已核对')
            self.assertEqual(r.status_code,403 if role=='keeper' else 302)
            with self.app.app_context():
                self.assertEqual(Audit.query.filter_by(actor='bulk'+role,action='登录').one().owner,self.owner)
        self.assertIn('成员',self.c.get('/alert/'+str(self.ids[0])).text)

    def test_rollback(self):
        data=dict(action='confirm',note='已核对',items=self.items)
        self.assertEqual(self.c.post('/alerts/bulk',data=data).status_code,400)
        for changes in [dict(items=[]),dict(items=self.items*2),dict(items=[self.items[0],'1:1']),
                        dict(items=self.items+['999:1']),dict(items=[self.items[0],f'{self.ids[1]}:9']),
                        dict(items=['bad']),dict(action='close'),dict(action='note'),dict(note=' '),
                        dict(note='x'*801),dict(due='2000-01-01'),dict(evidence='1')]:
            response=self.post(self.c,'/alerts/bulk',**{**data,**changes})
            self.assertEqual(response.status_code,400,changes)
        for q in ('?page=2','?state=watch','?q=stage8-0'):
            self.assertEqual(self.post(self.c,'/alerts/bulk'+q,**data).status_code,400)
        with self.app.app_context():
            for key in self.ids:
                a=db.session.get(Alert,key)
                self.assertEqual((a.state,a.revision,len(a.events)),('pending',1,0))
            self.assertFalse(Audit.query.filter_by(owner=self.owner,action='批量告警处置').first())

    def test_transitions(self):
        future=date.today()+timedelta(days=1)
        for i,(act,state) in enumerate([('confirm','watch'),('close','done'),('reopen','pending'),
                                        ('dismiss','false'),('reopen','pending')],1):
            data=dict(action=act,items=[f'{n}:{i}' for n in self.ids],note='处置依据'+str(i),
                      due=str(future) if act=='confirm' else '')
            r=self.post(self.c,'/alerts/bulk?q=stage8',**data)
            self.assertEqual(r.location,'/alerts?q=stage8')
            with self.app.app_context():
                for key in self.ids:
                    a=db.session.get(Alert,key)
                    self.assertEqual((a.state,a.revision,len(a.events)),(state,i+1,i))
                    self.assertEqual(a.due,future if i==1 else None)
                    self.assertEqual(a.record.sick,1)
                    self.assertEqual(a.events[-1].note,data['note'])
                self.assertEqual(Audit.query.filter_by(owner=self.owner,action='批量告警处置').count(),i)
        book=load_workbook(io.BytesIO(self.c.get('/alerts?export').data))
        self.assertIn('处置依据5',book.active.cell(2,9).value)
        self.assertIn(self.name,book.active.cell(2,9).value)

    def test_export_confidence(self):
        sheet=load_workbook(io.BytesIO(self.c.get('/records?export').data)).active
        self.assertIn('平均目标置信度',sheet.cell(1,sheet.max_column).value)
        self.assertEqual(sheet.cell(2,sheet.max_column).value,.85)

class Portable(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'项目'/'源码'
        self.root.mkdir(parents=True)
        env=patch.dict(os.environ,FARM_DATA='',LOCALAPPDATA=str(Path(tmp.name)/'本机'))
        env.start()
        self.addCleanup(env.stop)

    def test_readonly(self):
        probe=storage.probe
        def restricted(path):
            if self.root.parent in path.parents: raise PermissionError()
            probe(path)
        with patch.object(storage,'probe',restricted):
            local=storage.data_dir(self.root)
            self.assertEqual(local,storage.user_root(self.root)/'data')
            self.assertEqual(storage.log_dir(self.root),local.parent/'logs')
            with sqlite3.connect(local/'farm.sqlite') as conn:
                conn.execute('create table demo (id integer)')
            conn.close()
        self.assertEqual(storage.data_dir(self.root),local)

    def test_existing(self):
        folder=storage.data_dir(self.root)
        file=folder/'farm.sqlite'
        file.write_bytes(b'keep')
        with patch.object(storage,'probe',side_effect=PermissionError):
            with self.assertRaisesRegex(OSError,'已有数据'):
                storage.data_dir(self.root)
        self.assertEqual(file.read_bytes(),b'keep')
        self.assertFalse(storage.user_root(self.root).exists())

    def test_invalid_database(self):
        folder=storage.data_dir(self.root)
        file=folder/'farm.sqlite'
        file.write_bytes(b'')
        with self.assertRaisesRegex(OSError,'文件头异常'):
            storage.data_dir(self.root)
        self.assertFalse(storage.user_root(self.root).exists())

    def test_custom(self):
        f=self.root/'blocked'
        f.write_text('test')
        with patch.dict(os.environ,FARM_DATA=str(f)):
            with self.assertRaises(OSError): storage.data_dir(self.root)
        self.assertFalse((self.root/'data').exists())

    def test_server_binding(self):
        from contextlib import redirect_stderr
        with socket.socket() as busy, redirect_stderr(io.StringIO()):
            busy.bind(('127.0.0.1',0))
            busy.listen()
            port=busy.getsockname()[1]
            if port<65535:
                with storage.serve_local(lambda *args: [],port) as server:
                    self.assertGreater(server.server_port,port)
                    self.assertEqual(server.socket.getsockopt(socket.SOL_SOCKET,socket.SO_ACCEPTCONN),1)
                    self.assertEqual(server.server_address[0],'127.0.0.1')

    def test_port(self):
        with socket.socket() as busy:
            busy.bind(('127.0.0.1',0))
            busy.listen()
            port=busy.getsockname()[1]
            if port<65535:
                self.assertGreater(storage.available_port(port),port)
            with self.assertRaises(ValueError): storage.available_port(0)
