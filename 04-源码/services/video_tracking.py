"""Per-clip ByteTrack with bounded, secondary-only low-score associations."""
from types import SimpleNamespace

import numpy as np


def sampled_video(cap, detector, tracker, step, limit, iou, imgsz):
    """Batch detection only. Feed original frames to the tracker in order."""
    from time import perf_counter

    width, height = cap.get(3), cap.get(4)
    batch = min(6, max(1, int(32_000_000 / max(1, width * height * step))))
    number = 0
    while True:
        frames = []
        for _ in range(batch * step):
            if limit and number + len(frames) >= limit:
                break
            ok, image = cap.read()
            if not ok:
                break
            frames.append(image)
        if not frames:
            return
        start = perf_counter()
        results = detector.predict(frames[::step], conf=tracker.floor, iou=iou, imgsz=imgsz,
                                   rect=True, device='cpu', verbose=False)
        per_frame = (perf_counter() - start) / len(results)
        for i, frame in enumerate(frames):
            number += 1
            if i % step:
                yield number, frame, None, 0
            else:
                start = perf_counter()
                tracked = tracker.update(results[i // step].boxes)
                yield number, frame, tracked, per_frame + perf_counter() - start
        if len(frames) < batch * step:
            return


class ClipTracker:
    def __init__(self, tracker, conf, fps, step, *, rescue=True):
        from ultralytics.trackers.byte_tracker import BYTETracker
        from ultralytics.utils import YAML
        from ultralytics.utils.checks import check_yaml

        cfg = SimpleNamespace(**YAML.load(check_yaml(tracker or 'bytetrack.yaml')))
        if cfg.tracker_type != 'bytetrack':
            raise ValueError('两阶段视频需使用 ByteTrack 配置')
        self.tracker = BYTETracker(cfg)
        self.high = max(float(conf), cfg.track_high_thresh, cfg.new_track_thresh)
        # Never override a stricter user setting. Low scores cannot start an ID.
        self.floor = min(conf, cfg.track_low_thresh) if rescue and conf == cfg.track_high_thresh else conf
        self.max_weak = max(1, int(0.4 * fps / step))
        self.previous = {}

    def _candidates(self, boxes):
        strong = boxes.conf >= self.high
        if not self.previous or strong.all():
            return boxes[strong]
        # Reject ambiguous matches in a crowd and stops longer than 0.4 seconds.
        prev = np.array([b for b, _ in self.previous.values()])
        weak = boxes.xyxy[~strong]
        lo = np.maximum(weak[:, None, :2], prev[None, :, :2])
        hi = np.minimum(weak[:, None, 2:], prev[None, :, 2:])
        intersection = np.maximum(0, hi - lo).prod(axis=2)
        area = (prev[:, 2:] - prev[:, :2]).prod(axis=1)
        other = (weak[:, 2:] - weak[:, :2]).prod(axis=1)
        iou = intersection / np.maximum(1, area + other[:, None] - intersection)
        eligible = np.array([n < self.max_weak for _, n in self.previous.values()])
        keep = strong.copy()
        keep[~strong] = ((iou >= 0.55) & eligible).any(axis=1) & ((iou >= 0.35).sum(axis=1) == 1)
        return boxes[keep]

    def update(self, boxes):
        """Return clipped xyxy, track ID, confidence and secondary-match flag."""
        boxes = boxes.cpu().numpy()
        selected = self._candidates(boxes[boxes.conf >= self.floor])
        tracks = self.tracker.update(selected)
        h, w = boxes.orig_shape
        current = {}
        result = []
        for x, y, u, v, tid, score, cls, index in tracks:
            tid = int(tid)
            weak = score < self.high
            if weak and (tid not in self.previous or self.previous[tid][1] >= self.max_weak):
                continue
            xyxy = (max(0., float(x)), max(0., float(y)), min(w, float(u)), min(h, float(v)))
            if xyxy[0] >= xyxy[2] or xyxy[1] >= xyxy[3]:
                continue
            current[tid] = (xyxy, self.previous[tid][1] + 1 if weak else 0)
            result.append((xyxy, tid, float(score), bool(weak)))
        self.previous = current
        return result
