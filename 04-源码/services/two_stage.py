# -*- coding: utf-8 -*-
"""
两阶段推理：YOLO 检测"鸡" -> 裁剪 -> 分类器判断健康/病鸡
================================================
相比单阶段直接检测两类，两阶段把"找目标"和"判断状态"拆开：
  - 检测器只需学"哪里是鸡"，精度高、漏检少
  - 分类器专注看单只鸡的羽毛/姿态/精神度，不受多目标干扰

接口与 services/detector.py 保持一致的返回结构，方便系统直接切换。
"""
import os
import time
from functools import lru_cache
from .motion_review import MotionReview
from .video_tracking import ClipTracker, sampled_video

import cv2
import numpy as np


def imread_unicode(path, flags=cv2.IMREAD_COLOR):
    try:
        data = np.fromfile(path, dtype=np.uint8)
        if data.size == 0:
            return None
        return cv2.imdecode(data, flags)
    except Exception:
        return None


class TwoStagePipeline:
    _inst = None

    def __new__(cls):
        if cls._inst is None:
            cls._inst = super().__new__(cls)
            cls._inst._det = None
            cls._inst._cls = None
            cls._inst._det_path = None
            cls._inst._cls_path = None
        return cls._inst

    # ---------- 加载 ----------
    def load(self, det_path, cls_path, det_fallback=None):
        from ultralytics import YOLO
        if self._det is None or self._det_path != det_path:
            p = det_path if os.path.exists(det_path) else det_fallback
            if not p or not os.path.exists(p):
                raise FileNotFoundError(f"检测模型不存在: {det_path}")
            self._det = YOLO(p)
            self._det_path = p
        if self._cls is None or self._cls_path != cls_path:
            if not os.path.exists(cls_path):
                raise FileNotFoundError(f"分类模型不存在: {cls_path}")
            self._cls = YOLO(cls_path)
            self._cls_path = cls_path

    @property
    def ready(self):
        return self._det is not None and self._cls is not None

    @property
    def det_path(self):
        return self._det_path

    @property
    def cls_path(self):
        return self._cls_path

    # ---------- 单图 ----------
    def detect_image(self, img_path, conf=0.25, iou=0.45, imgsz=640, pad=0.12, sick_thr=0.5):
        """sick_thr: 病鸡概率阈值（调优得出，低于此值判健康）"""
        img = imread_unicode(img_path)
        if img is None:
            raise ValueError(f"图片读取失败: {img_path}")
        t0 = time.time()
        det_res = self._det.predict(img, conf=conf, iou=iou, imgsz=imgsz,
                                    device="cpu", verbose=False)[0]
        h, w = img.shape[:2]
        crops, boxes = [], []
        for b in det_res.boxes:
            x1, y1, x2, y2 = [float(v) for v in b.xyxy[0].tolist()]
            bw, bh = x2 - x1, y2 - y1
            X1 = int(max(0, x1 - bw * pad)); Y1 = int(max(0, y1 - bh * pad))
            X2 = int(min(w, x2 + bw * pad)); Y2 = int(min(h, y2 + bh * pad))
            if X2 - X1 < 12 or Y2 - Y1 < 12:
                continue
            crops.append(img[Y1:Y2, X1:X2])
            boxes.append((x1, y1, x2, y2, float(b.conf)))

        objects = []
        if crops:
            # 分类器批量推理
            cls_res = self._cls.predict(crops, imgsz=224, device="cpu", verbose=False)
            names = self._cls.names if isinstance(self._cls.names, dict) else \
                {i: n for i, n in enumerate(self._cls.names)}
            for (x1, y1, x2, y2, dconf), r in zip(boxes, cls_res):
                probs = r.probs
                data = probs.data.cpu().numpy()
                # 找到 sick 类索引，用概率阈值判定（而非 argmax），支持召回优先
                sick_idx = None
                for k, v in names.items():
                    if "sick" in str(v).lower():
                        sick_idx = k
                        break
                if sick_idx is not None and sick_idx < len(data):
                    p_sick = float(data[sick_idx])
                    label = "sick_chicken" if p_sick >= sick_thr else "healthy_chicken"
                    cconf = p_sick if label == "sick_chicken" else 1 - p_sick
                else:
                    idx = int(probs.top1)
                    label = "sick_chicken" if "sick" in str(names[idx]).lower() else "healthy_chicken"
                    cconf = float(probs.top1conf)
                objects.append({
                    "label": label,
                    "confidence": round(cconf, 4),
                    "det_conf": round(dconf, 4),
                    "x1": x1, "y1": y1, "x2": x2, "y2": y2,
                })
        elapsed = int((time.time() - t0) * 1000)
        annotated = self.draw(img.copy(), objects)
        return annotated, objects, elapsed

    # ---------- 视频（两阶段 + ByteTrack 跟踪）----------
    def detect_video(self, video_path, out_path, conf=0.25, iou=0.45, imgsz=640,
                     frame_step=2, max_frames=None, sick_thr=0.5, pad=0.12,
                     recheck_every=15, progress_cb=None, tracker=None):
        """
        逐帧：YOLO+ByteTrack 检测跟踪 -> 按 track_id 裁剪 -> 分类器判健康状态 -> 写回视频

        关键优化：同一个 track_id 不每帧都送分类器（CPU 上省一半时间），
        只在新 ID 出现时分类，之后每 recheck_every 次复检一次并多数投票。

        frame_step: 每隔几帧做一次检测（其余帧沿用上次结果），CPU 加速用
        返回 (统计 dict, 耗时秒)
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"视频打开失败: {video_path}")
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        frame_step = max(1, frame_step)
        try:
            tracking = ClipTracker(tracker, conf, fps, frame_step)
            evidence = MotionReview(w, fps, frame_step)
            writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
            if not writer.isOpened():
                raise ValueError("视频输出文件无法写入")
        except Exception:
            cap.release()
            raise

        try:
            names = self._cls.names if isinstance(self._cls.names, dict) else \
                {i: n for i, n in enumerate(self._cls.names)}
            sick_idx = None
            for k, v in names.items():
                if "sick" in str(v).lower():
                    sick_idx = k
                    break

            t0 = time.time()
            frame_idx = 0
            paths = {}
            last_objects = []
            peak_total = peak_sick = peak_healthy = 0
            sum_healthy = sum_sick = 0
            sampled = 0
            infer_times = []

            track_state = {}      # tid -> {"votes": [...], "seen": 0}
            seen_ids = set()

            stream = sampled_video(cap, self._det, tracking, frame_step, max_frames, iou, imgsz)
            for frame_idx, frame, tracked, duration in stream:
                if tracked is not None:
                    infer_times.append(duration)
                    sampled += 1
                    crops, meta = [], []
                    for (x1, y1, x2, y2), tid, score, secondary in tracked:
                        bw, bh = x2 - x1, y2 - y1
                        X1 = int(max(0, x1 - bw * pad)); Y1 = int(max(0, y1 - bh * pad))
                        X2 = int(min(w, x2 + bw * pad)); Y2 = int(min(h, y2 + bh * pad))
                        if X2 - X1 < 12 or Y2 - Y1 < 12:
                            continue
                        st = track_state.get(tid)
                        if secondary and not st:
                            continue
                        need_cls = not secondary
                        if st is not None and not secondary:
                            st["seen"] += 1
                            need_cls = st["seen"] % max(recheck_every, 1) == 0
                        if need_cls:
                            crops.append(frame[Y1:Y2, X1:X2])
                        meta.append({"box": (x1, y1, x2, y2), "tid": tid,
                                     "det_conf": score, "secondary": secondary, "need_cls": need_cls})

                    # 只对新目标 / 到期复检目标做分类
                    if crops:
                        cls_res = self._cls.predict(crops, imgsz=224, device="cpu", verbose=False)
                        ci = 0
                        for m in meta:
                            if not m["need_cls"]:
                                continue
                            r = cls_res[ci]; ci += 1
                            data = r.probs.data.cpu().numpy()
                            if sick_idx is not None and sick_idx < len(data):
                                p_sick = float(data[sick_idx])
                                vote = ("sick_chicken", p_sick) if p_sick >= sick_thr else ("healthy_chicken", 1 - p_sick)
                            else:
                                idx = int(r.probs.top1)
                                vote = ("sick_chicken" if "sick" in str(names[idx]).lower()
                                        else "healthy_chicken", float(r.probs.top1conf))
                            m["vote"] = vote
                            if m["tid"] >= 0:
                                st = track_state.setdefault(m["tid"], {"votes": [], "seen": 0})
                                st["votes"].append(vote)
                                if len(st["votes"]) > 5:
                                    st["votes"] = st["votes"][-5:]

                    objs = []
                    for m in meta:
                        tid = m["tid"]
                        if tid >= 0:
                            seen_ids.add(tid)
                            votes = track_state.get(tid, {}).get("votes") or []
                            if votes:
                                # 多数投票：仅在严格多数时判异常
                                ns = sum(1 for v in votes if v[0] == "sick_chicken")
                                label = "sick_chicken" if ns > len(votes) - ns else "healthy_chicken"
                                conf_v = max((v[1] for v in votes if v[0] == label), default=0.0)
                            else:
                                label, conf_v = "healthy_chicken", 0.0
                        else:
                            label, conf_v = m.get("vote", ("healthy_chicken", 0.0))
                        objs.append({
                            "label": label, "confidence": round(float(conf_v), 4),
                            "det_conf": round(m["det_conf"], 4), "track_id": tid,
                            "secondary": m["secondary"],
                            "x1": m["box"][0], "y1": m["box"][1],
                            "x2": m["box"][2], "y2": m["box"][3],
                        })

                    evidence.observe(frame, frame_idx, objs)
                    for obj in objs:
                        if obj['track_id'] >= 0:
                            paths.setdefault(str(obj['track_id']), []).append([
                                frame_idx, round((obj['x1'] + obj['x2']) / 2, 1),
                                round((obj['y1'] + obj['y2']) / 2, 1)])
                    last_objects = objs
                    healthy = sum(1 for o in objs if o["label"] == "healthy_chicken")
                    sick = sum(1 for o in objs if o["label"] == "sick_chicken")
                    peak_total = max(peak_total, len(objs))
                    peak_sick = max(peak_sick, sick)
                    peak_healthy = max(peak_healthy, healthy)
                    sum_healthy += healthy
                    sum_sick += sick

                frame = self.draw(frame, last_objects, show_id=True)
                cv2.putText(frame, f"frame {frame_idx}/{total}", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                writer.write(frame)
                if progress_cb and frame_idx % 30 == 0:
                    progress_cb(frame_idx, total)

        finally:
            cap.release()
            writer.release()
        elapsed = time.time() - t0

        # 每个 track_id 汇总成一条记录（用于入库明细）
        track_objs = []
        for tid, st in track_state.items():
            votes = st.get("votes") or []
            if not votes:
                continue
            ns = sum(1 for v in votes if v[0] == "sick_chicken")
            label = "sick_chicken" if ns > len(votes) - ns else "healthy_chicken"
            conf_v = max((v[1] for v in votes if v[0] == label), default=0.0)
            track_objs.append({
                "label": label, "confidence": round(float(conf_v), 4),
                "track_id": tid, "x1": 0, "y1": 0, "x2": 0, "y2": 0,
            })

        stats = {
            "frames": frame_idx,
            "sampled_frames": sampled,
            "peak_total": peak_total,
            "peak_sick": peak_sick,
            "peak_healthy": peak_healthy,
            "avg_healthy": round(sum_healthy / max(sampled, 1), 1),
            "avg_sick": round(sum_sick / max(sampled, 1), 1),
            "unique_ids": len(seen_ids),
            "avg_infer_ms": int(np.mean(infer_times) * 1000) if infer_times else 0,
            "elapsed_s": round(elapsed, 1),
            "_objects": track_objs,
            "motion": dict(width=w, height=h, fps=fps, paths=paths, **evidence.summary()),
        }
        return stats, elapsed

    # ---------- 绘制 ----------
    @staticmethod
    @lru_cache(maxsize=1)
    def _font():
        from PIL import ImageFont
        import os as _os
        from config import Config as _Cfg
        # 字体：包内 resources/fonts/msyh.ttc → 系统字体 → 英文兜底（便携关键点）
        font = None
        _fp = getattr(_Cfg, "FONT_PATH", "") or ""
        if _fp and _os.path.exists(_fp):
            try:
                font = ImageFont.truetype(_fp, 18)
            except Exception:
                font = None
        if font is None:
            for _name in ("msyh.ttc", "simhei.ttf", "arial.ttf"):
                try:
                    font = ImageFont.truetype(_name, 18)
                    break
                except Exception:
                    continue
        if font is None:
            font = ImageFont.load_default()

        return font

    @staticmethod
    @lru_cache(maxsize=256)
    def _badge(text, color):
        from PIL import Image, ImageDraw
        font = TwoStagePipeline._font()
        x, y, u, v = font.getbbox(text)
        tile = Image.new('RGB', (u - x + 8, v - y + 8), color)
        ImageDraw.Draw(tile).text((4 - x, 4 - y), text, font=font, fill='white')
        return cv2.cvtColor(np.asarray(tile), cv2.COLOR_RGB2BGR)

    @staticmethod
    def draw(img, objects, show_id=False):
        """Draw in BGR and rasterize only the small reusable text badges."""
        h, w = img.shape[:2]
        for o in objects:
            healthy = o["label"] == "healthy_chicken"
            color = (104, 127, 91) if healthy else (63, 85, 180)
            tag = "健康" if healthy else "病鸡"
            tid = o.get("track_id", -1)
            prefix = f"#{tid} " if show_id and tid >= 0 else ""
            text = f'{prefix}{tag} {o["confidence"]:.2f}'
            if o.get("secondary"):
                color, text = (151, 101, 23), f"#{tid} 续跟"
            x, y = int(o["x1"]), int(o["y1"])
            cv2.rectangle(img, (x, y), (int(o["x2"]), int(o["y2"])), color[::-1], 3)
            badge = TwoStagePipeline._badge(text, color)
            bh, bw = badge.shape[:2]
            top = max(0, min(h - bh, y - bh))
            left = max(0, min(w - bw, x))
            img[top:top+bh, left:left+bw] = badge[:h, :w]
        return img


two_stage = TwoStagePipeline()
