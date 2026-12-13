# Road-Damage-Detection
基于深度学习的道路病害智能检测与辅助分析系统

## 训练与评估约定

- 正式训练只使用 train 集训练，用 val 集做模型选择和参数调整。
- `scripts/train_yolov8.py` 默认**不会**在训练结束后评估 test 集；只有显式传入 `--eval-test` 才会执行一次测试集评估。
- 测试集只在最终确认模型后使用一次，避免反复调参造成信息泄漏。
- `scripts/evaluate_yolov8.py` 支持 `--split val` 或 `--split test`，可独立评估。
- `scripts/smoke_test.py` 只抽取 120/40/40 张做 2 epoch 流程测试，**不是正式模型评估**，其结果不能写入实验报告。
