# -*- coding: utf-8 -*-
"""
性能测试：为论文"测试与结果"章节提供真实数据
测试项:
  A. 模型基本信息（文件大小、参数量）
  B. 模型加载时间
  C. 不同输入分辨率下的推理耗时
  D. 两阶段各环节耗时分解（检测 / 分类）
  E. 单阶段 vs 两阶段速度对比
  F. 视频推理速度（fps）
  G. 批量吞吐（1 / 10 / 50 张）
  H. 内存占用
  I. 系统接口响应时间
  K. 按目标大小分组的检测率（鲁棒性）
输出: D:\bishe_env\perf_test\perf_data.json + perf_report.md
"""
import glob, json, os, random, sys, time, tracemalloc

import cv2
import numpy as np

sys.path.insert(0, r"D:\毕业设计\系统")
from ultralytics import YOLO

OUT = r"D:\bishe_env\perf_test"
os.makedirs(OUT, exist_ok=True)

DET = r"D:\bishe_env\runs\detector_v1\weights\best.pt"
CLS = r"D:\bishe_env\runs\classifier_v2\weights\best.pt"
SINGLE = r"D:\bishe_env\runs\full_v1\weights\best.pt"
VAL = sorted(glob.glob(r"D:\bishe_env\stage1_ds\images\val\*.jpg"))

result = {}


def imread_u(p):
    d = np.fromfile(p, dtype=np.uint8)
    return cv2.imdecode(d, cv2.IMREAD_COLOR) if d.size else None


def rss_mb():
    """当前进程物理内存（MB）"""
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / 1024 / 1024, 1)
    except Exception:
        return None


