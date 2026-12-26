# -*- coding: utf-8 -*-
"""对每个候选视频抽 3 帧，用检测器数鸡，按数量排序输出"""
import glob, json, os, sys
import cv2
import numpy as np

sys.path.insert(0, r"D:\毕业设计\系统")
from ultralytics import YOLO

DET = r"D:\bishe_env\runs\detector_v1\weights\best.pt"
model = YOLO(DET)

rows = []
for p in sorted(glob.glob(r"D:\bishe_env\videos\batch\v_*.mp4")):
    cap = cv2.VideoCapture(p)
    n = int(cap.get(7))
    if n <= 0:
        cap.release(); continue
    counts = []
    for frac in (0.15, 0.5, 0.85):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * frac))
        ok, fr = cap.read()
        if not ok:
            continue
        r = model.predict(fr, conf=0.25, imgsz=640, device="cpu", verbose=False)[0]
        counts.append(len(r.boxes))
    cap.release()
    if counts:
        rows.append({"file": os.path.basename(p), "frames": n,
                     "counts": counts, "max": max(counts),
                     "avg": round(sum(counts) / len(counts), 1)})

rows.sort(key=lambda r: -r["max"])
print(f"{'视频':24s} {'帧数':>6s} {'三帧计数':>14s} {'最多':>5s} {'平均':>5s}")
print("-" * 62)
for r in rows:
    print(f"{r['file']:24s} {r['frames']:6d} {str(r['counts']):>14s} {r['max']:5d} {r['avg']:5.1f}")

json.dump(rows, open(r"D:\bishe_env\video_counts.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\n已保存 video_counts.json")
