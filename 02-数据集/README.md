# 数据集工程（YOLOv8 格式）

对应清单：**1500 张 / 训练 1050(70%) / 验证 300(20%) / 测试 150(10%) / 病鸡 ≥300 张**

## 目录结构

```
D:\毕业设计\dataset\
├── raw_download\          爬虫下载区（healthy\ sick\ 两个子目录 + manifest.csv）
├── raw\images\            原始图片（人工筛选后放这里，划分前共 1500 张）
├── raw\labels\            原始标注（LabelImg 输出的 YOLO txt）
├── images\train|val|test\ 划分后的图片
├── labels\train|val|test\ 划分后的标签
├── runs\                  训练输出（weights、混淆矩阵、PR 曲线、loss 曲线）
├── chick.yaml             数据配置：路径 + 类别名
├── train_args.yaml        训练配置：Mosaic / HSV / 缩放裁剪 / 翻转 / 超参
├── scripts\
│   ├── crawl_chicken.py       图片爬虫（必应/百度/360，健康/病鸡分目录，跨轮去重）
│   ├── filter_photos.py       自动预筛：文档类 / 人脸类 / PPT广告纯色背景
│   ├── review_gallery.py      生成网页审核台（点选剔除 + 导出清单）
│   ├── apply_review.py        按清单把剔除图片移到 rejected\
│   ├── crop_watermark.py      底部水印条带裁剪（标注前做）
│   ├── imgio.py               中文路径安全的图片读写（cv2 不支持中文路径）
│   ├── split_dataset.py       70/20/10 分层划分（病鸡按比例分配，种子 42）
│   ├── check_dataset.py       校验：数量、类别分布、不平衡比、重复图、标签格式
│   ├── oversample_minority.py 病鸡过采样（仅 train，带轻量增强）
│   └── visualize_labels.py    标注框可视化抽查
├── 审核图片.bat            一键生成两个审核页并打开
├── 数据集采集与标注规范.md   ← 采集要求、标注规则、增强对照表、论文写作要点
├── split_report.txt        划分报告（脚本生成）
└── check_report.txt        校验报告（脚本生成）
```

## 完整流程（顺序不能乱）

```bat
:: 0. 激活环境
D:\毕业设计\环境\激活环境.bat

:: 1. 爬图（健康 1200 / 病鸡 350，落到 raw_download\healthy、raw_download\sick）
python D:\毕业设计\dataset\scripts\crawl_chicken.py --out D:\毕业设计\dataset\raw_download --healthy 1200 --sick 350

:: 2. 人工筛选：删掉无关图、卡通图、水印太重的图；病鸡图要确认确实患病
::    （爬取的图必须过一遍，这一步不能省）

:: 3. 裁水印（先 dry-run 看效果，再实际裁）
python D:\毕业设计\dataset\scripts\crop_watermark.py --src D:\毕业设计\dataset\raw_download\healthy --bottom 0.08 --dry-run

:: 4. 筛选后图片拷进 raw\images，用 LabelImg 标注到 raw\labels
::    标注格式选 YOLO，类别 id：0=healthy_chicken 1=sick_chicken

:: 5. 划分
python D:\毕业设计\dataset\scripts\split_dataset.py --src D:\毕业设计\dataset\raw\images --labels D:\毕业设计\dataset\raw\labels --out D:\毕业设计\dataset --sick-keyword sick

:: 6. 校验
python D:\毕业设计\dataset\scripts\check_dataset.py --root D:\毕业设计\dataset --classes healthy_chicken sick_chicken

:: 7. 抽查标注质量
python D:\毕业设计\dataset\scripts\visualize_labels.py --root D:\毕业设计\dataset --split val --limit 20 --classes healthy_chicken sick_chicken

:: 8. 过采样（看校验报告的不平衡比决定是否做）
python D:\毕业设计\dataset\scripts\oversample_minority.py --root D:\毕业设计\dataset --keyword sick --ratio 0.7

:: 9. 训练（CPU，先 30 轮试跑）
yolo detect train cfg=D:\毕业设计\dataset\train_args.yaml
```

## 已验证

用 1520 张合成数据（1200 健康 + 300 病鸡 + 20 遮挡）实测：
- 划分：train 1064 / val 304 / test 152，病鸡在三集合均为 19.7%（分层生效）
- 校验：类别不平衡比 7.56:1 正确算出，格式问题 0 条
- 过采样：病鸡实例 210 → 1201，达到 70% 目标占比
- 可视化：标注框正确绘制

## 类别方案（已确认）

`chick.yaml` 按 **2 类**配置：`0: healthy_chicken`（健康鸡）、`1: sick_chicken`（病鸡）。
标注时 LabelImg 里类别 id 必须与之一致，否则训练时标签错位。
