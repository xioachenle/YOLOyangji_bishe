"""Compact evidence for low-displacement review. No image patches are persisted."""
from math import hypot

import cv2
import numpy as np


def looks_static(mean_delta, changed_ratio):
    # A review cue only. Low contrast and resting birds can look static as well.
    return mean_delta < 0.45 or changed_ratio < 0.001


class MotionReview:
    def __init__(self, width, fps, step):
        self.radius = width * .015
        self.fps = fps
        self.step = step
        self.period = step * max(1, round(fps / (4 * step)))
        self.active = {}
        self.best = {}
        self.weak_frames = {}

    def _finish(self, tid, s):
        duration = (s['end'] - s['start']) / self.fps
        if round(duration, 2) < 5:
            return
        count = s['pairs']
        mean_delta = s['delta'] / count if count else None
        changed = s['changed'] / count if count else None
        flag = count >= 8 and looks_static(mean_delta, changed)
        event = dict(start=s['start'], end=s['end'], seconds=round(duration, 2),
                     pairs=count, mean_delta=mean_delta, changed=changed,
                     static=flag, weak=s['weak'])
        # A longer static-looking interval cannot mask a separate moving subject.
        previous = self.best.get(tid)
        if previous is None or (not flag, event['seconds']) > (not previous['static'], previous['seconds']):
            self.best[tid] = event

    def observe(self, frame, number, objects):
        seen = set()
        for o in objects:
            if o['track_id'] < 0:
                continue
            tid = str(o['track_id'])
            # Continuity evidence alone cannot sustain a behavioural alert.
            if o.get('secondary'):
                self.weak_frames.setdefault(tid, []).append(number)
                continue
            seen.add(tid)
            x, y, u, v = (o[key] for key in ('x1', 'y1', 'x2', 'y2'))
            cx, cy = round((x + u) / 2, 1), round((y + v) / 2, 1)
            s = self.active.get(tid)
            if s and (number - s['end'] != self.step or
                      hypot(cx - s['cx'], cy - s['cy']) > self.radius):
                self._finish(tid, s)
                s = None
            if not s:
                dx, dy = .15 * (u - x), .15 * (v - y)
                s = dict(start=number, cx=cx, cy=cy, pairs=0, delta=0., changed=0.,
                         roi=(int(x+dx), int(y+dy), int(u-dx), int(v-dy)), weak=0)
                self.active[tid] = s
            s['end'] = number
            if (number - s['start']) % self.period:
                continue
            # A fixed ROI prevents box jitter from simulating motion in the image.
            a, b, c, d = s['roi']
            if c <= a or d <= b:
                continue
            small = cv2.resize(frame[b:d, a:c], (24, 24), interpolation=cv2.INTER_AREA)
            patch = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (3, 3), 0)
            if 'last' in s:
                diff = cv2.absdiff(patch, s['last'])
                s['delta'] += float(diff.mean())
                s['changed'] += float((diff >= 12).mean())
                s['pairs'] += 1
            s['last'] = patch
        for tid in self.active.keys() - seen:
            self._finish(tid, self.active.pop(tid))

    def summary(self):
        for tid, s in self.active.items():
            self._finish(tid, s)
        self.active.clear()
        return dict(review=self.best, secondary=self.weak_frames, step=self.step)
