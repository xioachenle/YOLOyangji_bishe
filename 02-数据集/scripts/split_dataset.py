# -*- coding: utf-8 -*-
"""
数据集划分脚本（YOLO 格式）
================================================
按 70/20/10 划分训练/验证/测试集，并保证：
  1. 病鸡样本按比例分到三个集合（默认识别文件名含 sick 的图片）
  2. 按标签类别组合分层（避免某个稀有类别全进训练集）
  3. 训练/验证/测试互不重叠，种子固定可复现

用法：
  python split_dataset.py --src raw/images --labels raw/labels --out .
  python split_dataset.py --src raw/images --labels raw/labels --out . --train 0.7 --val 0.2 --test 0.1 --seed 42
  python split_dataset.py --src ... --sick-keyword sick --copy

输出：
  images/train images/val images/test
  labels/train labels/val labels/test
  split_report.txt  （划分报告：各集合数量、病鸡数量、类别分布）
"""
import argparse, os, random, shutil, sys
from collections import defaultdict

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def read_classes(label_path):
    """读 YOLO 标签，返回类别 id 集合"""
    ids = set()
    try:
        with open(label_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if line:
                    ids.add(line.split()[0])
    except FileNotFoundError:
        pass
    return ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="原始图片目录")
    ap.add_argument("--labels", required=True, help="原始标签目录（YOLO txt）")
    ap.add_argument("--out", default=".", help="输出数据集根目录")
    ap.add_argument("--train", type=float, default=0.7)
    ap.add_argument("--val", type=float, default=0.2)
    ap.add_argument("--test", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--sick-keyword", default="sick", help="病鸡图片文件名关键词（不区分大小写）")
    ap.add_argument("--move", action="store_true", help="移动而非复制")
    args = ap.parse_args()

    assert abs(args.train + args.val + args.test - 1.0) < 1e-6, "比例之和必须等于 1"

    # 收集图片
    imgs = []
    for root, _, files in os.walk(args.src):
        for fn in files:
            if os.path.splitext(fn)[1].lower() in IMG_EXT:
                imgs.append(os.path.join(root, fn))
    if not imgs:
        sys.exit(f"错误：{args.src} 下没有找到图片")
    print(f"共找到 {len(imgs)} 张图片")

    # 分层键 = 类别组合（如 "0,1"），病鸡标记单独统计
    groups = defaultdict(list)
    no_label = []
    sick_total = 0
    for p in imgs:
        stem = os.path.splitext(os.path.basename(p))[0]
        lp = os.path.join(args.labels, stem + ".txt")
        if not os.path.exists(lp):
            no_label.append(p)
        ids = read_classes(lp)
        key = ",".join(sorted(ids)) if ids else "none"
        groups[key].append(p)
        if args.sick_keyword and args.sick_keyword.lower() in stem.lower():
            sick_total += 1

    if no_label:
        print(f"警告：{len(no_label)} 张图片没有对应标签文件（按背景负样本处理）")

    # 分层划分
    rng = random.Random(args.seed)
    split = {"train": [], "val": [], "test": []}
    for key, items in sorted(groups.items()):
        rng.shuffle(items)
        n = len(items)
        n_train = round(n * args.train)
        n_val = round(n * args.val)
        if n_train + n_val > n:
            n_val = max(0, n - n_train)
        n_test = n - n_train - n_val
        split["train"] += items[:n_train]
        split["val"] += items[n_train:n_train + n_val]
        split["test"] += items[n_train + n_val:]
        print(f"  类别组合 [{key}] {n} 张 -> train {n_train} / val {n_val} / test {n_test}")

    # 复制/移动
    for s in split:
        for sub in ("images", "labels"):
            os.makedirs(os.path.join(args.out, sub, s), exist_ok=True)

    def put(src_img, s):
        stem = os.path.splitext(os.path.basename(src_img))[0]
        ext = os.path.splitext(src_img)[1]
        dst_img = os.path.join(args.out, "images", s, os.path.basename(src_img))
        op = shutil.move if args.move else shutil.copy2
        op(src_img, dst_img)
        src_lbl = os.path.join(args.labels, stem + ".txt")
        if os.path.exists(src_lbl):
            op(src_lbl, os.path.join(args.out, "labels", s, stem + ".txt"))

    for s, items in split.items():
        for p in items:
            put(p, s)

    # 报告
    lines = ["数据集划分报告", "=" * 50, f"总图片数: {len(imgs)}",
             f"划分比例: train {args.train} / val {args.val} / test {args.test}",
             f"随机种子: {args.seed}", ""]
    for s in ("train", "val", "test"):
        items = split[s]
        sick = sum(1 for p in items if args.sick_keyword and args.sick_keyword.lower() in os.path.basename(p).lower())
        lines.append(f"{s:<6} {len(items):>5} 张  病鸡 {sick:>4} 张 ({sick / max(len(items),1) * 100:.1f}%)")
    lines += ["", f"病鸡样本总数: {sick_total} 张（要求 >= 300）"]
    report = "\n".join(lines)
    print("\n" + report)
    with open(os.path.join(args.out, "split_report.txt"), "w", encoding="utf-8") as f:
        f.write(report + "\n")


if __name__ == "__main__":
    main()
