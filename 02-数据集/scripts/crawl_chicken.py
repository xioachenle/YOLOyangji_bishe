# -*- coding: utf-8 -*-
"""
散养鸡图片爬虫（毕设数据集采集用）
================================================
把图片按类别分别存到不同文件夹：
    raw_download/healthy/   健康鸡
    raw_download/sick/      病鸡
    raw_download/manifest.csv  下载记录（类别、文件名、来源URL、关键词、尺寸）

数据源：必应 / 百度 / 360（哪个通就用哪个，自动轮换）
用法：
    python crawl_chicken.py --out D:/毕业设计/dataset/raw_download --healthy 1200 --sick 350
    python crawl_chicken.py --out ... --healthy 20 --sick 10      # 小批量试跑
    python crawl_chicken.py --out ... --only bing                 # 指定单一数据源

注意：
  1. 网络图片质量参差（含水印、无关图、卡通图），下载后必须人工筛选
  2. 病鸡图片判断标准要严，模糊/不确定的不要留，否则影响模型
  3. 图片仅用于教学研究，论文中注明数据来源与筛选方式
  4. 已存在的文件会跳过，支持中断续跑
"""
import argparse, csv, hashlib, io, os, random, re, sys, time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

import cv2
import numpy as np
import requests

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
BASE_H = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"}

KEYWORDS = {
    "healthy": ["散养鸡", "土鸡 草地", "走地鸡", "果园散养鸡", "健康鸡群", "林下养鸡",
                "free range chicken", "chicken in grass"],
    "sick": ["病鸡 照片", "生病的鸡 实拍", "鸡 精神萎靡 闭眼", "鸡痘 病鸡 症状",
             "鸡 站立不稳 瘫", "鸡 羽毛蓬乱 消瘦", "鸡 缩头 垂翅", "鸡 卧地不起",
             "sick chicken photo", "lethargic chicken", "diseased chicken photo",
             "病鸡", "生病的鸡"],
}

MIN_W, MIN_H = 400, 300
MAX_BYTES = 10 * 1024 * 1024


def http_get(url, headers=None, timeout=20, **kw):
    h = dict(BASE_H)
    if headers:
        h.update(headers)
    return requests.get(url, headers=h, timeout=timeout, **kw)


# ---------------- 各数据源：返回图片 URL 列表 ----------------
def search_bing(query, page):
    s = requests.Session()
    s.headers.update(BASE_H)
    s.get("https://www.bing.com/", timeout=20)
    url = ("https://www.bing.com/images/async?q=" + urllib.parse.quote(query) +
           f"&first={1 + page * 35}&count=35&mkt=zh-CN&adlt=off")
    r = s.get(url, headers={**BASE_H, "Referer": "https://www.bing.com/images/search?q=" + urllib.parse.quote(query)}, timeout=25)
    us = re.findall(r'murl&quot;:&quot;(.*?)&quot;', r.text) or re.findall(r'"murl":"(.*?)"', r.text)
    return [u.replace("\\/", "/") for u in us]


def search_baidu(query, page):
    url = ("https://image.baidu.com/search/acjson?tn=resultjson_com&ipn=rj&ct=201326592&is=&fp=result"
           f"&word={urllib.parse.quote(query)}&queryWord={urllib.parse.quote(query)}"
           f"&cl=2&lm=-1&ie=utf-8&oe=utf-8&st=-1&pn={page * 30}&rn=30&gsm=1e")
    r = http_get(url, {"Referer": "https://image.baidu.com/", "Accept": "text/plain, */*; q=0.01"}, timeout=25)
    try:
        data = r.json().get("data", [])
    except Exception:
        return []
    return [d.get("thumbURL") or d.get("middleURL") for d in data if isinstance(d, dict)]


def search_360(query, page):
    url = (f"https://image.so.com/j?q={urllib.parse.quote(query)}&pn={page * 30}&rn=30&src=srp")
    r = http_get(url, {"Referer": "https://image.so.com/"}, timeout=25)
    try:
        data = r.json().get("list", [])
    except Exception:
        return []
    return [d.get("img") or d.get("thumb") for d in data if isinstance(d, dict)]


PROVIDERS = {"bing": search_bing, "baidu": search_baidu, "360": search_360}


