# -*- coding: utf-8 -*-
"""
标注自检脚本（X-AnyLabeling JSON）
================================================
检查项：
  1. 图片与 JSON 是否一一对应（缺标注 / 多标注）
  2. 类别名是否在 classes.txt 里
  3. 坐标是否越界、框是否退化（宽高为 0）
  4. 框尺寸分布（统计小于 32px 的框，按规范不该标）
  5. 用 yolov8n 交叉验证漏标（--model 开启，模型检出的 bird 与人工框 IoU<0.3 视为疑似漏标）

用法：
  python check_annotations.py --images D:/毕业设计/dataset/raw/images --classes D:/毕业设计/dataset/classes.txt
  python check_annotations.py --images ... --classes ... --model D:/bishe_env/yolov8n.pt
"""
import argparse, glob, json, os, sys
from collections import Counter

def iou(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    ua = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter
    return inter / ua if ua > 0 else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", required=True)
    ap.add_argument("--classes", required=True)
    ap.add_argument("--model", default=None, help="yolov8n.pt 路径，开启漏标交叉验证")
    args = ap.parse_args()

    with open(args.classes, encoding="utf-8") as f:
        names = [l.strip() for l in f if l.strip()]
    idx = set(range(len(names)))

    imgs = {os.path.splitext(os.path.basename(p))[0]
            for p in glob.glob(os.path.join(args.images, "*.jpg"))}
    jsons = {os.path.splitext(os.path.basename(p))[0]
             for p in glob.glob(os.path.join(args.images, "*.json"))}
    missing = sorted(imgs - jsons)
    orphan = sorted(jsons - imgs)

    print(f"图片 {len(imgs)} 张 | 标注 {len(jsons)} 个")
    if missing:
        print(f"  ⚠️ 未标注 {len(missing)} 张: {missing[:8]}{' ...' if len(missing) > 8 else ''}")
    if orphan:
        print(f"  ⚠️ 无对应图片的标注 {len(orphan)} 个: {orphan[:5]}")

    label_counter = Counter()
    bad = 0
    tiny = 0
    total = 0
    sizes = []
    for j in sorted(glob.glob(os.path.join(args.images, "*.json"))):
        d = json.load(open(j, encoding="utf-8"))
        W, H = d.get("imageWidth", 0), d.get("imageHeight", 0)
        for s in d.get("shapes", []):
            total += 1
            label_counter[s.get("label")] += 1
            xs = [p[0] for p in s["points"]]
            ys = [p[1] for p in s["points"]]
            w, h = max(xs) - min(xs), max(ys) - min(ys)
            sizes.append((w, h))
            if min(xs) < 0 or min(ys) < 0 or max(xs) > W or max(ys) > H:
                bad += 1
            if w <= 1 or h <= 1:
                bad += 1
            if w < 32 or h < 32:
                tiny += 1

    print(f"\n框总数 {total} | 类别分布 {dict(label_counter)}")
    if label_counter.keys() - set(names):
        print(f"  ⚠️ 出现未知类别: {label_counter.keys() - set(names)}")
    print(f"坐标越界/退化框: {bad}")
    print(f"小于 32px 的框: {tiny}（按规范远景小鸡不该标，可忽略）")
    if sizes:
        ws = sorted(s[0] for s in sizes)
        hs = sorted(s[1] for s in sizes)
        print(f"框宽 中位数 {ws[len(ws)//2]:.0f}px | 框高 中位数 {hs[len(hs)//2]:.0f}px")

    if args.model:
        from ultralytics import YOLO
        m = YOLO(args.model)
        print("\n=== 漏标交叉验证（模型参考值）===")
        total_missed = 0
        for j in sorted(glob.glob(os.path.join(args.images, "*.json"))):
            stem = os.path.splitext(os.path.basename(j))[0]
            d = json.load(open(j, encoding="utf-8"))
            anns = []
            for s in d["shapes"]:
                xs = [p[0] for p in s["points"]]
                ys = [p[1] for p in s["points"]]
                anns.append((min(xs), min(ys), max(xs), max(ys)))
            r = m.predict(os.path.join(args.images, stem + ".jpg"), device="cpu", conf=0.30, verbose=False)[0]
            dets = [(*(float(v) for v in b.xyxy[0].tolist()),) for b in r.boxes
                    if m.names[int(b.cls)] == "bird"]
            missed = [dt for dt in dets
                      if max([iou(dt[:4], a) for a in anns], default=0) < 0.3]
            total_missed += len(missed)
            if missed:
                print(f"  {stem:<20} 人工 {len(anns):>2} | 检出 {len(dets):>2} | 疑似漏标 {len(missed)}")
        print(f"合计疑似漏标 {total_missed} 处（模型会误检，需人工复核）")


if __name__ == "__main__":
    main()
