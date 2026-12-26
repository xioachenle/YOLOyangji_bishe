# -*- coding: utf-8 -*-
"""
水印条带裁剪工具（爬取图片常见底部水印）
================================================
爬取的图片很多在底部或右下角带"昵图网/知乎/百家号"水印，
直接训练会让模型学到水印纹理。本工具按比例裁掉底部条带。

用法：
  python crop_watermark.py --src D:/毕业设计/dataset/raw_download/healthy --bottom 0.08 --dry-run
  python crop_watermark.py --src ... --bottom 0.08          # 实际裁剪（覆盖原图）
  python crop_watermark.py --src ... --bottom 0.08 --out-clean D:/.../healthy_clean

说明：
  - --dry-run 只统计不修改
  - 不传 --out-clean 时原地覆盖（建议先备份或先用 dry-run 看效果）
  - 裁完注意：标签坐标是按原图归一化的，**裁剪必须在标注之前做**，
    否则框会错位
"""
import argparse, os, shutil
import cv2
from imgio import imread, imwrite

IMG_EXT = {".jpg", ".jpeg", ".png"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--bottom", type=float, default=0.08, help="裁掉底部高度比例")
    ap.add_argument("--top", type=float, default=0.0)
    ap.add_argument("--out-clean", default=None, help="输出目录（不填则原地覆盖）")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    files = [f for f in os.listdir(args.src) if os.path.splitext(f)[1].lower() in IMG_EXT]
    print(f"待处理 {len(files)} 张，底部裁掉 {args.bottom:.0%}，顶部裁掉 {args.top:.0%}")
    if args.out_clean:
        os.makedirs(args.out_clean, exist_ok=True)

    n = 0
    for f in files:
        p = os.path.join(args.src, f)
        img = imread(p)
        if img is None:
            continue
        h, w = img.shape[:2]
        y1 = int(h * args.top)
        y2 = int(h * (1 - args.bottom))
        if y2 - y1 < 50:
            continue
        if args.dry_run:
            n += 1
            continue
        out = cv2.resize(img[y1:y2, :], (w, h)) if False else img[y1:y2, :]
        dst = os.path.join(args.out_clean, f) if args.out_clean else p
        imwrite(dst, out)
        n += 1
    if args.dry_run:
        print(f"[dry-run] 将裁剪 {n} 张，未修改任何文件")
    else:
        print(f"已处理 {n} 张 -> {args.out_clean or args.src}")


if __name__ == "__main__":
    main()