def iou(a, b):
    ax1, ay1, ax2, ay2 = a; bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    ua = (ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter
    return inter / ua if ua > 0 else 0


# ============ A. 模型基本信息 ============
print("[A] 模型信息...")
info = {}
for name, path in [("detector", DET), ("classifier", CLS), ("single", SINGLE)]:
    size = os.path.getsize(path) / 1024 / 1024
    m = YOLO(path)
    n_params = sum(p.numel() for p in m.model.parameters())
    info[name] = {"path": path, "size_mb": round(size, 1),
                  "params": n_params, "params_m": round(n_params / 1e6, 2),
                  "names": list(m.names.values()) if isinstance(m.names, dict) else list(m.names)}
result["model_info"] = info
print("  ", {k: (v["size_mb"], v["params_m"]) for k, v in info.items()})

# ============ B. 模型加载时间 ============
print("[B] 加载时间...")
load_times = {}
for name, path in [("detector", DET), ("classifier", CLS), ("single", SINGLE)]:
    t0 = time.time()
    _ = YOLO(path)
    load_times[name] = round(time.time() - t0, 3)
result["load_time_s"] = load_times
print("  ", load_times)

# ============ C/D. 两阶段：不同分辨率耗时 ============
print("[C/D] 两阶段不同分辨率耗时...")
det_model = YOLO(DET)
cls_model = YOLO(CLS)
names2 = cls_model.names if isinstance(cls_model.names, dict) else {k: v for k, v in enumerate(cls_model.names)}
sick_idx = next((k for k, v in names2.items() if "sick" in str(v).lower()), None)

random.seed(42)
sample = random.sample(VAL, 30)
res_rows = []
for imgsz in [480, 640, 800, 1024]:
    det_ms, cls_ms, total_ms, n_obj = [], [], [], []
    for p in sample:
        img = imread_u(p)
        if img is None:
            continue
        h, w = img.shape[:2]
        t0 = time.time()
        r = det_model.predict(img, conf=0.25, iou=0.45, imgsz=imgsz, device="cpu", verbose=False)[0]
        t1 = time.time()
        det_ms.append((t1 - t0) * 1000)

        crops = []
        for b in r.boxes:
            x1, y1, x2, y2 = [float(v) for v in b.xyxy[0].tolist()]
            bw, bh = x2 - x1, y2 - y1
            X1 = int(max(0, x1 - bw * 0.12)); Y1 = int(max(0, y1 - bh * 0.12))
            X2 = int(min(w, x2 + bw * 0.12)); Y2 = int(min(h, y2 + bh * 0.12))
            if X2 - X1 >= 12 and Y2 - Y1 >= 12:
                crops.append(img[Y1:Y2, X1:X2])
        if crops:
            t2 = time.time()
            cls_model.predict(crops, imgsz=224, device="cpu", verbose=False)
            cls_ms.append((time.time() - t2) * 1000)
        else:
            cls_ms.append(0.0)
        total_ms.append((time.time() - t0) * 1000)
        n_obj.append(len(r.boxes))

    res_rows.append({
        "imgsz": imgsz,
        "det_ms_avg": round(float(np.mean(det_ms)), 1),
        "cls_ms_avg": round(float(np.mean(cls_ms)), 1),
        "total_ms_avg": round(float(np.mean(total_ms)), 1),
        "fps": round(1000 / float(np.mean(total_ms)), 2),
        "objs_avg": round(float(np.mean(n_obj)), 1),
        "n": len(det_ms),
    })
    print(f"  imgsz={imgsz}: 检测 {res_rows[-1]['det_ms_avg']}ms + 分类 {res_rows[-1]['cls_ms_avg']}ms "
          f"= {res_rows[-1]['total_ms_avg']}ms ({res_rows[-1]['fps']} fps)")
result["two_stage_by_imgsz"] = res_rows

# ============ E. 单阶段 vs 两阶段 ============
print("[E] 单阶段对照...")
single = YOLO(SINGLE)
s_ms = []
for p in sample:
    img = imread_u(p)
    if img is None:
        continue
    t0 = time.time()
    single.predict(img, conf=0.25, imgsz=640, device="cpu", verbose=False)
    s_ms.append((time.time() - t0) * 1000)
result["single_stage_640"] = {
    "total_ms_avg": round(float(np.mean(s_ms)), 1),
    "fps": round(1000 / float(np.mean(s_ms)), 2),
    "n": len(s_ms),
}
print(f"  单阶段 640: {result['single_stage_640']['total_ms_avg']}ms ({result['single_stage_640']['fps']} fps)")

# ============ F. 视频速度 ============
print("[F] 视频速度...")
video = r"D:\bishe_env\videos\v_39722042.mp4"
from services.two_stage import two_stage
two_stage.load(DET, CLS)
t0 = time.time()
vstats, vel = two_stage.detect_video(video, r"D:\bishe_env\perf_test\perf_video_out.mp4",
                                     conf=0.25, frame_step=2, sick_thr=0.15)
result["video"] = {
    "frames": vstats["frames"],
    "sampled": vstats["sampled_frames"],
    "elapsed_s": round(vel, 1),
    "fps_overall": round(vstats["frames"] / vel, 2),
    "fps_sampled": round(vstats["sampled_frames"] / vel, 2),
    "infer_ms": vstats["avg_infer_ms"],
    "resolution": "960x540",
}
print(f"  {vstats['frames']} 帧 {vel:.1f}s → {result['video']['fps_overall']} fps 全帧 / "
      f"{result['video']['fps_sampled']} fps 采样帧")

# ============ G. 批量吞吐 ============
print("[G] 批量吞吐...")
throughput = []
for n in [1, 10, 50]:
    batch = random.sample(VAL, min(n, len(VAL)))
    t0 = time.time()
    for p in batch:
        img = imread_u(p)
        if img is None:
            continue
        r = det_model.predict(img, conf=0.25, imgsz=640, device="cpu", verbose=False)[0]
        h, w = img.shape[:2]
        crops = []
        for b in r.boxes:
            x1, y1, x2, y2 = [float(v) for v in b.xyxy[0].tolist()]
            bw, bh = x2 - x1, y2 - y1
            X1 = int(max(0, x1 - bw * 0.12)); Y1 = int(max(0, y1 - bh * 0.12))
            X2 = int(min(w, x2 + bw * 0.12)); Y2 = int(min(h, y2 + bh * 0.12))
            if X2 - X1 >= 12 and Y2 - Y1 >= 12:
                crops.append(img[Y1:Y2, X1:X2])
        if crops:
            cls_model.predict(crops, imgsz=224, device="cpu", verbose=False)
    el = time.time() - t0
    throughput.append({"n": len(batch), "elapsed_s": round(el, 2),
                       "per_img_ms": round(el / len(batch) * 1000, 1),
                       "img_per_s": round(len(batch) / el, 2)})
    print(f"  {len(batch)} 张: {el:.1f}s → {throughput[-1]['per_img_ms']}ms/张")
result["throughput"] = throughput

# ============ H. 内存 ============
print("[H] 内存占用...")
mem = {"baseline_mb": rss_mb()}
for _ in range(10):
    p = random.choice(VAL)
    img = imread_u(p)
    if img is not None:
        det_model.predict(img, conf=0.25, imgsz=640, device="cpu", verbose=False)
mem["after_10_infer_mb"] = rss_mb()
result["memory"] = mem
print("  ", mem)

# ============ K. 按目标大小分组的检测率 ============
print("[K] 目标大小分组...")
buckets = {"<32px": [0, 0], "32-64px": [0, 0], "64-128px": [0, 0], ">=128px": [0, 0]}
for p in VAL:
    stem = os.path.splitext(os.path.basename(p))[0]
    j = os.path.join(r"D:\毕业设计\dataset\raw\images", stem + ".json")
    if not os.path.exists(j):
        continue
    img = imread_u(p)
    if img is None:
        continue
    d = json.load(open(j, encoding="utf-8"))
    gts = []
    for s in d["shapes"]:
        xs = [q[0] for q in s["points"]]; ys = [q[1] for q in s["points"]]
        gts.append((min(xs), min(ys), max(xs), max(ys),
                    "healthy_chicken" if s["label"] == "healthy_chicken" else "sick_chicken"))
    r = det_model.predict(img, conf=0.25, imgsz=640, device="cpu", verbose=False)[0]
    preds = [(float(b.xyxy[0][0]), float(b.xyxy[0][1]), float(b.xyxy[0][2]), float(b.xyxy[0][3]))
             for b in r.boxes]
    used = set()
    for g in gts:
        w, h = g[2] - g[0], g[3] - g[1]
        side = min(w, h)
        key = "<32px" if side < 32 else "32-64px" if side < 64 else "64-128px" if side < 128 else ">=128px"
        buckets[key][0] += 1
        bi, bv = -1, 0
        for i, pr in enumerate(preds):
            if i in used:
                continue
            v = iou(g[:4], pr)
            if v > bv:
                bv, bi = v, i
        if bv >= 0.5:
            buckets[key][1] += 1
            used.add(bi)

size_rows = []
for k, (total, hit) in buckets.items():
    size_rows.append({"bucket": k, "gt": total, "hit": hit,
                      "recall": round(hit / total, 4) if total else 0})
    print(f"  {k}: {hit}/{total} = {size_rows[-1]['recall']*100:.1f}%")
result["by_size"] = size_rows

json.dump(result, open(os.path.join(OUT, "perf_data.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"\n已保存 {OUT}\\perf_data.json")
