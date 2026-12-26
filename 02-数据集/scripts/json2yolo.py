# -*- coding: utf-8 -*-
"""
X-AnyLabeling / labelme 的 JSON -> YOLO txt 转换（保险丝）
================================================
X-AnyLabeling 标注默认存成同名 .json。如果它的"导出 YOLO"不好用，
用本脚本直接转成训练用的 txt。

支持 shape_type: rectangle（两个对角点）
用法：
  python json2yolo.py --json-dir D:/毕业设计/dataset/raw/labels --classes D:/毕业设计/dataset/classes.txt
  python json2yolo.py --json-dir ... --classes ... --out-dir D:/毕业设计/dataset/raw/labels_yolo
"""
import argparse, json, os, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json-dir", required=True)
    ap.add_argument("--classes", required=True)
    ap.add_argument("--out-dir", default=None, help="默认与 json 同目录")
    args = ap.parse_args()

    with open(args.classes, encoding="utf-8") as f:
        names = [l.strip() for l in f if l.strip()]
    idx = {n: i for i, n in enumerate(names)}
    print("类别:", idx)

    out_dir = args.out_dir or args.json_dir
    os.makedirs(out_dir, exist_ok=True)

    files = [f for f in os.listdir(args.json_dir) if f.lower().endswith(".json")]
    if not files:
        sys.exit("没有 .json 文件")
    print(f"找到 {len(files)} 个 JSON")

    ok, skipped, unknown = 0, 0, set()
    for fn in files:
        p = os.path.join(args.json_dir, fn)
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except Exception as e:
            print(f"  [跳过] {fn}: {e}")
            skipped += 1
            continue
        w = d.get("imageWidth") or 0
        h = d.get("imageHeight") or 0
        if not w or not h:
            print(f"  [跳过] {fn}: 缺 imageWidth/Height")
            skipped += 1
            continue
        lines = []
        for sh in d.get("shapes", []):
            label = sh.get("label")
            if label not in idx:
                unknown.add(label)
                continue
            pts = sh.get("points") or []
            if len(pts) < 2:
                continue
            xs = [float(pt[0]) for pt in pts]
            ys = [float(pt[1]) for pt in pts]
            x1, x2 = min(xs), max(xs)
            y1, y2 = min(ys), max(ys)
            cx = (x1 + x2) / 2 / w
            cy = (y1 + y2) / 2 / h
            bw = abs(x2 - x1) / w
            bh = abs(y2 - y1) / h
            if bw <= 0 or bh <= 0:
                continue
            lines.append(f"{idx[label]} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
        stem = os.path.splitext(fn)[0]
        with open(os.path.join(out_dir, stem + ".txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + ("\n" if lines else ""))
        ok += 1

    print(f"转换完成: {ok} 个 | 跳过 {skipped} 个")
    if unknown:
        print("警告：这些标签不在 classes.txt 里，已忽略 ->", unknown)


if __name__ == "__main__":
    main()
