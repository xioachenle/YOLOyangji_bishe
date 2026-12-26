"""Motion, association and view regressions, sharing the isolated test database."""
import unittest
import numpy as np
from test_system import TMP, create_app
from config import DATA, WEIGHTS
from models import db, Motion
from services.video_tracking import ClipTracker
from services.motion_review import MotionReview


def box(weak=False, dx=0):
    return dict(track_id=1, x1=10+dx, y1=10, x2=60+dx, y2=65, secondary=weak)


def evidence(n=51, change=False, gap=None, weak=None, shift=False):
    tracker = MotionReview(200, 20, 2)
    for i in range(n):
        image = np.full((100, 200, 3), 190 if change and (i//2)%2 else 30, np.uint8)
        objects = [] if i==gap else [box(i==weak, 4 if shift and i==25 else 0)]
        tracker.observe(image, i*2+1, objects)
    return tracker.summary()


class VideoTests(unittest.TestCase):
    def test_static_or_moving(self):
        self.assertTrue(evidence()['review']['1']['static'])
        self.assertFalse(evidence(change=True)['review']['1']['static'])
        self.assertFalse(evidence(n=50)['review'])

    def test_missing_weak_and_radius_reset(self):
        self.assertFalse(evidence(gap=25)['review'])
        self.assertFalse(evidence(shift=True)['review'])
        partial = evidence(weak=25)
        self.assertEqual(partial['secondary'], {'1':[51]})
        self.assertFalse(partial['review'])

    def test_strong_threshold_and_weak_timeout(self):
        from ultralytics.engine.results import Boxes
        def sample(conf):
            return Boxes(np.array([[10,10,60,65,conf,0]],np.float32),(100,200))
        path = str(WEIGHTS/'bytetrack_chicken.yaml')
        tracker = ClipTracker(path,.25,20,2)
        self.assertEqual(tracker.update(sample(.18)), [])
        tracker = ClipTracker(path,.25,20,2)
        first = tracker.update(sample(.85))[0]
        for _ in range(4):
            o = tracker.update(sample(.18))[0]
            self.assertTrue(o[-1])
            self.assertEqual(o[1],first[1])
        self.assertEqual(tracker.update(sample(.18)), [])
        custom = ClipTracker(path,.5,20,2)
        self.assertTrue(custom.update(sample(.85)))
        self.assertFalse(custom.update(sample(.45)))

    def test_empty_frame_and_ambiguous_overlap(self):
        from ultralytics.engine.results import Boxes
        t = ClipTracker(str(WEIGHTS/'bytetrack_chicken.yaml'),.25,20,2)
        b = Boxes(np.array([[10,10,60,65,.85,0],[20,10,70,65,.85,0]],np.float32),(100,200))
        self.assertEqual(len(t.update(b)),2)
        weak = Boxes(np.array([[12,10,62,65,.18,0]],np.float32),(100,200))
        self.assertFalse(t.update(weak))
        self.assertFalse(t.update(Boxes(np.empty((0,6),np.float32),(100,200))))

    def test_new_and_legacy_pages(self):
        self.assertEqual(str(DATA),TMP.name)
        app=create_app()
        app.config['TESTING']=True
        with app.app_context():
            client=app.test_client()
            client.get('/login')
            with client.session_transaction() as s: token=s['csrf']
            client.post('/login',data=dict(login='demo',password='demo123',csrf=token))
            client.get('/')
            rec=db.session.get(Motion,4)
            original=rec.data
            try:
                plain=dict(width=200,height=100,fps=20,paths={'1':[[f,35,37.5] for f in range(1,102,2)]})
                for extras,title in [({},'历史记录仅有中心坐标'),(evidence(),'疑似静物'),(evidence(change=True),'低位移待回看')]:
                    rec.data={**plain,**extras}
                    db.session.commit()
                    html=client.get('/tracks?record=4').text
                    self.assertIn(title,html)
                    self.assertEqual('data-jump="1"' in html,bool(extras))
                    if extras:self.assertIn('0.00 – 5.00',html)
            finally:
                rec.data=original
                db.session.commit()
                db.engine.dispose()
