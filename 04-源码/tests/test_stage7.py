"""Browser playback must preserve the original and respect owner boundaries."""
import unittest
import shutil
import cv2
import numpy as np
import test_workspace
from config import DATA,ROOT
from models import db,capture,Account
from vision import playback,preview_path

class VideoPreview(unittest.TestCase):
    login=test_workspace.Workspace.login
    post=test_workspace.Workspace.post

    @classmethod
    def setUpClass(cls):
        assert str(DATA)==test_workspace.TMP.name
        cls.app=test_workspace.create_app()
        cls.app.config['TESTING']=True

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():db.engine.dispose()

    def test_compatible_mp4(self):
        src=DATA/'media/compatible.mp4'
        shutil.copyfile(ROOT/'demo/sample.mp4',src)
        self.assertEqual(playback(src,60),src)
        self.assertFalse(preview_path(src).exists())

    def test_preview_lifecycle(self):
        c=self.login()
        other=self.login('preview_user','password9',True)
        src=DATA/'media/preview-fixture.mp4'
        out=preview_path(src)
        writer=cv2.VideoWriter(str(src),cv2.VideoWriter_fourcc(*'mp4v'),10,(96,64))
        try:
            self.assertTrue(writer.isOpened())
            for i in range(20):writer.write(np.full((64,96,3),10*i,np.uint8))
        finally:writer.release()
        before=src.read_bytes()
        with self.app.app_context():
            owner=Account.query.filter_by(login='demo').one().id
            record=capture(owner,None,'preview.mp4','video',src.name,'preview-output.mp4',
                           dict(objects=[],mode='two',conf=.25,ms=1,peak=0,frames=12))
            db.session.commit()
            key=record.id
        url=f'/media/{key}/src'
        self.assertEqual(other.get(url).status_code,404)
        self.assertFalse(out.exists())
        with c.get(url+'?download') as r:self.assertEqual(r.data,before)
        self.assertFalse(out.exists())
        with c.get(url) as r:
            self.assertEqual(r.status_code,200)
            self.assertIn(b'avc1',r.data)
        self.assertEqual(src.read_bytes(),before)
        cap=cv2.VideoCapture(str(out))
        try:self.assertEqual(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),12)
        finally:cap.release()
        stamp=out.stat().st_mtime_ns
        with c.get(url,headers={'Range':'bytes=0-31'}) as r:
            self.assertEqual(r.status_code,206)
            self.assertEqual(r.data,out.read_bytes()[:32])
        self.assertEqual(out.stat().st_mtime_ns,stamp)
        self.assertEqual(other.get(url).status_code,404)
        self.assertEqual(self.post(c,f'/record/{key}',delete=1).status_code,302)
        self.assertFalse(out.exists())
        self.assertFalse(src.exists())
