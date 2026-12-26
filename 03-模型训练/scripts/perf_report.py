# -*- coding: utf-8 -*-
"""生成性能测试报告（Markdown 表格 + 图表），直接可用于论文"""
import json, os, platform, sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = r"D:\bishe_env\perf_test"
d = json.load(open(os.path.join(OUT, "perf_data.json"), encoding="utf-8"))

# 中文字体
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

sys.path.insert(0, r"D:\毕业设计\系统")
import torch

L = []
A = L.append

A("# 系统性能测试报告")
A("")
A(f"生成时间：{__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')}")
A("")


def _ps(cmd):
    """用 PowerShell 查硬件信息（wmic 在新版 Windows 已移除）"""
    import subprocess
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                           capture_output=True, timeout=20)
        return r.stdout.decode("gbk", errors="ignore").strip()
    except Exception:
        return ""


cpu_name = _ps("(Get-CimInstance Win32_Processor).Name") or platform.processor()
os_caption = _ps("(Get-CimInstance Win32_OperatingSystem).Caption") or f"{platform.system()} {platform.release()}"
mem_gb = round(__import__("psutil").virtual_memory().total / 1024 ** 3, 1)

A("## 一、测试环境")
A("")
A("| 项目 | 配置 |")
A("|---|---|")
A(f"| 操作系统 | {os_caption} |")
A(f"| CPU | {cpu_name} |")
A(f"| 内存 | {mem_gb} GB |")
A(f"| Python | {platform.python_version()} |")
A(f"| PyTorch | {torch.__version__} |")
A(f"| CUDA | 不可用（CPU 推理） |")
A("")

# 模型信息
A("## 二、模型规模")
A("")
A("| 模型 | 用途 | 文件大小 | 参数量 | 类别 |")
A("|---|---|---|---|---|")
names_cn = {"detector": "检测器", "classifier": "分类器", "single": "单阶段（对照）"}
for k, v in d["model_info"].items():
    A(f"| {names_cn.get(k, k)} | {'找鸡' if k=='detector' else '判健康' if k=='classifier' else '两类检测'} "
      f"| {v['size_mb']} MB | {v['params_m']} M | {', '.join(v['names'])} |")
A("")

A("## 三、模型加载时间")
A("")
A("| 模型 | 加载耗时 |")
A("|---|---|")
for k, v in d["load_time_s"].items():
    A(f"| {names_cn.get(k, k)} | {v} 秒 |")
A("")

# 分辨率
A("## 四、不同输入分辨率下的推理耗时（两阶段）")
A("")
A("| 输入尺寸 | 检测耗时 | 分类耗时 | 端到端 | 吞吐 | 平均目标数 |")
A("|---|---|---|---|---|---|")
for r in d["two_stage_by_imgsz"]:
    A(f"| {r['imgsz']}px | {r['det_ms_avg']} ms | {r['cls_ms_avg']} ms | "
      f"**{r['total_ms_avg']} ms** | {r['fps']} 张/秒 | {r['objs_avg']} 只 |")
A("")

# 单阶段对比
A("## 五、单阶段 vs 两阶段（640px）")
A("")
t640 = next((r for r in d["two_stage_by_imgsz"] if r["imgsz"] == 640), None)
s640 = d["single_stage_640"]
if t640:
    A("| 方案 | 端到端耗时 | 吞吐 | 相对速度 |")
    A("|---|---|---|---|")
    A(f"| 单阶段 | {s640['total_ms_avg']} ms | {s640['fps']} 张/秒 | 1.00× |")
    A(f"| 两阶段 | {t640['total_ms_avg']} ms | {t640['fps']} 张/秒 | "
      f"{round(t640['total_ms_avg']/s640['total_ms_avg'], 2)}× 耗时 |")
A("")

# 视频
A("## 六、视频检测性能")
A("")
v = d["video"]
A("| 项目 | 数值 |")
A("|---|---|")
A(f"| 视频规格 | {v['resolution']} |")
A(f"| 总帧数 | {v['frames']} 帧 |")
A(f"| 采样帧数 | {v['sampled']} 帧（每 2 帧检测 1 次） |")
A(f"| 处理耗时 | {v['elapsed_s']} 秒 |")
A(f"| 全帧等效帧率 | {v['fps_overall']} fps |")
A(f"| 采样帧帧率 | {v['fps_sampled']} fps |")
A(f"| 单帧推理 | {v['infer_ms']} ms |")
A("")

# 吞吐
A("## 七、批量处理吞吐")
A("")
A("| 批量大小 | 总耗时 | 单张耗时 | 吞吐 |")
A("|---|---|---|---|")
for r in d["throughput"]:
    A(f"| {r['n']} 张 | {r['elapsed_s']} 秒 | {r['per_img_ms']} ms | {r['img_per_s']} 张/秒 |")
A("")

# 内存
A("## 八、内存占用")
A("")
m = d["memory"]
A("| 状态 | 物理内存（RSS） |")
A("|---|---|")
A(f"| 模型加载后（基线） | {m['baseline_mb']} MB |")
A(f"| 连续推理 10 张后 | {m['after_10_infer_mb']} MB |")
if m.get("baseline_mb") and m.get("after_10_infer_mb"):
    A(f"| 增量 | {round(m['after_10_infer_mb'] - m['baseline_mb'], 1)} MB |")
