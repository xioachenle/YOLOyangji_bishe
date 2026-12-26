# -*- coding: utf-8 -*-
"""
图片预筛：自动识别"文档类"垃圾图（书页扫描 / PPT 拼图 / 带大量文字的配图）
================================================
爬"病鸡"这类关键词，结果里混着大量疾病科普文章配图、教材书页、PPT 截图，
这些图不能用于目标检测训练（目标不是单只鸡、满屏文字）。

判据（纯图像统计，不依赖 OCR）：
  1. 白色占比高（书页/PPT 底色）
  2. 边缘密度处于"文字区间"（文字页边缘多但不成片）
  3. 长宽比接近 A4 竖向（0.65~0.78）且白底
  4. 彩色饱和度极低（灰度文档）

用法：
  python filter_photos.py --dir D:/毕业设计/dataset/raw_download/sick --dry-run
  python filter_photos.py --dir ... --move            # 移到 <dir>/suspect_doc/
  python filter_photos.py --dir ... --threshold 0.55  # 调灵敏度（越低越严格）

输出：suspect_doc/ 目录 + filter_report.txt
注意：这是**预筛**，不是终审。移走的图仍要人工看一眼，防止误杀。
"""
import argparse, os, shutil, sys
import cv2
from imgio import imread, imwrite
import numpy as np

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
_FACE = None


def has_face(path, min_size=40):
    """检测人脸 —— 用于剔除"生病人像""文章作者照"这类误爬结果"""
    global _FACE
    if _FACE is None:
        xml = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        _FACE = cv2.CascadeClassifier(xml)
    img = imread(path)
    if img is None:
        return False
    h, w = img.shape[:2]
    scale = 480 / max(w, 1)
    small = cv2.resize(img, (480, max(int(h * scale), 1)))
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    faces = _FACE.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(min_size, min_size))
    return len(faces) > 0


def is_flat_bg(path, ratio_thr=0.45):
    """检测大块单色背景 —— PPT 幻灯片、兽药/饲料广告图都是这个特征"""
    img = imread(path)
    if img is None:
        return False, 0.0
    small = cv2.resize(img, (160, max(int(160 * img.shape[0] / max(img.shape[1], 1)), 1)))
    q = (small // 24).astype(np.int32)
    keys = q[:, :, 0] * 10000 + q[:, :, 1] * 100 + q[:, :, 2]
    vals, counts = np.unique(keys, return_counts=True)
    ratio = float(counts.max()) / float(keys.size)
    return ratio >= ratio_thr, ratio


def score(path):
    img = imread(path)
    if img is None:
        return None
    h, w = img.shape[:2]
    small = cv2.resize(img, (320, int(320 * h / max(w, 1))))
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)

    white_ratio = float(np.mean(gray > 232))
    edges = cv2.Canny(gray, 80, 160)
    edge_density = float(np.mean(edges > 0))
    sat_mean = float(np.mean(hsv[:, :, 1])) / 255.0
    aspect = w / h

    # 文档得分：**必须白底**才可能是书页/PPT/解剖图；暗调真实照片不能算
    s = 0.0
    if white_ratio > 0.25:
        s += min(white_ratio * 1.4, 0.65)
        if 0.008 < edge_density < 0.18:
            s += 0.25 * min(edge_density / 0.05, 1.0)
        if sat_mean < 0.30:
            s += 0.20
        if 0.62 < aspect < 0.80:      # A4 竖向
            s += 0.10
    return {"score": min(s, 1.0), "white": white_ratio, "edge": edge_density,
            "sat": sat_mean, "aspect": aspect, "size": f"{w}x{h}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--threshold", type=float, default=0.55)
    ap.add_argument("--move", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-faces", action="store_true", help="跳过人脸过滤")
    ap.add_argument("--no-flat", action="store_true", help="跳过纯色背景过滤")
    args = ap.parse_args()

    d = args.dir
    files = sorted(f for f in os.listdir(d) if os.path.splitext(f)[1].lower() in IMG_EXT)
    if not files:
        sys.exit(f"{d} 下没有图片")

    out_dir = os.path.join(d, "suspect_doc")
    face_dir = os.path.join(d, "suspect_face")
    flat_dir = os.path.join(d, "suspect_flat")
    flagged = []
    faces = []
    flats = []
    for f in files:
        p = os.path.join(d, f)
        if not args.no_faces and has_face(p):
            faces.append(f)
            continue
        if not args.no_flat:
            flat, fr = is_flat_bg(p)
            if flat:
                flats.append(f)
                continue
        r = score(p)
        if r and r["score"] >= args.threshold:
            flagged.append((f, r))

    print(f"扫描 {len(files)} 张 | 文档类 {len(flagged)} 张 | 人脸类 {len(faces)} 张 | 纯色背景(PPT/广告) {len(flats)} 张")
    for f, r in flagged[:15]:
        print(f"  {f:<24} score={r['score']:.2f} white={r['white']:.2f} edge={r['edge']:.3f} "
              f"sat={r['sat']:.2f} aspect={r['aspect']:.2f} {r['size']}")
    if len(flagged) > 15:
        print(f"  ... 其余 {len(flagged) - 15} 张")

    if args.move and not args.dry_run:
        os.makedirs(out_dir, exist_ok=True)
        for f, _ in flagged:
            shutil.move(os.path.join(d, f), os.path.join(out_dir, f))
        with open(os.path.join(out_dir, "filter_report.txt"), "w", encoding="utf-8") as fp:
            fp.write(f"预筛阈值 {args.threshold}\n" + "\n".join(
                f"{f}\tscore={r['score']:.3f}\twhite={r['white']:.3f}\tedge={r['edge']:.4f}" for f, r in flagged))
        print(f"已移入: {out_dir}（{len(flagged)} 张）")
        if faces:
            os.makedirs(face_dir, exist_ok=True)
            for f in faces:
                shutil.move(os.path.join(d, f), os.path.join(face_dir, f))
            print(f"已移入: {face_dir}（{len(faces)} 张）")
        if flats:
            os.makedirs(flat_dir, exist_ok=True)
            for f in flats:
                shutil.move(os.path.join(d, f), os.path.join(flat_dir, f))
            print(f"已移入: {flat_dir}（{len(flats)} 张）")
    else:
        print("（dry-run，未移动文件）")

    remain = len([f for f in os.listdir(d) if os.path.splitext(f)[1].lower() in IMG_EXT])
    print(f"目录剩余: {remain} 张")


if __name__ == "__main__":
    main()
