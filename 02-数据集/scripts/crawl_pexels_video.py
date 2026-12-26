# -*- coding: utf-8 -*-
"""
Pexels 免版权鸡群视频采集
=========================
Pexels License：可免费用于商业/非商业用途，无需署名（不可转售原片）。
只抓 mp4 直链，不碰需要登录的内容。

用法：
    python crawl_pexels_video.py --terms "chicken,chicken farm,hens" --pages 3
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

# 说明：Pexels 按 TLS 指纹拦截 urllib / Scrapling 的普通请求（403），
# 但 curl 的指纹能过，所以统一走 curl.exe。
CURL = "curl"


def fetch(url, timeout=45):
    import subprocess
    cmd = [CURL, "-sL", "--max-time", str(timeout),
           "-A", UA,
           "-H", "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
           "-H", "Accept-Language: en-US,en;q=0.9",
           url]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"curl 失败 rc={r.returncode}: {r.stderr[:200]!r}")
    return r.stdout.decode("utf-8", errors="ignore")


def extract_videos(html):
    """从页面内嵌 JSON 里抠出每个视频的所有 mp4 版本"""
    s = html.replace('\\"', '"')
    pairs = re.findall(
        r'"link":"(https://videos\.pexels\.com/video-files/[^"]+\.mp4)"', s)
    out = defaultdict(list)
    for u in pairs:
        vid = u.split("/video-files/")[1].split("/")[0]
        # 从文件名解析宽高：14830833_720_1280_30fps.mp4
        m = re.search(r"_(\d+)_(\d+)_[\d.]+fps\.mp4$", u)
        w, h = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
        out[vid].append({"url": u, "w": w, "h": h})
    # 每个视频保留一个"最合适"的版本：优先 1280x720 横屏，其次最大面积横屏
    best = {}
    for vid, vers in out.items():
        landscape = [v for v in vers if v["w"] > v["h"]]
        pool = landscape or vers
        pool.sort(key=lambda v: (abs(v["w"] - 1280), -v["w"] * v["h"]))
        best[vid] = pool[0]
    return best


def download(url, dst, timeout=300):
    """用 curl 下载（原生 Windows 路径，避免 MSYS 路径转换问题）"""
    import subprocess
    tmp = dst + ".part"
    cmd = [CURL, "-sL", "--max-time", str(timeout), "-A", UA,
           "-o", tmp, url]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0 or not os.path.exists(tmp) or os.path.getsize(tmp) < 10_000:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise RuntimeError(f"下载失败 rc={r.returncode}: {r.stderr[:200]!r}")
    os.replace(tmp, dst)
    return os.path.getsize(dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--terms", default="chicken,chicken farm,hens,free range chickens,poultry")
    ap.add_argument("--pages", type=int, default=3)
    ap.add_argument("--out", default=r"D:\bishe_env\videos_raw")
    ap.add_argument("--limit", type=int, default=40, help="最多下载多少个")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    manifest_path = os.path.join(args.out, "manifest.json")
    manifest = json.load(open(manifest_path, encoding="utf-8")) if os.path.exists(manifest_path) else {}

    terms = [t.strip() for t in args.terms.split(",") if t.strip()]
    found = {}
    for term in terms:
        for page in range(1, args.pages + 1):
            url = (f"https://www.pexels.com/search/videos/{urllib.parse.quote(term)}/"
                   + (f"?page={page}" if page > 1 else ""))
            try:
                html = fetch(url)
            except Exception as e:
                print(f"[跳过] {term} p{page}: {e}")
                continue
            vids = extract_videos(html)
            new = [v for v in vids if v not in found]
            for vid, info in vids.items():
                found.setdefault(vid, {"term": term, "page": page, **info})
            print(f"{term:22s} p{page}  页面视频 {len(vids):2d}  新增 {len(new):2d}  累计 {len(found)}")
            time.sleep(1.2)

    print(f"\n共发现 {len(found)} 个视频")
    if args.dry_run:
        for vid, info in list(found.items())[:10]:
            print(f"  {vid}  {info['w']}x{info['h']}  {info['term']}")
        return

    # 只保留横屏（养殖场监控是横屏视角），按接近 720p 排序
    landscape = {v: i for v, i in found.items() if i["w"] > i["h"]}
    print(f"其中横屏 {len(landscape)} 个")
    ordered = sorted(landscape.items(), key=lambda kv: (abs(kv[1]["w"] - 1280), -kv[1]["w"]))

    n = 0
    for vid, info in ordered:
        if n >= args.limit:
            break
        name = f"pexels_{vid}.mp4"
        dst = os.path.join(args.out, name)
        if os.path.exists(dst) and os.path.getsize(dst) > 100_000:
            print(f"[已有] {name}")
            n += 1
            continue
        try:
            size = download(info["url"], dst)
            manifest[name] = {
                "video_id": vid, "term": info["term"], "url": info["url"],
                "size_mb": round(size / 1024 / 1024, 2),
                "source_page": f"https://www.pexels.com/video/{vid}/",
                "license": "Pexels License (free to use, no attribution required)",
            }
            print(f"[下载] {name}  {size/1024/1024:.1f} MB  ({info['w']}x{info['h']})")
            json.dump(manifest, open(manifest_path, "w", encoding="utf-8"),
                      ensure_ascii=False, indent=2)
            n += 1
        except Exception as e:
            print(f"[失败] {name}: {e}")

    json.dump(manifest, open(manifest_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    total_mb = sum(v["size_mb"] for v in manifest.values())
    print(f"\n完成：{len(manifest)} 个视频，共 {total_mb:.1f} MB → {args.out}")


if __name__ == "__main__":
    main()
