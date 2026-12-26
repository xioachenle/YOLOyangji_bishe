# 训练报告 full_v1

- 模型: D:\bishe_env\yolov8n.pt
- 轮数: 100
- 分辨率: 640
- 设备: cpu
- 耗时: 219.6 分钟
- 训练/验证: 718 / 179 张
- 类别实例: {'healthy_chicken': 2413, 'sick_chicken': 577}

| 类别 | Precision | Recall | mAP50 | mAP50-95 |
|---|---|---|---|---|
| healthy_chicken | 0.735 | 0.783 | 0.818 | 0.427 |
| sick_chicken | 0.859 | 0.403 | 0.551 | 0.357 |
| **全部** | 0.797 | 0.593 | 0.685 | 0.392 |

权重: `D:\bishe_env\runs\full_v1\weights\best.pt`
