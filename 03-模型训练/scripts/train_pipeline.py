# -*- coding: utf-8 -*-
"""
一键训练流水线：JSON标注 -> YOLO格式 -> 分层划分 -> 训练 -> 评估 -> 出报告
================================================
用法（在 chicken 环境）：
  python train_pipeline.py
  python train_pipeline.py --epochs 100 --imgsz 640
  python train_pipeline.py --model yolov8s.pt --epochs 150
  python train_pipeline.py --archive          # 图表自动归档到 截图\05-模型训练

做的事：
  1. 扫描 raw/images 下所有 .json 标注
  2. 转成 YOLO txt（class cx cy w h）
  3. 按"是否含病鸡"分层划分 train/val（默认 80/20）
  4. 图片复制到 ASCII 工作目录（ultralytics 用 cv2 读图，中文路径会失败）
  5. 训练 YOLOv8（默认 CPU）
  6. 用 best.pt 在验证集评估，打印每类 P/R/mAP
  7. 写 report.md（含指标表、路径、耗时），可选归档图表

注意：数据少时（<50 张）指标波动大，看趋势不看绝对值。
"""
import argparse, glob, json, os, random, shutil, sys, time
from collections import Counter

DS = r"D:\毕业设计\dataset"
SRC_IMG = os.path.join(DS, "raw", "images")
CLASSES = os.path.join(DS, "classes.txt")
WORK = r"D:\bishe_env\work_ds"          # ASCII 工作目录
ARCHIVE = r"D:\毕业设计\截图\05-模型训练"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", default=SRC_IMG)
    ap.add_argument("--classes", default=CLASSES)
    ap.add_argument("--model", default="yolov8n.pt")
    ap.add_argument("--epochs", type=int, default=100)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--val-ratio", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--name", default=None)
    ap.add_argument("--archive", action="store_true")
    args = ap.parse_args()

    with open(args.classes, encoding="utf-8") as f:
        names = [l.strip() for l in f if l.strip()]
    log(f"类别: {names}")

    # 模型路径解析：优先用本地已下载的权重，避免每次重新下载（GitHub 很慢）
    if not os.path.isabs(args.model):
        for cand in (os.path.join(r"D:\bishe_env", args.model), os.path.join(DS, args.model)):
            if os.path.exists(cand):
                args.model = cand
                break
    log(f"模型: {args.model}")

    # ---------- 1. 扫描标注 ----------
    jsons = sorted(glob.glob(os.path.join(args.images, "*.json")))
    items, total_boxes = [], Counter()
    for j in jsons:
        d = json.load(open(j, encoding="utf-8"))
        shapes = d.get("shapes", [])
        stem = os.path.splitext(os.path.basename(j))[0]
        img = os.path.join(args.images, stem + ".jpg")
        if not os.path.exists(img) or not shapes:
            continue
        for s in shapes:
            total_boxes[s["label"]] += 1
        items.append((stem, "sick" if "sick_chicken" in {s["label"] for s in shapes} else "healthy"))
    if not items:
        sys.exit("没有找到有效标注（需要 图片.jpg + 同名 .json）")
    log(f"有效标注 {len(items)} 张 | 类别实例 {dict(total_boxes)}")

    # ---------- 2. 分层划分 ----------
    random.seed(args.seed)
    groups = {}
    for stem, cls in items:
        groups.setdefault(cls, []).append(stem)
    train, val = [], []
    for cls, stems in groups.items():
        random.shuffle(stems)
        n_val = max(2, round(len(stems) * args.val_ratio))
        val += stems[:n_val]
        train += stems[n_val:]
    if len(val) < 5:
        log(f"⚠️ 验证集只有 {len(val)} 张，指标仅供参考")

    # ---------- 3. 建工作目录 ----------
    name = args.name or f"run_{time.strftime('%m%d_%H%M')}"
    wdir = os.path.join(WORK, name)
    if os.path.exists(wdir):
        shutil.rmtree(wdir)
    for sub in ("train", "val"):
        os.makedirs(os.path.join(wdir, "images", sub), exist_ok=True)
        os.makedirs(os.path.join(wdir, "labels", sub), exist_ok=True)

    def convert(stem):
        d = json.load(open(os.path.join(args.images, stem + ".json"), encoding="utf-8"))
        W, H = d["imageWidth"], d["imageHeight"]
        lines = []
        for s in d["shapes"]:
            if s["label"] not in names:
                continue
            cid = names.index(s["label"])
            xs = [p[0] for p in s["points"]]
            ys = [p[1] for p in s["points"]]
            lines.append(f"{cid} {(min(xs)+max(xs))/2/W:.6f} {(min(ys)+max(ys))/2/H:.6f} "
                         f"{(max(xs)-min(xs))/W:.6f} {(max(ys)-min(ys))/H:.6f}")
        return lines

    for sub, stems in (("train", train), ("val", val)):
        for stem in stems:
            shutil.copy2(os.path.join(args.images, stem + ".jpg"),
                         os.path.join(wdir, "images", sub, stem + ".jpg"))
            with open(os.path.join(wdir, "labels", sub, stem + ".txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(convert(stem)) + "\n")
    log(f"训练 {len(train)} 张 | 验证 {len(val)} 张 | 工作目录 {wdir}")

    yaml_path = os.path.join(wdir, "data.yaml")
    with open(yaml_path, "w", encoding="utf-8") as f:
        f.write(f"path: {wdir.replace(chr(92), '/')}\ntrain: images/train\nval: images/val\nnames:\n")
        for i, n in enumerate(names):
            f.write(f"  {i}: {n}\n")

    # ---------- 4. 训练 ----------
    from ultralytics import YOLO
    log(f"开始训练：{args.model} | {args.epochs} 轮 | {args.imgsz}px | {args.device}")
    t0 = time.time()
    model = YOLO(args.model)
    model.train(data=yaml_path, epochs=args.epochs, imgsz=args.imgsz, batch=args.batch,
                device=args.device, workers=args.workers, seed=args.seed,
                project=os.path.join(r"D:\bishe_env\runs"), name=name,
                plots=True, exist_ok=True, cache="ram", patience=max(10, args.epochs // 5),
                verbose=True)
    elapsed = time.time() - t0
    log(f"训练完成，用时 {elapsed/60:.1f} 分钟")

    # ---------- 5. 评估 ----------
    best = os.path.join(r"D:\bishe_env\runs", name, "weights", "best.pt")
    m = YOLO(best).val(data=yaml_path, imgsz=args.imgsz, device=args.device, verbose=False)
    p, r, ap50, ap = m.box.p, m.box.r, m.box.ap50, m.box.ap
    rows = []
    for i, n in enumerate(names):
        rows.append((n, p[i] if i < len(p) else 0, r[i] if i < len(r) else 0,
                     ap50[i] if i < len(ap50) else 0, ap[i] if i < len(ap) else 0))

    print("\n" + "=" * 66)
    print(f"{'类别':<20}{'Precision':>11}{'Recall':>10}{'mAP50':>10}{'mAP50-95':>11}")
    print("-" * 66)
    for n, pp, rr, a50, a in rows:
        print(f"{n:<20}{pp:>11.3f}{rr:>10.3f}{a50:>10.3f}{a:>11.3f}")
    print("-" * 66)
    print(f"{'全部':<20}{m.box.mp:>11.3f}{m.box.mr:>10.3f}{m.box.map50:>10.3f}{m.box.map:>11.3f}")
    print("=" * 66)

    # ---------- 6. 报告 ----------
    rep = os.path.join(r"D:\bishe_env\runs", name, "report.md")
    with open(rep, "w", encoding="utf-8") as f:
        f.write(f"# 训练报告 {name}\n\n")
        f.write(f"- 模型: {args.model}\n- 轮数: {args.epochs}\n- 分辨率: {args.imgsz}\n")
        f.write(f"- 设备: {args.device}\n- 耗时: {elapsed/60:.1f} 分钟\n")
        f.write(f"- 训练/验证: {len(train)} / {len(val)} 张\n")
        f.write(f"- 类别实例: {dict(total_boxes)}\n\n")
        f.write("| 类别 | Precision | Recall | mAP50 | mAP50-95 |\n|---|---|---|---|---|\n")
        for n, pp, rr, a50, a in rows:
            f.write(f"| {n} | {pp:.3f} | {rr:.3f} | {a50:.3f} | {a:.3f} |\n")
        f.write(f"| **全部** | {m.box.mp:.3f} | {m.box.mr:.3f} | {m.box.map50:.3f} | {m.box.map:.3f} |\n")
        f.write(f"\n权重: `{best}`\n")
    log(f"报告: {rep}")

    if args.archive:
        os.makedirs(ARCHIVE, exist_ok=True)
        run_dir = os.path.join(r"D:\bishe_env\runs", name)
        for src, dst in [("results.png", f"{name}_训练曲线.png"),
                         ("confusion_matrix.png", f"{name}_混淆矩阵.png"),
                         ("BoxPR_curve.png", f"{name}_PR曲线.png")]:
            s = os.path.join(run_dir, src)
            if os.path.exists(s):
                shutil.copy2(s, os.path.join(ARCHIVE, dst))
        log(f"图表已归档到 {ARCHIVE}")

    print(f"\n权重: {best}")
    print(f"报告: {rep}")


if __name__ == "__main__":
    main()
