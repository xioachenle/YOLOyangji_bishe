# -*- coding: utf-8 -*-
"""标注可视化抽查：把标签框画到图上，人工检查标注质量
用法：python visualize_labels.py --root . --split val --limit 20
输出：<root>/vis/<split>/*.jpg
"""
import argparse, os
import cv2
from imgio import imread, imwrite

IMG_EXT = {".jpg", ".jpeg", ".png"}
COLORS = [(60, 200, 60), (40, 40, 220), (220, 160, 40), (200, 40, 200), (40, 200, 220)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--split", default="val")
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--classes", nargs="*", default=None)
    args = ap.parse_args()

    idir = os.path.join(args.root, "images", args.split)
    ldir = os.path.join(args.root, "labels", args.split)
    odir = os.path.join(args.root, "vis", args.split)
    os.makedirs(odir, exist_ok=True)

    imgs = sorted(f for f in os.listdir(idir) if os.path.splitext(f)[1].lower() in IMG_EXT)[:args.limit]
    n = 0
    for f in imgs:
        img = imread(os.path.join(idir, f))
        if img is None:
            continue
        h, w = img.shape[:2]
        lp = os.path.join(ldir, os.path.splitext(f)[0] + ".txt")
        if os.path.exists(lp):
            with open(lp, encoding="utf-8", errors="ignore") as fh:
                for line in fh:
                    p = line.split()
                    if len(p) != 5:
                        continue
                    c = int(float(p[0]))
                    cx, cy, bw, bh = map(float, p[1:])
                    x1, y1 = int((cx - bw / 2) * w), int((cy - bh / 2) * h)
                    x2, y2 = int((cx + bw / 2) * w), int((cy + bh / 2) * h)
                    col = COLORS[c % len(COLORS)]
                    cv2.rectangle(img, (x1, y1), (x2, y2), col, 2)
                    name = args.classes[c] if args.classes and c < len(args.classes) else str(c)
                    cv2.putText(img, name, (x1, max(y1 - 5, 12)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1)
        imwrite(os.path.join(odir, f), img)
        n += 1
    print(f"已输出 {n} 张可视化图到 {odir}")


if __name__ == "__main__":
    main()
