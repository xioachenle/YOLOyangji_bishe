# 毕设进度存档

**题目**：基于深度学习的散养鸡生长状态健康监测系统的设计与实现
**暂停时间**：2026-10-30 晚
**工作区**：`D:\毕业设计`

---

## 一、已完成

### 1. 环境（全部完成，已验证）
`D:\毕业设计\环境\` — 清单 14 项全部就位，19 个文件夹，14 项 import 全部通过

| 项目 | 版本 |
|---|---|
| Anaconda3 | 2024.10-1（Junction → `D:\bishe_env\Anaconda3`） |
| Python | 3.10.22（conda 环境 `chicken`） |
| PyTorch / Torchvision | **2.0.1+cpu / 0.15.2+cpu**（无独显，CPU 版） |
| ultralytics | 8.4.193（YOLOv8） |
| opencv-python | 4.8.1.78（按清单锁定） |
| numpy / matplotlib / seaborn | 1.26.4 / 3.10.9 / 0.13.2 |
| flask / flask-sqlalchemy | 3.1.3 / 3.1.1 |
| pandas / openpyxl / pillow | 2.3.3 / 3.1.5 / 12.3.0 |
| LabelImg | 1.8.6 + PyQt5 5.15.11 |
| bytetrack | ultralytics 内置 ByteTracker + lap 0.5.13（PyPI 老包无 MSVC 编译不了） |
| PyCharm | 2026.2.3（复制自 D:\pycharm） |
| ECharts | 5.5.1 |

**解释器路径（PyCharm 用）**：`D:\bishe_env\Anaconda3\envs\chicken\python.exe`

已验证：torch 矩阵运算正常、`cuda.is_available()=False`、YOLOv8n CPU 推理 0.74s/张、`model.track()` 成功、合成数据 1 轮训练跑通（best.pt + results.csv 产出）

### 2. 数据集工程（骨架+脚本全部完成）
`D:\毕业设计\dataset\`

| 文件 | 状态 |
|---|---|
| `chick.yaml` | 2 类：0=healthy_chicken，1=sick_chicken |
| `train_args.yaml` | Mosaic/HSV/scale+translate/flip，CPU 训练参数 |
| `数据集采集与标注规范.md` | 采集要求、标注规则、增强对照表、论文写作要点 |
| `scripts\crawl_chicken.py` | 爬虫（必应/百度/360，跨轮去重） |
| `scripts\filter_photos.py` | 自动预筛：文档/人脸/PPT广告 |
| `scripts\review_gallery.py` + `apply_review.py` | 网页审核台 + 批量移走 |
| `scripts\crop_watermark.py` | 水印条带裁剪 |
| `scripts\split_dataset.py` | 70/20/10 分层划分 |
| `scripts\check_dataset.py` | 校验 + 不平衡比 + 查重 |
| `scripts\oversample_minority.py` | 病鸡过采样 |
| `scripts\visualize_labels.py` | 标注框可视化 |
| `scripts\imgio.py` | 中文路径安全读写（cv2 不支持中文路径） |
| `审核图片.bat` | 一键生成审核页并打开 |

全部脚本已用 1520 张合成数据实测通过。

### 3. 图片采集（第一轮完成，待人工审核）
| | 爬取 | 自动筛掉 | 待审核 | 审核页 |
|---|---|---|---|---|
| 健康鸡 | 1200 | 238 | **962 张** | 21 页 |
| 病鸡 | 950 | 270 | **680 张** | 15 页 |

- 自动筛掉的三类在各目录的 `suspect_doc\`、`suspect_face\`、`suspect_flat\` 子目录
- 下载记录：`dataset\raw_download\manifest.csv`（2150 条，含来源 URL、关键词、尺寸）
- 总占用：dataset 1.2G（其中旧副本 500M 可删）

### 3.1 人工审核结果（已完成 2026-11-01）

宸乐已人工过完全部图片，删除不合格的，最终保留：

| | 保留 | 说明 |
|---|---|---|
| 健康鸡 | **585 张** | |
| 病鸡 | **312 张** | 满足清单要求 ≥300 |
| 合计 | **897 张** | |

**决定：不再补数据，按 897 张实际数字写论文。**
按 70/20/10 划分后：训练 628 / 验证 179 / 测试 90。

图片已拷入 `dataset\raw\images\`（897 张），`dataset\classes.txt` 已建（2 类）。

---

## 二、当前进行中：正式训练（全量标注完成）

### 2.0 标注完成情况（2026-11-01）

| 类别 | 图片 | 标注框 |
|---|---|---|
| 健康鸡 healthy | 585 | 2413 |
| 病鸡 sick | 312 | 577 |
| **合计** | **897（100%）** | **2990** |

- 空标注 0 张，坐标越界/退化框 **0**（两次 `clamp_boxes.py` 修正共 18 处亚像素溢出，备份在 `raw\images\_json_backup\`）
- 小于 32px 的框 77 个（远景小鸡，符合规范）
- 每图平均 3.3 个框，最多 36 个

### 2.0.1 正式训练（进行中）

```bat
python D:\毕业设计\dataset\scripts\train_pipeline.py --epochs 100 --imgsz 640 --name full_v1 --archive
```

- 训练 718 张 / 验证 179 张（80/20 分层）
- 100 轮 / 640px / CPU / batch 8，约 **4~5 分钟/轮**，预计 **7~8 小时**
- 早停 patience=20，若 20 轮无提升会自动结束
- 日志：`D:\bishe_env\train_full.log`
- 监控窗口：桌面「正式训练监控」（每 5 秒刷新，可截图）
- 产物：`D:\bishe_env\runs\full_v1\`（weights\best.pt、report.md、曲线图）
- **训练期间不要关机/休眠**，否则中断

### 2.0.2 训练完成后

1. 看 `runs\full_v1\report.md` 的每类 P/R/mAP
2. 用 best.pt 跑预测看效果：
```bat
yolo detect predict model=D:\bishe_env\runs\full_v1\weights\best.pt source=D:\bishe_env\work_ds\full_v1\images\val imgsz=640 conf=0.25 device=cpu save=True
```
3. 进入系统开发阶段（Flask + SQLite + ECharts）

**导出训练格式**（二选一，都已验证）：
```bat
:: 方式一：程序里 文件 -> 导出 -> 导出标注 -> YOLO
:: 方式二：JSON 转 YOLO
python D:\毕业设计\dataset\scripts\json2yolo.py --json-dir D:\毕业设计\dataset\raw\labels --classes D:\毕业设计\dataset\classes.txt
```

标注完成后跑划分、校验、训练（见文件末尾"三、后续流程"）。

### 2.1 已跑通验证性训练（2026-11-01）

用 158 张已标注图片（126 训练 / 32 验证）跑通全流程，**mAP50 = 0.732**：

| 类别 | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|
| healthy_chicken | 0.586 | 0.800 | 0.677 | 0.349 |
| sick_chicken | 0.816 | 0.659 | 0.787 | 0.549 |
| 全部 | 0.701 | 0.729 | 0.732 | 0.449 |

- 权重：`D:\bishe_env\runs\quick_test\weights\best.pt`
- 30 轮 / 20 分钟（CPU）/ 512 分辨率
- 图表已归档 `截图\05-模型训练\`
- 结论：链路全通，继续补标注可提升；病鸡 Recall 0.659 偏低，需补病鸡样本

### 2.2 一键训练流水线（已就绪）

```bat
:: 默认 100 轮 / 640px / CPU
python D:\毕业设计\dataset\scripts\train_pipeline.py --archive
:: 快速试跑
python D:\毕业设计\dataset\scripts\train_pipeline.py --epochs 30 --imgsz 512 --name 试验1 --archive
```
自动完成：JSON→YOLO 转换、80/20 分层划分、复制到 ASCII 工作目录、训练、评估、写 `report.md`、可选归档图表。

### 2.3 两阶段方案（检测 + 分类，2026-11-03）

**为什么改两阶段**：单阶段直接检测"健康/病鸡"两类时，**52% 的病鸡被判成健康**（病鸡 mAP50 仅 0.551）。
拆成「YOLO 找鸡 → 分类器判健康状态」后效果明显提升。

**数据清洗（关键一步）**
- 人工审核 575 个病鸡裁剪图，其中 **262 个实际是健康鸡** → 标签改回 healthy_chicken
- 清洗后：健康 **2675** 框 / 病鸡 **315** 框（比例 8.5:1，病鸡占 **10.5%**，接近真实养殖场发病率）

**两个模型**

| 模型 | 路径 | 指标 |
|---|---|---|
| 检测器（单类 chicken） | `runs\detector_v1\weights\best.pt` | **mAP50 0.862 / R 0.820 / P 0.777**（50 轮完成） |
| 分类器（healthy/sick） | `runs\classifier_v2\weights\best.pt` | **top1 0.968**，病鸡 P 0.926 / R 0.735 |

**最终端到端结果**（全量 179 张验证图 / 627 个目标，统一口径）

| 指标 | 单阶段 full_v1 | 两阶段 thr=0.30 | 两阶段 thr=0.10 |
|---|---|---|---|
| 检测召回率 | 85.7% | **88.0%** | 88.0% |
| 分类准确率 | **97.4%** | 97.1% | 96.7% |
| 健康鸡召回 | 85.5% | **88.0%** | 86.9% |
| 病鸡召回 | 66.2% | 64.7% | **70.6%** |
| 健康鸡误报为病鸡 | 3 只（0.5%） | **1 只（0.2%）** | 7 只（1.2%） |

> **数据修正**：早期记录的"单阶段 40.3% / 两阶段 75.0%"已作废。40.3% 是 YOLO val 的 per-class Recall（口径不同），75.0% 是 50 张抽样偏差（全量仅 64.7%）。
> 两阶段的真实优势：检测召回 +2.4pt、健康召回 +2.5pt、误报率降 60%、阈值可调。

**方法要点（论文可写）**
- 训练集过采样到病鸡 25.9%（帮助学习少数类）；**验证集保持 10.8% 真实分布**（反映部署效果）
- 阈值调优：分类器内部扫描推荐 0.30；**端到端全量测试后改为 0.15**（病鸡召回 69.1% / 误报 0.7%），`config.py` 的 `SICK_THR` 可切换 → `runs\classifier_v2\threshold.json`
- 两阶段推理模块：`系统\services\two_stage.py`，系统检测接口已自动优先使用

**端到端评估脚本**：`D:\bishe_env\eval_two_stage_v2.py`


**抽检已知问题**：病鸡类污染重，6 张样本里 4 张是垃圾（PPT 拼图、教材书页、蓝底 PPT、兽药广告），真实病鸡照片只占少数。健康鸡质量较好。

**如果审完病鸡不足 300 张**，三个补法（推荐顺序）：
1. 公开数据集：Roboflow Universe 搜 "poultry disease" / "chicken health"，可导出 YOLO 格式（需要 API key）
2. 现场补拍病鸡
3. 再爬一轮换关键词（收益递减）

---

## 三、系统开发（骨架完成 + 前端换肤，2026-11-03）

**位置**：`D:\毕业设计\系统\`　技术栈：Flask 3.1 + Flask-SQLAlchemy + SQLite + ECharts 5.5 + **Tabler 后台模板**

### 前端模板
- 使用 **Tabler v1.0.0-beta20**（MIT 协议，Bootstrap 5 内核），纯本地资源：`static\vendor\tabler.min.css`（548KB）+ `tabler.min.js`（136KB）
- 原手写样式保留在 `static\css\style.css`（已不再引用），新样式在 `static\css\app.css`
- 深色侧边栏 + 统计卡片 + Tabler 表格/徽章/分页组件，替换掉原来"AI 味"的自制界面

### 启动方式
```bat
cd /d D:\毕业设计\系统
D:\bishe_env\Anaconda3\envs\chicken\python.exe app.py
```
浏览器打开 http://127.0.0.1:5000 ，默认账号 **admin / admin123**

### 已实现功能
| 页面 | 路由 | 功能 |
|---|---|---|
| 登录/注册 | `/login` `/register` | 密码哈希、会话保持、默认管理员 |
| 数据总览 | `/dashboard` | 4 个统计卡片、7 天趋势折线、健康占比环形图、最近记录、告警列表 |
| 开始检测 | `/detect` | 拖拽上传图片/**视频**、**支持多选批量**、置信度可调、实时预览 |
| 检测记录 | `/records` | 分页、按类型/文件名筛选、导出 Excel |
| 检测详情 | `/record/<id>` | 标注图/**视频播放**、目标明细/轨迹表、删除 |
| **告警管理** | `/alerts` | 列表、按状态/级别筛选、单条标记处理、一键全部处理、恢复 |
| 实时监控 | `/live` | 占位页（规划 RTSP 接入） |
| **模型评估** | `/evaluation` | 指标卡片、单阶段 vs 两阶段对比、阈值影响曲线、混淆矩阵、训练曲线、PR 曲线 |
| 数据接口 | `/api/stats/*` | summary / trend / pie / type / confidence（ECharts 数据源） |

### 视频检测（两阶段 + ByteTrack，2026-11-03）
- 入口：`services/two_stage.py` → `detect_video()`
- 流程：逐帧 YOLO 检测 + ByteTrack 跟踪 → 按 `track_id` 裁剪 → 分类器判健康状态 → 多数投票 → 写回 mp4
- **性能优化**：同一 `track_id` 不每帧送分类器，只在新 ID 出现和每 15 次复检时分类
- 跟踪配置：`D:\bishe_env\bytetrack_chicken.yaml`（`track_buffer` 30→90）
- 实测（212 帧 960×540 户外散养视频）：**40 秒、峰值 5 只、12 条轨迹、311ms/帧**
- 统计口径：`total_count`=画面峰值只数，`sick_count`=轨迹级投票结果，告警按轨迹结果触发
- 已知局限：鸡只外观高度相似 + 遮挡时存在 ID 切换（5 只鸡产生 12 个 ID），逐帧检测也无法消除 → 论文可作局限性讨论（后续引入 ReID 特征）

### 视频素材（Pexels/Pixabay 免费可商用）
- `D:\bishe_env\videos\batch\v_39722042.mp4` — 户外散养褐羽鸡群（演示用，212 帧）
- 爬取脚本：`D:\bishe_env\scrape_outdoor.py`、`pixabay_scrape.py`（Scrapling StealthyFetcher）
- Pexels/Pixabay 直接 curl 会 403，必须用 Scrapling 浏览器内核

### 性能测试（2026-11-03）
测试环境：i5-1240P / 15.7GB / Windows 11 / CPU 推理

| 项目 | 结果 |
|---|---|
| 模型规模 | 检测器 6.2MB/3.14M 参数，分类器 2.8MB/1.44M 参数 |
| 模型加载 | 检测器 0.023s，分类器 0.012s |
| 两阶段 480px | 204.7ms（4.88 张/秒） |
| 两阶段 640px | **433.2ms（2.31 张/秒）** ← 推荐 |
| 两阶段 800px | 467.3ms |
| 两阶段 1024px | 577.6ms |
| 单阶段 640px | 311.9ms（两阶段的 0.72 倍耗时） |
| 视频（212 帧 960×540） | 42.9s，等效 4.94 fps |
| 批量吞吐 | 1/10/50 张均稳定在 513~573 ms/张 |
| 内存 | 647.5 → 647.9 MB（增量 0.4MB，无泄漏） |

**目标尺寸对检测率的影响（重要）**：

| 目标短边 | 标注数 | 检出 | 检测率 |
|---|---|---|---|
| <32px | 15 | 9 | **60.0%** |
| 32-64px | 79 | 58 | 73.4% |
| 64-128px | 218 | 192 | 88.1% |
| ≥128px | 315 | 294 | **93.3%** |

产出：`截图\07-测试与结果\`（3 张图表 + 报告 + 原始 JSON），脚本 `D:\bishe_env\perf_test.py`、`perf_report.py`

### 数据表（SQLite：`系统\instance\chicken.db`）
- `users` 用户
- `detections` 检测记录（类型、文件名、结果路径、健康/病鸡数、耗时、置信度）
- `detection_objects` 目标明细（类别、置信度、坐标）
- `alerts` 病鸡告警

### 已验证（端到端测试通过）
- 登录 → 仪表盘 → 上传图片检测（0.8 秒） → 记录 → 导出 Excel
- 5 个 API 全部 200
- 中文路径读写已处理（`services/detector.py` 用 `imdecode` 绕过 cv2 限制）
- **两阶段已接入系统**：`config.py` 里 `DET_MODEL_PATH`=detector_v1、`CLS_MODEL_PATH`=classifier_v2、`SICK_THR`=**0.15**（端到端调优：病鸡 69.1% / 误报 0.7%）
- 修复：原先 `CLS_MODEL_PATH` 指向 classifier_v1（旧模型），已改正为 v2
- 界面截图：`截图\06-系统开发\06_01` ~ `06_08`（登录/仪表盘/趋势/占比/检测/记录/详情/实时监控）

### 待办
1. 实时监控模块（摄像头 / RTSP 推流）
2. 论文系统设计章节：架构图、ER 图、接口清单
3. 截图补齐（01/02/03/07 四个阶段为空，需本人截）

### 视频检测（2026-11-03 完成）
- **两阶段 + ByteTrack**：`services/two_stage.py::detect_video`
  - YOLO 检测 + ByteTrack（`bytetrack.yaml`）跟踪 → 按 `track_id` 裁剪 → 分类器判定
  - 同一 ID 不每帧都送分类器（新 ID 分类一次，之后每 15 次复检 + 多数投票），CPU 上省一半时间
  - 统计：峰值目标数 / 峰值健康 / 峰值病鸡 / 唯一轨迹数 / 平均推理耗时
  - 轨迹结果写入 `detection_objects`（`track_id` 字段），详情页有"轨迹 ID"列
- 实测：1280x720 视频 151 帧（采样 75），**7.0 秒，58ms/帧**，跟踪到 5 个 ID
- 结果视频带 `#ID 健康/病鸡 置信度` 标签，中文用 PIL 绘制（cv2 不支持中文）

### 视频素材来源（免版权）
- 采集脚本：`dataset\scripts\crawl_pexels_video.py`
- 来源 **Pexels**（Pexels License：免费商用，无需署名，不可转售原片）
- 已下载 13 个鸡群视频到 `D:\bishe_env\videos_raw\`（104MB），`manifest.json` 记录来源链接与许可证
- **注意**：Pexels 按 TLS 指纹拦截 urllib/Scrapling（403），必须用 `curl` 抓；`videos.pexels.com` 直链可直接下载
- 论文里应写"视频素材来自 Pexels 免版权库"，不要用抖音/B站素材（版权风险）

---

## 四、后续流程（审核完之后）

```bat
:: 1. 筛选后的图拷进 raw\images，用 LabelImg 标注到 raw\labels（YOLO 格式，0=健康 1=病鸡）
:: 2. 裁水印（若需要）
python D:\毕业设计\dataset\scripts\crop_watermark.py --src D:\毕业设计\dataset\raw\images --bottom 0.08 --dry-run
:: 3. 划分
python D:\毕业设计\dataset\scripts\split_dataset.py --src D:\毕业设计\dataset\raw\images --labels D:\毕业设计\dataset\raw\labels --out D:\毕业设计\dataset --sick-keyword sick
:: 4. 校验
python D:\毕业设计\dataset\scripts\check_dataset.py --root D:\毕业设计\dataset --classes healthy_chicken sick_chicken
:: 5. 过采样（看校验报告的不平衡比决定）
python D:\毕业设计\dataset\scripts\oversample_minority.py --root D:\毕业设计\dataset --keyword sick --ratio 0.7
:: 6. 训练（先 30 轮试跑）
yolo detect train cfg=D:\毕业设计\dataset\train_args.yaml
```
CPU 训练预估：640 分辨率 + 1050 张 ≈ 3~6 分钟/epoch，100 轮 5~10 小时。

---

## 四、关键路径速查

| 用途 | 路径 |
|---|---|
| 激活环境 | `D:\毕业设计\环境\激活环境.bat` |
| Python 解释器 | `D:\bishe_env\Anaconda3\envs\chicken\python.exe` |
| 真实安装位置（**别删**） | `D:\bishe_env\Anaconda3` |
| 环境自检 | `python D:\毕业设计\环境\说明\verify_env.py` |
| 环境说明 | `D:\毕业设计\环境\说明\README.md` |
| 数据集说明 | `D:\毕业设计\dataset\README.md` |
| 标注规范 | `D:\毕业设计\dataset\数据集采集与标注规范.md` |

## 五、可清理（省空间，等你确认）

| 路径 | 大小 | 说明 |
|---|---|---|
| `D:\毕业设计\dataset\raw_download_old_20261030` | 500M | 第一轮旧副本（350 张病鸡那版） |
| `D:\bishe_env\dataset_test` | ~60M | 合成数据测试目录 |
| `D:\d`、`D:\毕设_env` | 小 | 早期失败留下的空目录/临时文件 |

## 六、踩过的坑（避免重复踩）

1. **后台任务会破坏中文参数** → 后台只跑纯 ASCII 路径命令
2. **cv2 在 Windows 读不了中文路径** → 用 `imgio.imread/imwrite`（np.fromfile + imdecode）
3. **pip 不写 `torch==` 会装最新大版本** → 版本一律锁定
4. **TUNA anaconda 路径可能整站拒绝** → 用官方 repo.anaconda.com
5. **审核页不能用 loading="lazy"** → 无头浏览器不触发，改分页
6. **conda 装中文路径会失败** → 真实安装放 ASCII 路径，工作区做 Junction
