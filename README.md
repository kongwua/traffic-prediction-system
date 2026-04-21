# 智能交通流量预测分析系统

基于华为云服务的城市交通实时监控与AI预测系统。

## 系统概述

本系统使用 **7种华为云服务** 构建完整的数据管道(无需ModelArts/DLV云服务):

```
数据采集 → 流式处理 → 存储 → AI预测 → 可视化
    DIS   →    DLI   →  RDS → 本地ML → Grafana
```

**AI预测方案**: 使用本地Python机器学习(Prophet/scikit-learn)，无需购买云AI服务。
**可视化方案**: 使用开源Grafana，无需购买DLV服务，成本更低。

### 使用场景

- 城市交通实时监控
- 交通流量智能预测
- 拥堵预警与高峰预警
- 课程设计/毕业设计项目

## 华为云服务

| 服务 | 用途 | 计费模式 |
|------|------|----------|
| DIS | 实时数据接入 | 按需 |
| DLI | Flink流处理 | 按需 |
| RDS | MySQL实时存储 | 按需 |
| DWS | 数据仓库(历史数据) | 按需 |
| OBS | 数据存储 | 按需 |
| ECS | 脚本运行环境 + Grafana | 按需 |
| VPC | 网络隔离 | 免费 |

**AI预测**: 本地Python ML(Prophet/scikit-learn)，无需云AI服务费用。
**可视化**: 开源Grafana，部署在ECS上，无需云可视化服务费用。

## 项目结构

```
traffic-prediction-system/
├── README.md                    # 本文件
├── requirements.txt             # Python依赖(含ML库)
├── config/
│   └── settings.yaml            # 全局配置(需修改占位符)
├── scripts/
│   ├── traffic_simulator.py     # 交通数据模拟器
│   ├── dis_publisher.py         # DIS数据写入器
│   ├── prediction_caller.py     # AI推理调用脚本
│   ├── local_ml_predictor.py    # 本地ML预测模块
│   ├── guangzhou_data_converter.py # 广州数据集转换
│   └── setup_cron.sh            # 定时任务配置
├── models/                      # 本地ML模型存储目录
├── grafana/                     # Grafana可视化配置
│   ├── dashboard.json           # 大屏配置JSON
│   ├── datasources.yaml         # 数据源配置
│   ├── dashboards.yaml          # 仪表板配置
│   └── docker-compose.yml       # Docker部署配置
├── flink/
│   └── traffic_streaming.sql    # DLI Flink SQL作业
├── database/
│   ├── rds_init.sql             # RDS表结构初始化
│   ├── dws_init.sql             # DWS表结构初始化
│   └ intersection_data.sql      # 路口维度数据
├── data/
│   └ training_data_100k.csv     # 训练数据(10万条)
│   └ sample_training_data.csv   # 示例数据
└── docs/
    └ deployment_guide.md        # 详细部署教程
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置华为云凭证

编辑 `config/settings.yaml`，替换占位符：

```yaml
huawei_cloud:
  region: "cn-north-4"
  project_id: "你的项目ID"
  ak: "你的AccessKey"
  sk: "你的SecretKey"
```

### 3. 测试数据模拟器

```bash
cd scripts
python traffic_simulator.py --batch 10
```

### 4. 完整部署

参见 `docs/deployment_guide.md` 详细步骤。

## 推理模式

本系统支持三种推理模式:

| 模式 | 说明 | 成本 | 推荐场景 |
|------|------|------|----------|
| **本地ML推理** | Prophet/RF/统计预测 | 免费 | 课程演示、开发测试(推荐) |
| **Mock推理** | 模拟预测数据 | 免费 | 快速测试、无数据时 |
| **ModelArts推理** | 云AI推理 | 按需 | 生产环境(需开通服务) |

默认使用本地ML推理(无需云AI服务)，适合课程演示。

### 本地ML预测器类型

| 类型 | 依赖 | 精度 | 适用场景 |
|------|------|------|----------|
| Prophet | prophet | 高 | 时间序列预测 |
| RandomForest | scikit-learn | 中 | 多特征预测 |
| Statistical | pandas | 中低 | 无额外依赖 |

使用方法:
```bash
python scripts/local_ml_predictor.py --train          # 训练模型
python scripts/local_ml_predictor.py --predict        # 执行预测
python scripts/prediction_caller.py --mode local_ml   # 本地ML推理
```

## 数据说明

### 训练数据来源

本项目使用 **Guangzhou Urban Traffic Speed Dataset** 作为训练数据来源。

**重要说明：**
- 原始数据集仅包含真实速度(speed)数据
- 流量(vehicle_count)是根据速度估算生成的，非真实测量值
- 估算规则：拥堵(<15km/h)→高流量，畅通(>35km/h)→低流量

如需真实流量数据，建议使用 PEMS03/04/07/08 数据集。

## 课程设计报告

本项目适用于广东工业大学"虚拟化与云计算"课程大作业的开放性课题部分。

### 报告材料

- 系统设计文档: `../docs/superpowers/specs/2026-04-19-traffic-prediction-system-design.md`
- 实施计划: `../docs/superpowers/plans/2026-04-19-traffic-prediction-implementation.md`
- 部署教程: `docs/deployment_guide.md` (含43张截图标注)
- 数据局限性说明: 设计文档第11.2节

### 截图要求

部署教程标注了43个截图位置，按步骤截图保存到 `docs/screenshots/` 目录。

## 常见问题

### DIS连接失败
检查AK/SK、项目ID、区域是否匹配。

### Flink作业启动失败
检查SQL语法、RDS连接参数、安全组规则。

### 本地ML模型未训练
运行: `python scripts/local_ml_predictor.py --train`

### Prophet安装失败
使用统计预测模式: `--type statistical`，无需Prophet。

### Grafana无法连接RDS
检查ECS安全组是否开放3000端口，检查RDS是否允许ECS内网访问。

## 成本预估

按华为云学生现金券约500元预算，测试周期1周:

| 服务 | 预估成本 |
|------|----------|
| ECS | ~50元 |
| RDS | ~80元 |
| DWS | ~100元 |
| DLI | ~60元 |
| 本地ML推理 | **免费** |
| Grafana可视化 | **免费** |
| 其他 | ~40元 |

**总计**: 约330元，使用本地ML+Grafana无需云AI/可视化费用。

**对比**: 如使用ModelArts需额外约100元，如使用DLV需开通云服务。

## 资源清理

课程结束后，释放资源避免持续计费：

1. 停止Flink作业
2. 停止/删除ECS实例
3. 删除RDS/DWS实例
4. 删除DIS通道
5. 清空OBS桶

详见 `docs/deployment_guide.md` 附录。

## 许可证

本项目仅供学习和课程设计使用。

## 参考文献

- Chen, X., et al. (2018). "Characterizing urban traffic speed evolution patterns." Transportation Research Part C. DOI: 10.5281/zenodo.1205229
- 华为云DIS/DLI官方文档
- Prophet时间序列预测: https://facebook.github.io/prophet/
- scikit-learn机器学习: https://scikit-learn.org/