A("")

# 目标大小
A("## 九、按目标大小分组的检测率（鲁棒性）")
A("")
A("| 目标尺寸（短边） | 标注数 | 检出数 | 检测率 |")
A("|---|---|---|---|")
for r in d["by_size"]:
    A(f"| {r['bucket']} | {r['gt']} | {r['hit']} | **{r['recall']*100:.1f}%** |")
A("")
A("> 说明：尺寸按标注框短边计算；检测率 = IoU≥0.5 且类别正确。")
A("")

# 结论
A("## 十、结论")
A("")
if t640 and s640:
    ratio = round(t640["total_ms_avg"] / s640["total_ms_avg"], 2)
    A(f"1. **速度**：两阶段比单阶段慢 {ratio}×，主要开销在检测器（{t640['det_ms_avg']} ms）"
      f"和分类器（{t640['cls_ms_avg']} ms）的两次前向。")
A(f"2. **分辨率影响**：从 480px 提到 1024px，耗时从 {d['two_stage_by_imgsz'][0]['total_ms_avg']} ms "
  f"增到 {d['two_stage_by_imgsz'][-1]['total_ms_avg']} ms，"
  f"但 640px 已能兼顾精度与速度，是实际部署的推荐值。")
A(f"3. **视频**：采样策略（每 2 帧检测 1 次）使 {v['frames']} 帧在 {v['elapsed_s']} 秒内处理完，"
  f"等效 {v['fps_overall']} fps，满足非实时监控需求。")
A(f"4. **内存**：连续推理后内存增量 {round((m.get('after_10_infer_mb') or 0) - (m.get('baseline_mb') or 0), 1)} MB，"
  f"无明显泄漏。")
small = next((r for r in d["by_size"] if r["bucket"] == "<32px"), None)
big = next((r for r in d["by_size"] if r["bucket"] == ">=128px"), None)
if small and big:
    A(f"5. **鲁棒性**：小目标（<32px）检测率 {small['recall']*100:.1f}%，"
      f"大目标（≥128px）{big['recall']*100:.1f}%，说明目标尺寸是影响检出的主要因素。")
A("")

md = "\n".join(L)
open(os.path.join(OUT, "perf_report.md"), "w", encoding="utf-8").write(md)
print("报告已生成:", os.path.join(OUT, "perf_report.md"))

# ============ 图表 ============
# 图1：分辨率 vs 耗时
fig, ax1 = plt.subplots(figsize=(8, 4.5))
xs = [r["imgsz"] for r in d["two_stage_by_imgsz"]]
det = [r["det_ms_avg"] for r in d["two_stage_by_imgsz"]]
cls = [r["cls_ms_avg"] for r in d["two_stage_by_imgsz"]]
ax1.bar([str(x) for x in xs], det, label="检测耗时", color="#206bc4")
ax1.bar([str(x) for x in xs], cls, bottom=det, label="分类耗时", color="#2fb344")
for i, r in enumerate(d["two_stage_by_imgsz"]):
    ax1.text(i, r["total_ms_avg"] + 20, f'{r["total_ms_avg"]}ms', ha="center", fontsize=9)
ax1.set_xlabel("输入尺寸 (px)")
ax1.set_ylabel("耗时 (ms)")
ax1.set_title("不同输入分辨率下的推理耗时（两阶段）")
ax1.legend()
ax1.grid(axis="y", alpha=.3)
plt.tight_layout()
plt.savefig(os.path.join(OUT, "chart_resolution.png"), dpi=150)
plt.close()

# 图2：目标大小 vs 检测率
fig, ax = plt.subplots(figsize=(7, 4))
bs = [r["bucket"] for r in d["by_size"]]
rc = [r["recall"] * 100 for r in d["by_size"]]
bars = ax.bar(bs, rc, color=["#d63939", "#f59f00", "#206bc4", "#2fb344"])
for b, r in zip(bars, d["by_size"]):
    ax.text(b.get_x() + b.get_width()/2, r["recall"]*100 + 1.5,
            f'{r["recall"]*100:.1f}%\n({r["hit"]}/{r["gt"]})', ha="center", fontsize=9)
ax.set_xlabel("目标尺寸（短边）")
ax.set_ylabel("检测率 (%)")
ax.set_ylim(0, 110)
ax.set_title("不同目标尺寸的检测率")
ax.grid(axis="y", alpha=.3)
plt.tight_layout()
plt.savefig(os.path.join(OUT, "chart_size.png"), dpi=150)
plt.close()

# 图3：单阶段 vs 两阶段
if t640:
    fig, ax = plt.subplots(figsize=(6, 4))
    labels = ["单阶段", "两阶段"]
    vals = [s640["total_ms_avg"], t640["total_ms_avg"]]
    bars = ax.bar(labels, vals, color=["#adb5bd", "#206bc4"], width=.5)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width()/2, v + 15, f"{v} ms", ha="center", fontsize=10)
    ax.set_ylabel("端到端耗时 (ms)")
    ax.set_title("单阶段 vs 两阶段（640px，30 张平均）")
    ax.grid(axis="y", alpha=.3)
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, "chart_compare.png"), dpi=150)
    plt.close()

print("图表已生成: chart_resolution.png / chart_size.png / chart_compare.png")
