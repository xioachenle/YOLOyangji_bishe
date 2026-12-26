# -*- coding: utf-8 -*-
"""
检测服务：YOLOv8 推理封装
- 单图检测、视频逐帧检测
- 中文路径安全（cv2.imread 在 Windows 下读不了中文路径，统一走 imdecode）
- 模型懒加载，全局单例
"""
import os
import time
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


def imwrite_unicode(path, img, quality=92):
    ext = "." + path.rsplit(".", 1)[-1].lower()
    params = [cv2.IMWRITE_JPEG_QUALITY, quality] if ext in (".jpg", ".jpeg") else []
    ok, buf = cv2.imencode(ext, img, params)
    if not ok:
        return False
    buf.tofile(path)
    return True


class Detector:
    _instance = None
    _model = None
    _model_path = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    # ---------- 模型加载 ----------
    def load(self, model_path, fallback=None):
        if self._model is not None and self._model_path == model_path:
            return self._model
        from ultralytics import YOLO
        path = model_path if os.path.exists(model_path) else fallback
        if not path or not os.path.exists(path):
            raise FileNotFoundError(f"模型不存在: {model_path}（备用 {fallback} 也不存在）")
        self._model = YOLO(path)
        self._model_path = path
        return self._model

    @property
    def model(self):
        return self._model

    @property
    def model_path(self):
        return self._model_path

    # ---------- 单图 ----------
    def detect_image(self, img_path, conf=0.25, iou=0.45, imgsz=640):
        """返回 (标注图 BGR, 目标列表, 耗时ms)"""
        img = imread_unicode(img_path)
        if img is None:
            raise ValueError(f"图片读取失败: {img_path}")
        t0 = time.time()
        res = self._model.predict(img, conf=conf, iou=iou, imgsz=imgsz,
                                  device="cpu", verbose=False)[0]
        elapsed = int((time.time() - t0) * 1000)
        objects = self._to_objects(res)
        annotated = self._draw(img.copy(), objects, res.names)
        return annotated, objects, elapsed

    # ---------- 视频 ----------
    def detect_video(self, video_path, out_path, conf=0.25, iou=0.45,
                     imgsz=640, frame_step=3, max_frames=None, progress_cb=None):
        """
        逐帧检测并写出标注视频。
        frame_step: 每隔几帧检测一次（其余帧沿用上次结果），CPU 上加速用
        返回 (统计 dict, 耗时秒)
        """
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"视频打开失败: {video_path}")
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        writer = cv2.VideoWriter(out_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

        t0 = time.time()
        frame_idx = 0
        last_objects = []
        peak_total = peak_sick = 0
        representative = []
        sum_healthy = sum_sick = 0
        sampled = 0
        fps_counter = []

        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame_idx += 1
            if max_frames and frame_idx > max_frames:
                break
            if (frame_idx - 1) % max(frame_step, 1) == 0:
                ts = time.time()
                res = self._model.predict(frame, conf=conf, iou=iou, imgsz=imgsz,
                                          device="cpu", verbose=False)[0]
                fps_counter.append(time.time() - ts)
                last_objects = self._to_objects(res)
                names = res.names
                sampled += 1
                healthy = sum(1 for o in last_objects if o["label"] == "healthy_chicken")
                sick = sum(1 for o in last_objects if o["label"] == "sick_chicken")
                if (sick, len(last_objects)) > (peak_sick, len(representative)):
                    representative = last_objects
                peak_total = max(peak_total, len(last_objects))
                peak_sick = max(peak_sick, sick)
                sum_healthy += healthy
                sum_sick += sick
            frame = self._draw(frame, last_objects, {i: n for i, n in enumerate(["healthy_chicken", "sick_chicken"])})
            cv2.putText(frame, f"frame {frame_idx}/{total}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            writer.write(frame)
            if progress_cb and frame_idx % 30 == 0:
                progress_cb(frame_idx, total)

        cap.release()
        writer.release()
        elapsed = time.time() - t0
        stats = {
            "frames": frame_idx,
            "sampled_frames": sampled,
            "peak_total": peak_total,
            "peak_sick": peak_sick, "representative": representative,
            "avg_healthy": round(sum_healthy / max(sampled, 1), 1),
            "avg_sick": round(sum_sick / max(sampled, 1), 1),
            "avg_infer_ms": int(np.mean(fps_counter) * 1000) if fps_counter else 0,
            "elapsed_s": round(elapsed, 1),
        }
        return stats, elapsed

    # ---------- 内部 ----------
    @staticmethod
    def _to_objects(result):
        objs = []
        names = result.names
        for b in result.boxes:
            cls_id = int(b.cls)
            objs.append({
                "label": names[cls_id],
                "confidence": round(float(b.conf), 4),
                "x1": float(b.xyxy[0][0]), "y1": float(b.xyxy[0][1]),
                "x2": float(b.xyxy[0][2]), "y2": float(b.xyxy[0][3]),
            })
        return objs

    @staticmethod
    def _draw(img, objects, names):
        for o in objects:
            color = (104, 127, 91) if o["label"] == "healthy_chicken" else (63, 85, 180)
            p1 = (int(o["x1"]), int(o["y1"]))
            p2 = (int(o["x2"]), int(o["y2"]))
            cv2.rectangle(img, p1, p2, color, 2)
            text = f'{o["label"].replace("_chicken", "")} {o["confidence"]:.2f}'
            (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(img, (p1[0], p1[1] - th - 6), (p1[0] + tw + 4, p1[1]), color, -1)
            cv2.putText(img, text, (p1[0] + 2, p1[1] - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        return img


detector = Detector()

