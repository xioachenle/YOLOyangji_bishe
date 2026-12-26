# -*- coding: utf-8 -*-
"""分类器分类别表现：在验证集上统计 healthy / sick 的准确率与召回"""
import glob, os
import numpy as np
from ultralytics import YOLO

CLS = r"D:\bishe_env\runs\classifier_v1\weights\best.pt"
VAL = r"D:\bishe_env\stage2_bal\val"
m = YOLO(CLS)

stats = {}
for cls in ("healthy", "sick"):
    files = glob.glob(os.path.join(VAL, cls, "*.jpg"))
    correct = 0
    confs = []
    for f in files:
        r = m.predict(f, imgsz=224, device="cpu", verbose=False)[0]
        pred = m.names[int(r.probs.top1)]
        confs.append(float(r.probs.top1conf))
        if pred == cls:
            correct += 1
    stats[cls] = {"n": len(files), "correct": correct,
                  "acc": correct / max(len(files), 1),
                  "avg_conf": float(np.mean(confs)) if confs else 0}

print("=== 分类器分类别表现（验证集）===")
for cls, s in stats.items():
    label = "健康鸡" if cls == "healthy" else "病鸡"
    print(f"{label:<6} 样本 {s['n']:>4} | 判对 {s['correct']:>4} | 准确率 {s['acc']*100:5.1f}% | 平均置信度 {s['avg_conf']:.3f}")

# 反向：把病鸡判成健康的比例
false_healthy = stats["sick"]["n"] - stats["sick"]["correct"]
print(f"\n病鸡被判成健康鸡: {false_healthy}/{stats['sick']['n']} = {false_healthy/max(stats['sick']['n'],1)*100:.1f}%")
print(f"（单阶段时这个数字是 52%，两阶段方案的核心改进点）")
