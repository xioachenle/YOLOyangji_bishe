# -*- coding: utf-8 -*-
"""
救急工具：PascalVOC XML -> YOLO txt 转换
================================================
如果标注时忘了切 YOLO 格式，LabelImg 会存成 .xml（PascalVOC）。
本脚本把 XML 批量转成 YOLO txt（每行：class cx cy w h，归一化 0~1）。

用法：
  python xml2yolo.py --xml-dir D:/毕业设计/dataset/raw/labels --classes D:/毕业设计/dataset/classes.txt
  python xml2yolo.py --xml-dir ... --classes ... --dry-run

产物写在同目录（.txt），原 XML 保留不动。
"""
import argparse, os, sys
import xml.etree.ElementTree as ET


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xml-dir", required=True)
    ap.add_argument("--classes", required=True, help="classes.txt，一行一个类名，顺序即 class id")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    with open(args.classes, encoding="utf-8") as f:
        names = [l.strip() for l in f if l.strip()]
    idx = {n: i for i, n in enumerate(names)}
    print("类别:", idx)

    xmls = [f for f in os.listdir(args.xml_dir) if f.lower().endswith(".xml")]
    if not xmls:
        sys.exit("没有找到 .xml 文件")
    print(f"找到 {len(xmls)} 个 XML")

    ok = bad = 0
    unknown = set()
    for fn in xmls:
        p = os.path.join(args.xml_dir, fn)
        try:
            root = ET.parse(p).getroot()
        except Exception as e:
            print(f"  [跳过] {fn}: {e}")
            bad += 1
            continue
        size = root.find("size")
        if size is None:
            print(f"  [跳过] {fn}: 没有 size 节点")
            bad += 1
            continue
        w = float(size.findtext("width", "0"))
        h = float(size.findtext("height", "0"))
        if w <= 0 or h <= 0:
            print(f"  [跳过] {fn}: 图片尺寸为 0")
            bad += 1
            continue
        lines = []
        for obj in root.findall("object"):
            name = (obj.findtext("name") or "").strip()
            if name not in idx:
                unknown.add(name)
                continue
            bb = obj.find("bndbox")
            if bb is None:
                continue
            x1 = float(bb.findtext("xmin", "0"))
            y1 = float(bb.findtext("ymin", "0"))
            x2 = float(bb.findtext("xmax", "0"))
            y2 = float(bb.findtext("ymax", "0"))
            cx = (x1 + x2) / 2.0 / w
            cy = (y1 + y2) / 2.0 / h
            bw = abs(x2 - x1) / w
            bh = abs(y2 - y1) / h
            # 裁剪到 0~1
            cx, cy = min(max(cx, 0), 1), min(max(cy, 0), 1)
            bw, bh = min(max(bw, 0), 1), min(max(bh, 0), 1)
            lines.append(f"{idx[name]} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
        out = os.path.join(args.xml_dir, os.path.splitext(fn)[0] + ".txt")
        if not args.dry_run:
            with open(out, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + ("\n" if lines else ""))
        ok += 1

    print(f"转换完成: {ok} 个 | 失败 {bad} 个")
    if unknown:
        print("警告：这些类名不在 classes.txt 里，已跳过 ->", unknown)
    if args.dry_run:
        print("（dry-run，未写文件）")


if __name__ == "__main__":
    main()