def fetch_image(url, referer):
    try:
        r = http_get(url, {"Referer": referer}, timeout=20, stream=True)
        if r.status_code != 200:
            return None
        data = b""
        for chunk in r.iter_content(65536):
            data += chunk
            if len(data) > MAX_BYTES:
                return None
        if len(data) < 12000:
            return None
        arr = np.frombuffer(data, np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            return None
        h, w = img.shape[:2]
        if w < MIN_W or h < MIN_H:
            return None
        return data
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="D:/毕业设计/dataset/raw_download")
    ap.add_argument("--healthy", type=int, default=1200)
    ap.add_argument("--sick", type=int, default=350)
    ap.add_argument("--pages", type=int, default=25, help="每个关键词最多翻页数")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--only", default=None, help="只用某个源: bing/baidu/360")
    args = ap.parse_args()

    targets = {"healthy": args.healthy, "sick": args.sick}
    prov_names = [args.only] if args.only else list(PROVIDERS)
    os.makedirs(args.out, exist_ok=True)
    manifest_path = os.path.join(args.out, "manifest.csv")
    new_file = not os.path.exists(manifest_path)

    seen = set()
    have = {}
    # 跨轮去重：把已有文件的哈希装进 seen，避免重复下载同名内容
    for cls in targets:
        d0 = os.path.join(args.out, cls)
        if os.path.isdir(d0):
            for f0 in os.listdir(d0):
                if f0.lower().endswith((".jpg", ".png")):
                    try:
                        with open(os.path.join(d0, f0), "rb") as fh0:
                            seen.add(hashlib.md5(fh0.read()).hexdigest())
                    except Exception:
                        pass
    print(f"已载入历史图片哈希 {len(seen)} 个（用于跨轮去重）")
    for cls in targets:
        d = os.path.join(args.out, cls)
        os.makedirs(d, exist_ok=True)
        have[cls] = len([f for f in os.listdir(d) if f.lower().endswith((".jpg", ".png"))])
        print(f"{cls}: 已有 {have[cls]} 张，目标 {targets[cls]} 张")

    mf = open(manifest_path, "a", newline="", encoding="utf-8-sig")
    writer = csv.writer(mf)
    if new_file:
        writer.writerow(["class", "filename", "provider", "keyword", "source_url", "width", "height", "bytes"])

    import threading
    lock = threading.Lock()

    def save(cls, url, prov, kw):
        with lock:
            if have[cls] >= targets[cls]:
                return None
        data = fetch_image(url, "https://www.bing.com/" if prov == "bing" else url)
        if not data:
            return None
        h = hashlib.md5(data).hexdigest()
        with lock:
            if h in seen or have[cls] >= targets[cls]:
                return None
            seen.add(h)
            idx = have[cls] + 1
            fn = f"{cls}_{idx:05d}.jpg"
            have[cls] += 1
        p = os.path.join(args.out, cls, fn)
        with open(p, "wb") as f:
            f.write(data)
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        hh, ww = img.shape[:2]
        with lock:
            writer.writerow([cls, fn, prov, kw, url, ww, hh, len(data)])
            mf.flush()
        return fn

    for cls, target in targets.items():
        if have[cls] >= target:
            print(f"{cls} 已达目标，跳过")
            continue
        print(f"\n===== 采集 {cls} =====")
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            for kw in KEYWORDS[cls]:
                if have[cls] >= target:
                    break
                print(f"\n  关键词: {kw}")
                for page in range(args.pages):
                    if have[cls] >= target:
                        break
                    urls = []
                    for prov in prov_names:
                        try:
                            urls = PROVIDERS[prov](kw, page)
                        except Exception as e:
                            print(f"    [{prov}] 第{page+1}页失败: {type(e).__name__}")
                            continue
                        if urls:
                            break
                    urls = [u for u in urls if u and u.startswith("http")][:30]
                    if not urls:
                        print(f"    第{page+1}页无结果，换下一个关键词")
                        break
                    futs = {ex.submit(save, cls, u, prov, kw): u for u in urls}
                    ok = 0
                    for f in as_completed(futs):
                        if f.result():
                            ok += 1
                        if have[cls] >= target:
                            break
                    print(f"    第{page+1}页: 拿到 {ok} 张，累计 {have[cls]}/{target}")
                    time.sleep(random.uniform(0.8, 1.8))

    mf.close()
    print("\n" + "=" * 55)
    for cls in targets:
        print(f"{cls}: {have[cls]} 张 -> {os.path.join(args.out, cls)}")
    print(f"下载记录: {manifest_path}")


if __name__ == "__main__":
    main()
