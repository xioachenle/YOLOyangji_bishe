# -*- coding: utf-8 -*-
"""把超出图片边界的标注点夹紧到 [0, W]/[0, H]，并备份原文件"""
import glob, json, os, shutil

IMG = r"D:\毕业设计\dataset\raw\images"
BAK = os.path.join(IMG, "_json_backup")
os.makedirs(BAK, exist_ok=True)

fixed = 0
for j in sorted(glob.glob(os.path.join(IMG, "*.json"))):
    d = json.load(open(j, encoding="utf-8"))
    W, H = d.get("imageWidth", 0), d.get("imageHeight", 0)
    changed = False
    for s in d.get("shapes", []):
        pts = s.get("points", [])
        new = [[min(max(float(p[0]), 0.0), float(W)), min(max(float(p[1]), 0.0), float(H))] for p in pts]
        if any(abs(a[0] - b[0]) > 1e-6 or abs(a[1] - b[1]) > 1e-6 for a, b in zip(pts, new)):
            s["points"] = new
            changed = True
    if changed:
        name = os.path.basename(j)
        shutil.copy2(j, os.path.join(BAK, name))
        with open(j, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        fixed += 1
        print("修正:", name)

print(f"共修正 {fixed} 个文件，原文件备份在 {BAK}")
