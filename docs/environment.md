# 环境与依赖说明（成员2）

## 本阶段（第一阶段复核）允许使用
- Python 3（建议 3.10+）
- 标准库：hashlib、os、random、collections、csv、argparse、datetime
- 可选：Pillow（仅用于读取图片分辨率、可视化抽查；不安装 Ultralytics）

## 本阶段禁止
- 不安装 Ultralytics / YOLO 训练框架
- 不训练模型
- 不删除、不去重、不改标签、不重划分原始数据

## 复核脚本运行方式（数据到位后）
```powershell
cd D:\study\AI\RoadDamageProject
python scripts\audit_stage1.py
```
若压缩包或解压目录位置不同，可通过参数指定：
```powershell
python scripts\audit_stage1.py --zip <压缩包路径> --data-dir <解压目录> --report <报告路径>
```

## 复核通过、人工确认后再启用
- `scripts\split_dataset.py`：划分 train/val/test，生成 `data.yaml`
- `scripts\stats_and_preview.py`：类别统计 CSV + 标注抽查可视化
