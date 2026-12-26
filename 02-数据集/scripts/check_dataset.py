# -*- coding: utf-8 -*-
"""
数据集校验脚本（YOLO 格式）
================================================
检查项：
  1. 三个集合的图片数 / 标签数 / 缺标签 / 多余标签
  2. 标签格式（每行 5 个数：class cx cy w h，均归一化到 0~1）
  3. 各类别实例数、类别不平衡比（最大/最小）
  4. 空标签（背景负样本）数量
  5. 跨集合重复图片（用文件哈希查重）

用法：
  python check_dataset.py --root .
  python check_dataset.py --root . --classes healthy_chicken sick_chicken
"""
import argparse, hashlib, os, sys
from collections import Counter, defaultdict

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def md5(p, chunk=1 << 20):
    h = hashlib.md5()
    with open(p, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--classes", nargs="*", default=None, help="类别名列表，用于显示名称")
    args = ap.parse_args()

    root = args.root
    splits = ["train", "val", "test"]
    total_cls = Counter()
    problems = []
    hashes = defaultdict(list)
    report = ["数据集校验报告", "=" * 60]

    for s in splits:
        idir = os.path.join(root, "images", s)
        ldir = os.path.join(root, "labels", s)
        if not os.path.isdir(idir):
            report.append(f"[缺失] {idir}")
            continue
        imgs = [f for f in os.listdir(idir) if os.path.splitext(f)[1].lower() in IMG_EXT]
        labels = {os.path.splitext(f)[0] for f in os.listdir(ldir)} if os.path.isdir(ldir) else set()
        stems = {os.path.splitext(f)[0] for f in imgs}
        missing = stems - labels
        extra = labels - stems
        cls = Counter()
        empty = 0
        inst = 0
        for f in imgs:
            p = os.path.join(idir, f)
            hashes[md5(p)].append(f"{s}/{f}")
            stem = os.path.splitext(f)[0]
            lp = os.path.join(ldir, stem + ".txt")
            if not os.path.exists(lp):
                continue
            rows = 0
            with open(lp, "r", encoding="utf-8", errors="ignore") as fh:
                for ln, line in enumerate(fh, 1):
                    line = line.strip()
                    if not line:
                        continue
                    parts = line.split()
                    if len(parts) != 5:
                        problems.append(f"{s}/{stem}.txt 第{ln}行字段数={len(parts)}（应为5）")
                        continue
                    try:
                        c = int(float(parts[0]))
                        vals = [float(x) for x in parts[1:]]
                    except ValueError:
                        problems.append(f"{s}/{stem}.txt 第{ln}行无法解析")
                        continue
                    if any(v < 0 or v > 1 for v in vals):
                        problems.append(f"{s}/{stem}.txt 第{ln}行坐标超出 0~1")
                    if args.classes and not (0 <= c < len(args.classes)):
                        problems.append(f"{s}/{stem}.txt 第{ln}行类别id={c} 超出范围")
                    cls[c] += 1
                    total_cls[c] += 1
                    rows += 1
            if rows == 0:
                empty += 1
            inst += rows
        report.append(f"\n[{s}] 图片 {len(imgs)} 张 | 标签 {len(labels)} 个 | 实例 {inst} 个 | 空标签 {empty} 张")
        if missing:
            report.append(f"  ! {len(missing)} 张图片缺标签文件")
        if extra:
            report.append(f"  ! {len(extra)} 个标签无对应图片")
        for c, n in sorted(cls.items()):
            name = args.classes[c] if args.classes and c < len(args.classes) else f"class_{c}"
            report.append(f"    {name:<20} {n:>5} 个实例")

    report.append("\n" + "=" * 60)
    report.append("全局类别实例数：")
    for c, n in sorted(total_cls.items()):
        name = args.classes[c] if args.classes and c < len(args.classes) else f"class_{c}"
        report.append(f"  {name:<20} {n:>5}")
    if len(total_cls) >= 2:
        mx, mn = max(total_cls.values()), min(total_cls.values())
        report.append(f"  类别不平衡比（max/min）: {mx / mn:.2f} : 1")
        report.append("  → 该比例应写入论文，并说明 Mosaic / HSV / 翻转等增强的作用")

    dup = {h: v for h, v in hashes.items() if len(v) > 1}
    report.append(f"\n重复图片（跨集合泄露风险）: {len(dup)} 组")
    shown = 0
    for h, v in dup.items():
        if shown >= 10:
            report.append(f"  ... 其余 {len(dup) - shown} 组省略")
            break
        report.append("  " + " | ".join(v[:5]) + (f" ... 共 {len(v)} 张" if len(v) > 5 else ""))
        shown += 1

    report.append(f"\n格式问题: {len(problems)} 条")
    for p in problems[:20]:
        report.append("  " + p)

    out = "\n".join(report)
    print(out)
    with open(os.path.join(root, "check_report.txt"), "w", encoding="utf-8") as f:
        f.write(out + "\n")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
