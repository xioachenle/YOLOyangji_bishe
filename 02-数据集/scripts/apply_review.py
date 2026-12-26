# -*- coding: utf-8 -*-
"""
按审核清单移走剔除图片
================================================
用法：
  python apply_review.py --dir D:/毕业设计/dataset/raw_download/healthy --list reject.txt
  python apply_review.py --dir ... --list reject.txt --dry-run    # 只看不动

行为：把清单里的图片移到 <dir>/rejected/ 下（不删除，可反悔），
      并写 rejected_log.txt 记录时间与文件名。
"""
import argparse, os, shutil, sys, time

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--list", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.list):
        sys.exit(f"清单不存在: {args.list}")

    names = []
    with open(args.list, encoding="utf-8-sig", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if s and not s.startswith("#"):
                names.append(os.path.basename(s))

    rej_dir = os.path.join(args.dir, "rejected")
    moved, missing = 0, 0
    for n in names:
        p = os.path.join(args.dir, n)
        if not os.path.exists(p):
            missing += 1
            continue
        if args.dry_run:
            moved += 1
            continue
        os.makedirs(rej_dir, exist_ok=True)
        shutil.move(p, os.path.join(rej_dir, n))
        moved += 1

    print(f"清单 {len(names)} 条 | {'将移动' if args.dry_run else '已移动'} {moved} 张 | 文件不存在 {missing} 条")
    if not args.dry_run and moved:
        with open(os.path.join(rej_dir, "rejected_log.txt"), "a", encoding="utf-8") as f:
            f.write(f"# {time.strftime('%Y-%m-%d %H:%M:%S')} 移入 {moved} 张\n")
            f.write("\n".join(names) + "\n")
        print(f"已移到: {rej_dir}（没删，反悔可从里面拿回来）")

    remain = len([f for f in os.listdir(args.dir) if os.path.splitext(f)[1].lower() in IMG_EXT])
    print(f"目录剩余图片: {remain} 张")


if __name__ == "__main__":
    main()
