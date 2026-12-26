# -*- coding: utf-8 -*-
"""
病鸡样本过采样脚本（应对类别不平衡）
================================================
原理：训练集里病鸡样本偏少时，对病鸡图片做**轻量随机增强**后复制出副本，
      让两类实例数接近。副本与原因不同（翻转/亮度/缩放），不是简单复制，
      能提供一定的新信息，同时避免验证集/测试集污染。

用法：
  python oversample_minority.py --root . --keyword sick --ratio 0.7
  （把病鸡实例数补到占多数类实例数的 70%）

注意：
  - 只对 train 生效，val/test 绝不动（否则评估失真）
  - 副本命名 <原名>_aug001.jpg，标签同名复制（坐标随翻转镜像修正）
  - 论文里要写清：过采样 + Mosaic/HSV/翻转 的组合策略，以及未使用 class weight 的原因
"""
import argparse, os, random, shutil, sys
import cv2
from imgio import imread, imwrite
import numpy as np

IMG_EXT = {".jpg", ".jpeg", ".png"}


def load_labels(p):
    rows = []
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                s = line.strip()
                if s:
                    rows.append(s.split())
    return rows


def save_labels(p, rows):
    with open(p, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(" ".join(r) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--keyword", default="sick")
    ap.add_argument("--ratio", type=float, default=0.7, help="少数类目标占比")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    idir = os.path.join(args.root, "images", "train")
    ldir = os.path.join(args.root, "labels", "train")
    imgs = [f for f in os.listdir(idir) if os.path.splitext(f)[1].lower() in IMG_EXT]
    sick = [f for f in imgs if args.keyword.lower() in f.lower()]
    other = [f for f in imgs if f not in sick]
    if not sick:
        sys.exit(f"未找到文件名含 '{args.keyword}' 的训练图片")

    # 用实例数而非图片数衡量
    def instances(files):
        n = 0
        for f in files:
            n += len(load_labels(os.path.join(ldir, os.path.splitext(f)[0] + ".txt")))
        return n

    n_sick, n_other = instances(sick), instances(other)
    target = int(n_other * args.ratio)
    need = max(0, target - n_sick)
    print(f"训练集：病鸡 {len(sick)} 张 / {n_sick} 实例；其他 {len(other)} 张 / {n_other} 实例")
    print(f"目标：病鸡实例补到 {target}（占比 {args.ratio:.0%}），需补 {need} 个实例")

    rng = random.Random(args.seed)
    made = 0
    i = 0
    while made < need:
        f = sick[i % len(sick)]
        i += 1
        stem = os.path.splitext(f)[0]
        ext = os.path.splitext(f)[1]
        img = imread(os.path.join(idir, f))
        if img is None:
            continue
        rows = load_labels(os.path.join(ldir, stem + ".txt"))

        # 轻量增强：随机水平翻转 + 亮度扰动 + 轻微缩放
        if rng.random() < 0.5:
            img = cv2.flip(img, 1)
            for r in rows:
                if len(r) == 5:
                    r[1] = f"{1.0 - float(r[1]):.6f}"
        if rng.random() < 0.5:
            beta = rng.uniform(-25, 25)
            img = np.clip(img.astype(np.float32) + beta, 0, 255).astype(np.uint8)
        if rng.random() < 0.3:
            s = rng.uniform(0.85, 1.15)
            h, w = img.shape[:2]
            img = cv2.resize(img, (int(w * s), int(h * s)))

        out_stem = f"{stem}_aug{made:03d}"
        imwrite(os.path.join(idir, out_stem + ext), img)
        save_labels(os.path.join(ldir, out_stem + ".txt"), rows)
        made += 1

    print(f"已生成 {made} 个病鸡增强副本（仅 train 目录）")
    print(f"过采样后病鸡实例约 {n_sick + made}，其他 {n_other}")


if __name__ == "__main__":
    main()
