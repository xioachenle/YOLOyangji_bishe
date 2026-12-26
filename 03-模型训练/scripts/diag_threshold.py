# -*- coding: utf-8 -*-
"""两阶段在不同阈值下的端到端表现（全量 179 张验证集）"""
import glob, json, os, sys, time
sys.path.insert(0, r"D:\毕业设计\系统")
from services.two_stage import two_stage

DET = r"D:\bishe_env\runs\detector_v1\weights\best.pt"
CLS = r"D:\bishe_env\runs\classifier_v2\weights\best.pt"
two_stage.load(DET, CLS)

def iou(a, b):
    ax1, ay1, ax2, ay2 = a; bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2-ix1), max(0, iy2-iy1)
    inter = iw*ih
    ua = (ax2-ax1)*(ay2-ay1) + (bx2-bx1)*(by2-by1) - inter
    return inter/ua if ua > 0 else 0

imgs = sorted(glob.glob(r"D:\bishe_env\stage1_ds\images\val\*.jpg"))
gts_all = {}
for p in imgs:
    stem = os.path.splitext(os.path.basename(p))[0]
    j = os.path.join(r"D:\毕业设计\dataset\raw\images", stem + ".json")
    if not os.path.exists(j):
        continue
    d = json.load(open(j, encoding="utf-8"))
    g = []
    for s in d["shapes"]:
        xs = [q[0] for q in s["points"]]; ys = [q[1] for q in s["points"]]
        g.append((min(xs), min(ys), max(xs), max(ys),
                  "healthy_chicken" if s["label"] == "healthy_chicken" else "sick_chicken"))
    gts_all[p] = g

print(f"验证集 {len(gts_all)} 张，逐阈值扫描（每轮全量推理）\n")
print(f"{'阈值':>6s} {'病鸡召回':>10s} {'健康召回':>10s} {'误报数':>8s} {'误报率':>8s}")
print("-" * 50)

for thr in [0.10, 0.15, 0.20, 0.25, 0.30]:
    sick_t = sick_ok = h_t = h_ok = fp = 0
    for p, gts in gts_all.items():
        _, objs, _ = two_stage.detect_image(p, conf=0.25, sick_thr=thr)
        preds = [(o["x1"], o["y1"], o["x2"], o["y2"], o["label"]) for o in objs]
        used = set()
        for g in gts:
            if g[4] == "sick_chicken": sick_t += 1
            else: h_t += 1
            bi, bv = -1, 0
            for i, pr in enumerate(preds):
                if i in used: continue
                v = iou(g[:4], pr[:4])
                if v > bv: bv, bi = v, i
            if bv >= 0.5:
                used.add(bi)
                if preds[bi][4] == g[4]:
                    if g[4] == "sick_chicken": sick_ok += 1
                    else: h_ok += 1
                elif g[4] == "healthy_chicken" and preds[bi][4] == "sick_chicken":
                    fp += 1
    print(f"{thr:>6.2f} {sick_ok/sick_t*100:>9.1f}% {h_ok/h_t*100:>9.1f}% {fp:>8d} {fp/h_t*100:>7.1f}%")
