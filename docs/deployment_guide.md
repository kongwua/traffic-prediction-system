# 智能交通流量预测分析系统 - 手动配置教程

## 目录

1. [准备工作](#1-准备工作)
2. [华为云服务开通](#2-华为云服务开通)
3. [数据库初始化](#3-数据库初始化)
4. [代码部署](#4-代码部署)
5. [DLI Flink作业配置](#5-dli-flink作业配置)
6. [本地机器学习训练与推理](#6-本地机器学习训练与推理)
7. [Grafana可视化大屏配置](#7-grafana可视化大屏配置)
8. [系统联调测试](#8-系统联调测试)
9. [容器化部署教程](#9-容器化部署教程)
10. [常见问题排查](#10-常见问题排查)

---

## 1. 准备工作

### 1.1 需要的材料

- 华为云账号（已开通，有现金券）
- 课程设计报告模板（课程大作业-虚拟化与云计算-模版.docx）
- 本项目代码文件（traffic-prediction-system目录）

### 1.2 时间规划

| 阶段 | 内容 | 预计时间 |
|------|------|----------|
| 第1-2天 | 华为云服务开通 | 2天 |
| 第3天 | 数据库初始化 + 代码部署 | 1天 |
| 第4-5天 | DLI Flink作业 + 本地ML训练 | 2天 |
| 第6天 | Grafana大屏配置 | 1天 |
| 第7天 | 联调测试 + 截图 | 1天 |
| 第8-10天 | 报告撰写 | 3天 |

### 1.3 截图保存位置

所有配置截图保存到 `docs/screenshots/` 目录，用于报告附录。

---

## 2. 华为云服务开通

### 2.1 登录华为云控制台

**步骤:**
1. 打开浏览器访问: https://console.huaweicloud.com
2. 输入账号密码登录
3. 确认区域选择 **华北-北京四**（左侧下拉菜单）

**截图:** 保存为 `01_console_login.png`

---

### 2.2 创建VPC虚拟私有云

**目的:** 所有服务需要在同一个VPC内网互通

**步骤:**

1. 控制台首页 → 点击左侧 **服务列表** → **网络** → **虚拟私有云 VPC**

2. 点击 **创建虚拟私有云**

3. 填写配置参数:
   ```
   区域:华北-北京四
   名称: traffic-vpc
   CIDR: 192.168.0.0/16
   
   子网配置:
   - 名称: traffic-subnet
   - CIDR: 192.168.0.0/24
   ```

4. 点击 **立即创建** → 等待创建完成（约1分钟）

5. 返回VPC列表，确认 `traffic-vpc` 状态为 **已创建**

**截图:** 保存为 `02_vpc_created.png`

---

### 2.3 申请弹性公网IP（EIP）

**目的:** ECS需要公网IP才能SSH登录

**步骤:**

1. 服务列表 → **网络** → **弹性公网IP和带宽 EIP**

2. 点击 **购买弹性公网IP**

3. 配置参数:
   ```
   区域:华北-北京四
   计费模式:按需计费
   线路类型: 全动态BGP
   带宽大小: 5 Mbit/s
   带宽计费模式:按带宽计费
   购买数量: 1
   ```

4. 点击 **立即购买** → 确认订单

5. 返回EIP列表，记录分配的公网IP地址（如: 119.3.xxx.xxx）

**截图:** 保存为 `03_eip_created.png`

---

### 2.4 开通DIS数据接入服务

**目的:** 接收实时交通流量数据流

**步骤:**

1. 服务列表 → **大数据** → **数据接入服务 DIS**

2. 如果是首次使用，点击 **开通服务**（免费试用）

3. 点击 **购买数据通道**

4. 配置参数:
   ```
   区域:华北-北京四
   通道名称: traffic-flow-stream
   通道类型: 普通
   分区数量: 3
   数据格式: JSON
   生命周期: 24 小时
   自动扩缩分区: 关闭
   ```

5. 点击 **立即购买** → 确认订单

6. 返回通道列表，确认状态为 **正常运行**

![image-20260421092031772](assets/image-20260421092031772.png)

---

### 2.5 开通RDS云数据库MySQL

**目的:** 存储实时统计结果和AI预测结果

**步骤:**

1. 服务列表 → **数据库** → **云数据库 RDS**

2. 点击 **购买数据库实例**

3. 配置参数（重要！）:
   ```
   区域:华北-北京四
   计费模式:按需计费
   
   实例配置:
   - 数据库引擎: MySQL
   - 版本: 5.7
   - 实例类型: 单机
   - 存储类型: SSD云盘
   
   规格配置:
   - CPU架构: 鲲鹏通用增强型
   - 规格: 2 vCPUs | 4 GB
   
   存储空间: 20 GB
   
   网络配置（关键！）:
   - 虚拟私有云: traffic-vpc（必须选择之前创建的）
   - 子网: traffic-subnet
   - 安全组: 自动创建（或选择已有）
   
   数据库配置:
   - 实例名称: traffic-rds
   - 管理员账号: root
   - 管理员密码: 自己设置（记住！）
   ```

4. 点击 **立即购买** → 确认订单

5. 等待实例创建完成（约5-10分钟）

6. 点击实例名称进入详情页 → **连接管理** → 记录 **内网IP地址**（如: 192.168.0.216）

![image-20260421092320263](assets/image-20260421092320263.png)

---

### 2.6 开通DWS数据仓库服务

**目的:** 存储历史数据用于AI训练

**步骤:**

1. 服务列表 → **大数据** → **数据仓库服务 DWS**

2. 点击 **购买数据仓库集群**

3. 配置参数:
   ```
   区域:华北-北京四
   计费模式:按需计费
   
   集群配置:
   - 集群名称: traffic-dws
   - 集群版本: 选择最新稳定版
   - 集群类型: 标准型
   
   规格配置:
   - CPU架构: 鲲鹏
   - 节点规格: 选择最小规格（节约成本）
   - 节点数量: 3
   
   网络配置:
   - 虚拟私有云: traffic-vpc
   - 子网: traffic-subnet
   
   数据库配置:
   - 管理员账号: dbadmin
   - 管理员密码: 自己设置（记住！）
   ```

4. 点击 **立即购买** → 确认订单

5. 等待集群创建完成（约10-15分钟）

6. 点击集群名称进入详情页 → 记录 **内网IP地址**

![image-20260421230156806](assets/image-20260421230156806.png)



---

### 2.7 开通DLI数据湖探索服务

**目的:** 运行Flink流处理作业

**步骤:**

1. 服务列表 → **大数据** → **数据湖探索 DLI**

2. 如果是首次使用，点击 **开通服务**

3. 点击左侧 **队列管理** → **购买队列**

4. 配置参数:
   ```
   区域:华北-北京四
   计费模式: 按需计费
   
   队列配置:
   - 队列名称: queue_flink
   - 队列类型:通用队列
   - CU数量: 2（足够用于测试）
   - 计费模式: 按需计费
   ```

5. 点击 **立即购买**

6. 等待队列创建完成

![image-20260422000616793](assets/image-20260422000616793.png)

![image-20260422000650090](assets/image-20260422000650090.png)

---

### 2.8 开通ECS弹性云服务器

**目的:** 运行Python模拟脚本和推理脚本

**步骤:**

1. 服务列表 → **计算** → **弹性云服务器 ECS**

2. 点击 **购买弹性云服务器**

3. 配置参数:
   ```
   区域:华北-北京四
   计费模式:按需计费
   
   基础配置:
   - CPU架构: x86计算型
   - 规格: s6.large.2（2 vCPUs | 4 GB）
   - 镜像: Ubuntu 22.04 64bit
   
   网络配置:
   - 虚拟私有云: traffic-vpc
   - 子网: traffic-subnet
   - 安全组: 自动创建（开放22端口SSH）
   - 弹性公网IP: 使用已有（选择之前申请的EIP）
   
   登录配置:
   - 登录方式: 密码
   - 用户名: root
   - 密码: 自己设置（记住！）
   ```

4. 点击 **立即购买** → 确认订单

5. 等待实例创建完成（约3分钟）

6. 记录ECS的 **公网IP地址**

![image-20260421234207524](assets/image-20260421234207524.png)

---

### 2.9 开通OBS对象存储服务

**目的:** 存储历史数据CSV和模型文件

**步骤:**

1. 服务列表 → **存储** → **对象存储服务 OBS**

2. 点击 **创建桶**

3. 创建第一个桶（历史数据）:
   ```
   区域:华北-北京四
   桶名称: traffic-history-data（全局唯一，可加后缀）
   存储类别:标准存储
   桶策略: 私有
   ```

4. 点击 **立即创建**

5. 再创建第二个桶（模型文件）:
   ```
   桶名称: traffic-model-storage
   其他配置同上
   ```

![image-20260421231737279](assets/image-20260421231737279.png)



---

### 2.10 AI预测方案说明

**重要:** 本系统使用本地Python机器学习进行预测，无需购买云AI服务。

**方案优势:**

| 对比项 | 本地ML方案 | 云AI服务 |
|--------|------------|----------|
| 成本 | 免费 | 按需计费(约100元/周) |
| 部署 | ECS本地运行 | 需开通云服务 |
| 灵活性 | 可自定义模型 | 受限于云服务API |
| 依赖 | pandas/numpy/prophet | 云SDK |

**支持的预测器类型:**

- Prophet: 高精度时间序列预测(需安装prophet)
- RandomForest: 多特征预测(需安装scikit-learn)
- Statistical: 基于统计的预测(仅需pandas，推荐课程使用)

**如已开通ModelArts:**

如账号有ModelArts权限，仍可选择使用云AI推理:
1. 服务列表 → **人工智能** → **ModelArts**
2. 点击 **开通服务**
3. 后续配置见Section 6的可选章节

**截图:** 保存为 `10_local_ml_note.png` (说明使用本地ML)

---

### 2.11 可视化方案说明

**重要:** 本系统使用开源Grafana进行可视化，无需购买华为云DLV服务。

**方案优势:**

| 对比项 | Grafana方案 | 华为云DLV |
|--------|------------|-----------|
| 成本 | 免费(开源) | 需开通云服务 |
| 部署 | ECS本地运行 | 云服务 |
| 定制性 | 高度可定制 | 受限于云模板 |
| 数据源 | 支持MySQL等 | 华为云服务集成 |

**部署方式:**
- Docker容器运行在ECS上
- 端口3000，通过安全组开放访问
- 预配置仪表板JSON文件导入

**如已开通DLV:**

如账号有DLV权限，仍可选择使用华为云DLV，配置见Section 7的可选章节。

**截图:** 保存为 `11_grafana_note.png` (说明使用Grafana)

---

### 2.12 服务开通总结

**已开通华为云服务清单:**

| 序号 | 服务 | 实例名称 | 关键参数 |
|------|------|----------|----------|
| 1 | VPC | traffic-vpc | CIDR: 192.168.0.0/16 |
| 2 | EIP | - | 公网IP: 记录下来 |
| 3 | DIS | traffic-flow-stream | 3分区 |
| 4 | RDS | traffic-rds | 内网IP: 记录下来 |
| 5 | DWS | traffic-dws | 内网IP: 记录下来 |
| 6 | DLI | queue_flink | 2 CU |
| 7 | ECS | - | 公网IP: 记录下来 |
| 8 | OBS | traffic-history-data | - |

**本地部署服务(无需云服务开通):**

| 服务 | 部署位置 | 说明 |
|------|----------|------|
| 本地ML预测 | ECS | Python脚本运行 |
| Grafana可视化 | ECS | Docker容器运行 |

**下一步:** 记录所有IP地址，用于后续配置

---

## 3. 数据库初始化

### 3.1 RDS MySQL表结构初始化

**方式一: 使用DAS数据管理服务**

1. 服务列表 → **数据库** → **数据管理服务 DAS**

2. 点击 **新增数据库实例连接**:
   ```
   实例类型: 云数据库RDS实例
   实例: traffic-rds
   数据库: 不指定（连接后创建）
   账号: root
   密码: 之前设置的密码
   ```

3. 点击 **连接**

4. 进入SQL查询界面，点击 **新建SQL窗口**

5. 点击 **打开文件**，选择 `database/rds_init.sql`

6. 点击 **执行SQL**

7. 执行成功后，左侧数据库列表应显示 `traffic_monitor` 数据库

8. 点击数据库名展开，确认4个表已创建:
   - realtime_flow_stats
   - congestion_alerts
   - flow_predictions
   - intersection_info

![image-20260422001309063](assets/image-20260422001309063.png)

![image-20260422001403960](assets/image-20260422001403960.png)

**方式二: 使用MySQL命令行**

```bash
mysql -h <RDS内网IP> -u root -p < database/rds_init.sql
```

---

### 3.2 插入路口维度数据

1. 在DAS SQL窗口中，点击 **打开文件**

2. 选择 `database/intersection_data.sql`

3. 点击 **执行SQL**

4. 执行以下验证查询:
   ```sql
   SELECT * FROM intersection_info;
   ```

5. 确认返回10条路口数据

![image-20260422001536503](assets/image-20260422001536503.png)

![image-20260422001626996](assets/image-20260422001626996.png)

---

### 3.3 DWS数据仓库表结构初始化

**步骤:**

1. 服务列表 → **大数据** → **数据仓库服务 DWS**

2. 点击集群名称 `traffic-dws` 进入详情页

3. 点击 **连接集群** → 选择 **gsql命令行连接**

4. 按提示输入:
   ```
   主机: <DWS内网IP>
   端口: 8000
   数据库: postgres
   用户名: dbadmin
   密码: <之前设置的密码>
   ```

5. 连接成功后，执行:
   ```sql
   \i database/dws_init.sql
   ```

6. 验证:
   ```sql
   SELECT table_name FROM information_schema.tables 
   WHERE table_schema = 'traffic_analytics';
   ```

7. 确认返回2个表:
   - hourly_flow_history
   - daily_pattern

![image-20260422001918531](assets/image-20260422001918531.png)

![image-20260422002604528](assets/image-20260422002604528.png)

![image-20260422002651652](assets/image-20260422002651652.png)







---

## 4. 代码部署

### 4.1 上传代码到ECS

**步骤:**

1. 使用SSH工具（如Xshell、Terminal）连接ECS:
   ```bash
   ssh root@<ECS公网IP>
   ```

2. 输入密码登录

3. 创建项目目录:
   ```bash
   mkdir -p /root/traffic-prediction-system
   ```

4. 使用SCP或其他方式上传代码（在本地电脑执行）:
   ```bash
   scp -r traffic-prediction-system/* root@<ECS公网IP>:/root/traffic-prediction-system/
   ```

![image-20260422003430095](assets/image-20260422003430095.png)

![image-20260422003450381](assets/image-20260422003450381.png)

![image-20260422003557964](assets/image-20260422003557964.png)



---

### 4.2 安装Python依赖

**在ECS上执行:**

```bash
# 更新系统包
apt update

# 安装Python3和pip
apt install python3 python3-pip -y

# 安装pip依赖
pip3 install huaweicloudsdkdis
pip3 install pymysql
pip3 install requests
pip3 install pyyaml

# 验证安装
pip3 list
```

**截图:** 保存为 `16_python_dependencies_installed.png`

---

### 4.3 配置settings.yaml

**步骤:**

1. 编辑配置文件:
   ```bash
   vi /root/traffic-prediction-system/config/settings.yaml
   ```

2. 替换以下占位符:
   ```yaml
   huawei_cloud:
     project_id: "替换为你的项目ID"
     ak: "替换为你的Access Key"
     sk: "替换为你的Secret Key"
   
   rds:
     host: "替换为RDS内网IP"
     password: "替换为你的密码"
   
   dws:
     host: "替换为DWS内网IP"
     password: "替换为你的密码"
   ```

3. **获取项目ID:**
   - 控制台首页 → 点击右上角账号名 → **我的凭证**
   - 复制 **项目ID**（华北-北京四对应的项目）

4. **获取AK/SK:**
   - 控制台首页 → 点击右上角账号名 → **我的凭证**
   - 点击 **访问密钥** → **新增访问密钥**
   - 输入密码验证 → 下载CSV文件
   - 打开CSV文件，获取Access Key ID 和Secret Access Key

5. 保存配置文件

**截图:** 保存为 `17_settings_configured.png`

---

### 4.4 测试数据模拟器

**步骤:**

```bash
cd /root/traffic-prediction-system/scripts

# 测试生成10条数据
python3 traffic_simulator.py --batch 10

# 测试为所有路口生成数据
python3 traffic_simulator.py --all

# 生成7天历史数据（用于训练）
python3 traffic_simulator.py --history 168 --csv training_data.csv
```

**预期结果:**
- 控制台输出JSON格式的模拟数据
- training_data.csv文件生成（约1680条数据）

**截图:** 保存为 `18_simulator_test.png`

---

### 4.5 测试DIS写入器

**步骤:**

```bash
# 批量推送测试（推送50条后停止）
python3 dis_publisher.py --batch 50

# 如果成功，DIS控制台应显示数据写入
```

**截图:** 保存为 `19_dis_publisher_test.png`

**验证:** 在DIS控制台 → 点击通道名称 → **监控** → 查看数据写入量

---

## 5. DLI Flink作业配置

### 5.1 创建Flink SQL作业

**步骤:**

1. 服务列表 → **大数据** → **数据湖探索 DLI**

2. 点击左侧 **作业管理** → **Flink作业**

3. 点击右上角 **创建作业**

4. 配置:
   ```
   类型: Flink SQL
   名称: traffic_realtime_processing
   ```

5. 点击 **确定**

![image-20260421231206261](assets/image-20260421231206261.png)



---

### 5.2 编写Flink SQL作业

**步骤:**

1. 点击作业名称进入编辑界面

2. 点击 **打开文件**，选择 `flink/traffic_streaming.sql`

3. **修改以下占位符:**
   ```sql
   -- 修改区域
   region = 'cn-north-4'
   
   -- 修改DIS Stream名称
   channel = 'traffic-flow-stream'
   
   -- 修改RDS连接参数
   db_url = 'jdbc:mysql://192.168.0.xxx:3306/traffic_monitor'
   db_password = 'your-password'
   ```

4. 点击 **语义校验**
   - 如果校验通过，显示 **校验成功**
   - 如果校验失败，检查SQL语法和参数

**截图:** 保存为 `21_flink_sql_validated.png`

---

### 5.3 配置运行参数

**步骤:**

1. 点击右侧 **运行参数**

2. 配置:
   ```
   CU数量: 2
   所属队列: queue_flink
   运行模式: 流模式
   检查点间隔: 60秒
   ```

3. 点击 **保存参数**

**截图:** 保存为 `22_flink_run_params.png`

---

### 5.4 启动Flink作业

**步骤:**

1. 点击右下角 **立即启动**

2. 等待作业状态变为 **运行中**（约1-2分钟）

3. 点击 **作业监控** 查看运行状态:
   - 输入记录数: 应随数据写入增加
   - 输出记录数: 应随处理结果写入RDS增加

**截图:** 保存为 `23_flink_job_running.png`

---

### 5.5 验证数据处理结果

**在RDS DAS中执行:**

```sql
-- 查看实时统计数据
SELECT * FROM realtime_flow_stats ORDER BY window_end DESC LIMIT 20;

-- 查看拥堵预警
SELECT * FROM congestion_alerts WHERE status = 'ACTIVE' ORDER BY alert_time DESC;
```

**预期结果:**
- realtime_flow_stats表有数据
- 如果模拟数据有拥堵情况，congestion_alerts表有预警记录

**截图:** 保存为 `24_rds_streaming_data.png`

---

## 6. 本地机器学习训练与推理

本章节介绍如何使用本地Python ML进行交通流量预测，无需购买云AI服务。

### 6.1 安装ML依赖

**在ECS上执行:**

```bash
# 安装基础依赖(统计预测)
pip3 install pandas numpy

# 安装Prophet(可选，高精度预测)
pip3 install prophet

# 安装scikit-learn(可选，随机森林预测)
pip3 install scikit-learn joblib

# 验证安装
pip3 list | grep -E "pandas|numpy|prophet|sklearn"
```

**预期输出:**
```
pandas        2.0.3
numpy         1.24.3
prophet       1.1.4
scikit-learn  1.3.0
```

**截图:** 保存为 `25_ml_dependencies_installed.png`

---

### 6.2 生成训练数据

**步骤:**

```bash
cd /root/traffic-prediction-system/scripts

# 生成7天历史数据(约1680条)
python3 traffic_simulator.py --history 168 --csv training_data.csv

# 验证数据文件
head training_data.csv
wc -l training_data.csv
```

**预期输出:**
```
timestamp,intersection_id,intersection_name,vehicle_count,avg_speed,weather,holiday_flag
2026-04-12T10:00:00,INT001,人民路口,85,25.3,晴,False
...
1680 training_data.csv
```

**截图:** 保存为 `26_training_data_generated.png`

---

### 6.3 训练本地ML模型

**步骤:**

```bash
cd /root/traffic-prediction-system/scripts

# 使用统计预测器(推荐，无需额外依赖)
python3 local_ml_predictor.py --train --type statistical

# 使用Prophet预测器(可选，需安装prophet)
python3 local_ml_predictor.py --train --type prophet

# 使用随机森林预测器(可选，需安装sklearn)
python3 local_ml_predictor.py --train --type random_forest
```

**预期输出:**
```
使用预测器类型: statistical
加载训练数据: 1680 条记录
统计模型训练完成: 10 个路口
统计模型已保存: /root/traffic-prediction-system/models/statistical_model.pkl
=== 训练完成 ===
```

**截图:** 保存为 `27_local_ml_trained.png`

---

### 6.4 测试本地ML预测

**步骤:**

```bash
cd /root/traffic-prediction-system/scripts

# 执行预测测试
python3 local_ml_predictor.py --predict --type statistical
```

**预期输出:**
```
=== 开始执行预测 ===

预测结果 (10 个路口):
  人民路口: 85 辆/小时 (置信度: 0.75, 高峰: False)
  中山路口: 120 辆/小时 (置信度: 0.75, 高峰: True)
  ...
  
JSON格式:
[
  {"intersection_id": "INT001", "intersection_name": "人民路口", "predicted_flow": 85, ...}
]

=== 预测完成 ===
```

**截图:** 保存为 `28_local_ml_prediction_test.png`

---

### 6.5 预测器类型对比

**三种预测器对比:**

| 预测器 | 依赖 | 精度 | 训练时间 | 推荐场景 |
|--------|------|------|----------|----------|
| Statistical | pandas | 中低 | 秒级 | 课程演示、快速部署 |
| Prophet | prophet | 高 | 分钟级 | 时间序列预测、高精度需求 |
| RandomForest | sklearn | 中 | 秒级 | 多特征预测、复杂场景 |

**选择建议:**
- 课程演示: Statistical(无需额外依赖)
- 高精度需求: Prophet(需安装prophet)
- 多特征场景: RandomForest(需安装sklearn)

---

### 6.6 配置定时推理

**步骤:**

```bash
cd /root/traffic-prediction-system/scripts

# 配置推理模式(在settings.yaml中)
vi ../config/settings.yaml

# 添加/修改以下配置:
prediction:
  predictor_type: "statistical"  # 或 prophet / random_forest
  call_interval: 3600
  threshold: 100

# 测试推理脚本
python3 prediction_caller.py --mode local_ml

# 配置定时任务
chmod +x setup_cron.sh
bash setup_cron.sh

# 验证cron
crontab -l
```

**截图:** 保存为 `29_prediction_cron_configured.png`

---

### 6.7 验证预测结果写入RDS

**在RDS DAS中执行:**

```sql
-- 查看预测结果
SELECT * FROM flow_predictions 
WHERE model_version LIKE 'local-%' 
ORDER BY prediction_time DESC LIMIT 10;

-- 查看高峰预警
SELECT * FROM congestion_alerts 
WHERE alert_type = 'PREDICTED_PEAK' 
ORDER BY alert_time DESC;
```

**预期结果:**
- flow_predictions表有本地ML预测结果
- model_version字段显示: local-statistical-v1 或 local-prophet-v1

**截图:** 保存为 `30_rds_predictions_verified.png`

---

### 6.8 推理模式说明(可选: ModelArts)

**如已开通ModelArts，可选择使用云AI推理:**

| 模式 | 配置要求 | 成本 | 适用场景 |
|------|----------|------|----------|
| 本地ML | pandas/numpy | 免费 | 课程演示(推荐) |
| Mock | 无需配置 | 免费 | 快速测试 |
| ModelArts | model_id和token | 按需计费 | 生产环境 |

**切换到ModelArts推理:**

```bash
python3 prediction_caller.py --mode modelarts
```

**配置ModelArts(仅当有权限时):**

```yaml
modelarts:
  endpoint: "https://modelarts.cn-north-4.myhuaweicloud.com"
  model_id: "从ModelArts获取的服务ID"
```

---

## 7. Grafana可视化大屏配置

本章节介绍如何使用开源Grafana部署可视化大屏，无需购买华为云DLV服务。

### 7.1 Grafana方案概述

**为什么选择Grafana:**

| 对比项 | Grafana | 华为云DLV |
|--------|---------|-----------|
| 成本 | 免费(开源) | 需开通云服务 |
| 部署 | ECS本地运行 | 云服务 |
| 数据源 | 支持MySQL等多种数据源 | 华为云服务集成 |
| 定制性 | 高度可定制 | 受限于云模板 |
| 仪表板导入导出 | JSON配置文件 | 云端存储 |

**Grafana大屏组件:**

本项目Grafana大屏包含以下组件:

| 组件 | 类型 | 功能 |
|------|------|------|
| 实时总流量 | Stat面板 | 显示当前总流量 |
| 当前预警数 | Stat面板 | 显示活跃预警数量 |
| 平均车速 | Stat面板 | 显示平均车速 |
| AI预测数量 | Stat面板 | 显示预测记录数 |
| 路口流量排名 | Bar Chart | Top10路口流量柱状图 |
| 实时流量趋势 | Time Series | 最近1小时流量曲线 |
| AI预测趋势 | Time Series | 未来1小时预测曲线 |
| 智能预警列表 | Table | 预警详情表格 |
| 路口流量分布 | Pie Chart | 流量占比饼图 |
| AI预测排名 | Stat面板 | 预测流量排名 |
| 预测vs实际对比 | Time Series | 对比柱状图 |
| 24小时趋势 | Time Series | 24小时流量趋势 |

---

### 7.2 安装Docker(如未安装)

**在ECS上执行:**

```bash
# 检查Docker是否已安装
docker --version

# 如未安装，执行以下命令(Ubuntu)
apt update
apt install -y ca-certificates curl gnupg

# 添加Docker官方GPG密钥
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
chmod a+r /etc/apt/keyrings/docker.gpg

# 添加Docker软件源
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  tee /etc/apt/sources.list.d/docker.list > /dev/null

# 安装Docker
apt update
apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# 启动Docker
systemctl start docker
systemctl enable docker

# 验证安装
docker run hello-world
```

**截图:** 保存为 `31_docker_installed.png`

---

### 7.3 上传Grafana配置文件

**步骤:**

1. 将项目grafana目录上传到ECS:
   ```bash
   # 在本地电脑执行
   scp -r traffic-prediction-system/grafana root@<ECS公网IP>:/root/traffic-prediction-system/
   ```

2. 在ECS上验证文件:
   ```bash
   ls -la /root/traffic-prediction-system/grafana/
   ```

**预期输出:**
```
dashboard.json
datasources.yaml
dashboards.yaml
docker-compose.yml
```

**截图:** 保存为 `32_grafana_files_uploaded.png`

---

### 7.4 配置数据源连接参数

**步骤:**

```bash
cd /root/traffic-prediction-system/grafana

# 创建环境变量文件
vi .env

# 编辑内容(替换为实际值):
RDS_HOST=192.168.0.xxx  # RDS内网IP
RDS_PASSWORD=your-password  # RDS密码
```

**或直接修改datasources.yaml:**

```bash
vi datasources.yaml

# 修改url和password:
url: 192.168.0.xxx:3306  # 替换为RDS内网IP
password: your-password  # 替换为RDS密码
```

**截图:** 保存为 `33_grafana_datasource_configured.png`

---

### 7.5 启动Grafana容器

**步骤:**

```bash
cd /root/traffic-prediction-system/grafana

# 启动Grafana
docker compose up -d

# 查看容器状态
docker ps | grep grafana

# 查看Grafana日志
docker logs traffic-grafana
```

**预期输出:**
```
NAME              STATUS    PORTS
traffic-grafana   running   0.0.0.0:3000->3000/tcp
```

**截图:** 保存为 `34_grafana_container_running.png`

---

### 7.6 配置ECS安全组

**重要:** 需开放3000端口才能访问Grafana

**步骤:**

1. 华为云控制台 → **计算** → **弹性云服务器 ECS**

2. 点击ECS实例名称 → **安全组**

3. 点击安全组名称 → **入方向规则** → **添加规则**

4. 配置:
   ```
   方向: 入方向
   协议: TCP
   端口: 3000
   源地址: 0.0.0.0/0 (或指定IP范围)
   策略: 允许
   ```

5. 点击 **确定**

**截图:** 保存为 `35_ecs_security_group_3000.png`

---

### 7.7 访问Grafana界面

**步骤:**

1. 打开浏览器访问: `http://<ECS公网IP>:3000`

2. 登录界面:
   - 用户名: `admin`
   - 密码: `admin123`

3. 登录成功后进入Grafana主页

**截图:** 保存为 `36_grafana_login.png`

---

### 7.8 导入预配置仪表板

**自动导入(推荐):**

Grafana容器启动时会自动导入预配置的仪表板(docker-compose配置)。

**手动导入(如自动导入失败):**

1. Grafana左侧菜单 → **Dashboards** → **Import**

2. 点击 **Upload JSON file**

3. 选择 `grafana/dashboard.json` 文件

4. 选择数据源: `Traffic RDS MySQL`

5. 点击 **Import**

**截图:** 保存为 `37_grafana_dashboard_imported.png`

---

### 7.9 配置MySQL数据源(如自动配置失败)

**步骤:**

1. Grafana左侧菜单 → **Configuration** → **Data sources**

2. 点击 **Add data source**

3. 选择 **MySQL**

4. 配置参数:
   ```
   Name: Traffic RDS MySQL
   Host: <RDS内网IP>:3306
   Database: traffic_monitor
   User: root
   Password: <RDS密码>
   ```

5. 点击 **Save & Test**

6. 确认显示: "Database Connection OK"

**截图:** 保存为 `38_grafana_mysql_datasource.png`

---

### 7.10 查看监控大屏

**步骤:**

1. Grafana左侧菜单 → **Dashboards**

2. 点击 **Traffic Monitoring** 文件夹

3. 点击 **智能交通流量预测分析系统监控大屏**

4. 观察各组件是否正常显示数据

**大屏功能:**
- 自动刷新(每5秒)
- 时间范围选择(右上角)
- 全屏模式(右上角电视图标)
- 数据导出(面板标题菜单)

**截图:** 保存为 `39_grafana_dashboard_display.png`

---

### 7.11 大屏全屏展示模式

**步骤:**

1. 进入仪表板后，点击右上角 **电视图标** (全屏模式)

2. 或访问独立链接:
   ```
   http://<ECS公网IP>:3000/d/traffic-monitoring-dashboard?kiosk
   ```

3. 此模式适合投屏展示或报告截图

**截图:** 保存为 `40_grafana_kiosk_mode.png`

---

### 7.12 自定义仪表板(可选)

**添加新组件:**

1. 点击仪表板右上角 **Add panel**

2. 选择面板类型(Stat/Table/Graph等)

3. 配置数据源和SQL查询

4. 点击 **Apply** → **Save dashboard**

**常用查询示例:**

```sql
-- 实时流量
SELECT SUM(total_flow) FROM realtime_flow_stats WHERE window_end > NOW() - INTERVAL 1 MINUTE

-- 预警数量
SELECT COUNT(*) FROM congestion_alerts WHERE status = 'ACTIVE'

-- 路口排名
SELECT intersection_name, MAX(total_flow) as flow FROM realtime_flow_stats WHERE window_end > NOW() - INTERVAL 5 MINUTE GROUP BY intersection_name ORDER BY flow DESC LIMIT 10

-- AI预测
SELECT intersection_name, predicted_flow FROM flow_predictions WHERE prediction_time > NOW() ORDER BY predicted_flow DESC
```

---

### 7.13 Grafana与DLV对比说明(可选)

**如已开通DLV:**

如账号有DLV权限，仍可选择使用华为云DLV:

| 方案 | 优势 | 适用场景 |
|------|------|----------|
| Grafana | 免费、高度定制、开源社区 | 课程演示(推荐) |
| DLV | 云服务集成、华为云模板 | 云原生场景 |

**课程报告建议:**
- 使用Grafana方案，报告中说明DLV无法开通的原因
- 强调开源方案的优势(成本节约、技术能力展示)

---

## 8. 系统联调测试

### 8.1 启动完整数据流

**在ECS上执行:**

```bash
# 启动数据模拟器持续推送
cd /root/traffic-prediction-system/scripts
python3 dis_publisher.py --interval 1
```

**观察:**
- 控制台显示推送进度
- DIS监控显示数据写入量增加
- DLI Flink作业监控显示输入/输出增加
- RDS表数据持续更新

**截图:** 保存为 `41_full_pipeline_running.png`

---

### 8.2 验证实时处理链路

**检查点:**

1. **DIS:** 控制台 → DIS通道 → 监控 → 数据写入量增加 ✓

2. **DLI:** 控制台 → Flink作业 → 监控 → 输入记录数增加 ✓

3. **RDS:** DAS执行查询:
   ```sql
   SELECT COUNT(*) FROM realtime_flow_stats;
   SELECT COUNT(*) FROM congestion_alerts WHERE status='ACTIVE';
   ```
   结果递增 ✓

**截图:** 保存为 `42_realtime_pipeline_verified.png`

---

### 8.3 验证AI预测链路

**执行:**

```bash
# 执行一次推理
python3 prediction_caller.py

# 检查结果
```

**RDS验证:**
```sql
SELECT * FROM flow_predictions ORDER BY create_time DESC LIMIT 10;
SELECT * FROM congestion_alerts WHERE alert_type='PREDICTED_PEAK';
```

**截图:** 保存为 `43_prediction_verified.png`

---

### 8.4 验证Grafana大屏

**检查:**

1. 打开Grafana大屏: `http://<ECS公网IP>:3000`

2. 确认:
   - 实时流量数值更新 ✓
   - 排名柱状图变化 ✓
   - 预测趋势图显示 ✓
   - 预警列表滚动 ✓

**截图:** 保存为 `44_grafana_full_verified.png`

---

### 8.5 配置定时任务

**步骤:**

```bash
# 配置cron
cd /root/traffic-prediction-system/scripts
chmod +x setup_cron.sh
bash setup_cron.sh

# 验证cron
crontab -l
```

**截图:** 保存为 `45_cron_configured.png`

---

## 9. 容器化部署教程

本章节介绍如何使用 Docker 和 Kubernetes 进行容器化部署，实现更便捷的环境管理和弹性扩展。

### 9.1 容器化部署概述

**容器化部署的优势：**

| 特性 | 传统部署 | 容器化部署 |
|------|----------|------------|
| 环境一致性 | 手动配置，易出错 | 镜像标准化，一致性高 |
| 快速部署 | 数小时 | 分钟级 |
| 弹性扩展 | 手动扩容 | 自动扩缩容 |
| 版本管理 | 困难 | 镜像版本控制 |
| 资源隔离 | 低 | 高 |

**本项目容器化架构：**

```
┌─────────────────────────────────────────────────────────┐
│                    Kubernetes Cluster                    │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │ Simulator    │  │ DIS Publisher│  │ Prediction   │   │
│  │ Container    │  │ Container    │  │ Caller Cont. │   │
│  │ (traffic_    │  │ (dis_        │  │ (prediction_ │   │
│  │ simulator.py)│  │ publisher.py)│  │ caller.py)   │   │
│  └──────────────┘  └──────────────┘  └──────────────┘   │
│         │                 │                  │          │
│         └─────────────────┼──────────────────┘          │
│                           │                              │
│                    ┌──────▼──────┐                       │
│                    │ ConfigMap   │                       │
│                    │ (settings)  │                       │
│                    └─────────────┘                       │
│                                                          │
└───────────────────────────│───────────────────────────────┘
                            │
                    ┌───────▼────────┐
                    │ 华为云服务     │
                    │ (DIS/RDS/DLI) │
                    └────────────────┘
```

---

### 9.2 Docker 部署

#### 9.2.1 创建 Dockerfile

**位置:** `docker/Dockerfile.simulator`

```dockerfile
# 智能交通流量预测分析系统 - 基础镜像
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目代码
COPY scripts/ ./scripts/
COPY config/ ./config/

# 设置环境变量
ENV PYTHONUNBUFFERED=1
ENV TZ=Asia/Shanghai

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)" || exit 1

# 默认入口
CMD ["python", "scripts/traffic_simulator.py", "--batch", "10"]
```

**位置:** `docker/Dockerfile.publisher`

```dockerfile
# 智能交通流量预测分析系统 - DIS数据写入器镜像
FROM python:3.9-slim

WORKDIR /app

# 安装华为云SDK依赖
RUN pip install --no-cache-dir \
    huaweicloudsdkdis>=3.0 \
    pyyaml>=6.0

# 复制脚本
COPY scripts/ ./scripts/
COPY config/ ./config/

ENV PYTHONUNBUFFERED=1

# 运行DIS发布器
CMD ["python", "scripts/dis_publisher.py", "--interval", "1"]
```

**位置:** `docker/Dockerfile.prediction`

```dockerfile
# 智能交通流量预测分析系统 - 推理调用器镜像
FROM python:3.9-slim

WORKDIR /app

# 安装依赖
RUN pip install --no-cache-dir \
    pymysql>=1.0 \
    requests>=2.28 \
    pyyaml>=6.0

# 复制脚本
COPY scripts/ ./scripts/
COPY config/ ./config/

ENV PYTHONUNBUFFERED=1

# 运行推理调用器（循环模式）
CMD ["python", "scripts/prediction_caller.py", "--loop", "--interval", "3600"]
```

---

#### 9.2.2 创建 Docker Compose 配置

**位置:** `docker/docker-compose.yml`

```yaml
version: '3.8'

services:
  # 交通数据模拟器
  simulator:
    build:
      context: ..
      dockerfile: docker/Dockerfile.simulator
    container_name: traffic-simulator
    volumes:
      - ../config:/app/config:ro
      - simulator-data:/app/data
    environment:
      - SIMULATION_INTERVAL=1
      - LOG_LEVEL=INFO
    restart: unless-stopped
    networks:
      - traffic-network

  # DIS数据写入器
  dis-publisher:
    build:
      context: ..
      dockerfile: docker/Dockerfile.publisher
    container_name: dis-publisher
    volumes:
      - ../config:/app/config:ro
    environment:
      - HUAWEI_REGION=cn-north-4
    depends_on:
      - simulator
    restart: unless-stopped
    networks:
      - traffic-network

  # 推理调用器
  prediction-caller:
    build:
      context: ..
      dockerfile: docker/Dockerfile.prediction
    container_name: prediction-caller
    volumes:
      - ../config:/app/config:ro
    environment:
      - PREDICTION_INTERVAL=3600
      - USE_MOCK_PREDICTION=true  # 课程演示使用Mock推理
    depends_on:
      - dis-publisher
    restart: unless-stopped
    networks:
      - traffic-network

volumes:
  simulator-data:
    driver: local

networks:
  traffic-network:
    driver: bridge
```

---

#### 9.2.3 构建和运行 Docker 容器

**步骤：**

1. **创建 Docker 目录结构：**
   ```bash
   cd /root/traffic-prediction-system
   mkdir -p docker
   ```

2. **创建 Dockerfile（按上述内容创建文件）：**
   ```bash
   vi docker/Dockerfile.simulator
   vi docker/Dockerfile.publisher
   vi docker/Dockerfile.prediction
   vi docker/docker-compose.yml
   ```

3. **构建镜像：**
   ```bash
   cd docker
   
   # 构建所有镜像
   docker-compose build
   
   # 或单独构建
   docker build -t traffic-simulator:latest -f Dockerfile.simulator ..
   docker build -t dis-publisher:latest -f Dockerfile.publisher ..
   docker build -t prediction-caller:latest -f Dockerfile.prediction ..
   ```

4. **查看构建结果：**
   ```bash
   docker images | grep traffic
   ```

   **预期输出：**
   ```
   traffic-simulator    latest    abc123...    2 minutes ago    150MB
   dis-publisher        latest    def456...    2 minutes ago    120MB
   prediction-caller    latest    ghi789...    2 minutes ago    110MB
   ```

**截图:** 保存为 `46_docker_images_built.png`

---

#### 9.2.4 配置环境变量

**创建环境变量文件：** `docker/.env`

```bash
# 华为云配置
HUAWEI_REGION=cn-north-4
HUAWEI_PROJECT_ID=your-project-id
HUAWEI_AK=your-ak
HUAWEI_SK=your-sk

# RDS配置
RDS_HOST=192.168.0.xxx
RDS_PORT=3306
RDS_USER=root
RDS_PASSWORD=your-password
RDS_DATABASE=traffic_monitor

# DIS配置
DIS_STREAM_NAME=traffic-flow-stream

# 推理配置
USE_MOCK_PREDICTION=true
PREDICTION_INTERVAL=3600
```

**注意：** `.env` 文件包含敏感信息，不要提交到代码仓库！

---

#### 9.2.5 启动容器服务

**步骤：**

```bash
cd /root/traffic-prediction-system/docker

# 启动所有服务
docker compose up -d

# 查看运行状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

**预期输出：**
```
NAME                STATUS    PORTS
traffic-simulator   running   -
dis-publisher       running   -
prediction-caller   running   -
```

**截图:** 保存为 `47_docker_compose_running.png`

---

#### 9.2.6 验证容器运行

**步骤：**

```bash
# 查看容器日志
docker logs traffic-simulator
docker logs dis-publisher
docker logs prediction-caller

# 进入容器内部检查
docker exec -it traffic-simulator bash
python scripts/traffic_simulator.py --batch 5

# 检查容器健康状态
docker inspect traffic-simulator | grep Health
```

**截图:** 保存为 `48_docker_container_logs.png`

---

#### 9.2.7 常用 Docker 命令

| 命令 | 说明 |
|------|------|
| `docker compose up -d` | 启动所有服务 |
| `docker-compose down` | 停止并删除容器 |
| `docker-compose logs -f` | 查看实时日志 |
| `docker-compose restart` | 重启服务 |
| `docker-compose ps` | 查看运行状态 |
| `docker stats` | 查看资源使用 |
| `docker exec -it <container> bash` | 进入容器 |

---

### 9.3 Kubernetes 部署

#### 9.3.1 创建 Kubernetes 清单文件

**位置:** `k8s/configmap.yaml`

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: traffic-config
  namespace: traffic-system
data:
  settings.yaml: |
    huawei_cloud:
      region: "cn-north-4"
      project_id: "your-project-id"
      ak: "your-ak"
      sk: "your-sk"
    
    dis:
      stream_name: "traffic-flow-stream"
    
    rds:
      host: "192.168.0.xxx"
      port: 3306
      database: "traffic_monitor"
      user: "root"
      password: "your-password"
    
    modelarts:
      endpoint: "https://modelarts.cn-north-4.myhuaweicloud.com"
      model_id: ""
    
    prediction:
      call_interval: 3600
      threshold: 100
```

---

**位置:** `k8s/secrets.yaml`

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: traffic-secrets
  namespace: traffic-system
type: Opaque
stringData:
  # 华为云凭证（Base64编码）
  huawei-ak: your-ak-base64
  huawei-sk: your-sk-base64
  rds-password: your-password-base64
---
# 注意：实际部署时使用 kubectl create secret 命令更安全
# kubectl create secret generic traffic-secrets \
#   --from-literal=huawei-ak=your-ak \
#   --from-literal=huawei-sk=your-sk \
#   --from-literal=rds-password=your-password
```

---

**位置:** `k8s/deployment-simulator.yaml`

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: traffic-simulator
  namespace: traffic-system
  labels:
    app: traffic-simulator
spec:
  replicas: 1
  selector:
    matchLabels:
      app: traffic-simulator
  template:
    metadata:
      labels:
        app: traffic-simulator
    spec:
      containers:
      - name: simulator
        image: traffic-simulator:latest
        imagePullPolicy: IfNotPresent
        command: ["python", "scripts/traffic_simulator.py"]
        args: ["--batch", "100", "--interval", "1"]
        volumeMounts:
        - name: config-volume
          mountPath: /app/config
          readOnly: true
        resources:
          requests:
            cpu: "100m"
            memory: "128Mi"
          limits:
            cpu: "500m"
            memory: "512Mi"
      volumes:
      - name: config-volume
        configMap:
          name: traffic-config
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: traffic-simulator-hpa
  namespace: traffic-system
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: traffic-simulator
  minReplicas: 1
  maxReplicas: 3
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

---

**位置:** `k8s/deployment-publisher.yaml`

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: dis-publisher
  namespace: traffic-system
  labels:
    app: dis-publisher
spec:
  replicas: 1
  selector:
    matchLabels:
      app: dis-publisher
  template:
    metadata:
      labels:
        app: dis-publisher
    spec:
      containers:
      - name: publisher
        image: dis-publisher:latest
        imagePullPolicy: IfNotPresent
        command: ["python", "scripts/dis_publisher.py"]
        args: ["--interval", "1"]
        env:
        - name: HUAWEI_AK
          valueFrom:
            secretKeyRef:
              name: traffic-secrets
              key: huawei-ak
        - name: HUAWEI_SK
          valueFrom:
            secretKeyRef:
              name: traffic-secrets
              key: huawei-sk
        volumeMounts:
        - name: config-volume
          mountPath: /app/config
          readOnly: true
        resources:
          requests:
            cpu: "200m"
            memory: "256Mi"
          limits:
            cpu: "1000m"
            memory: "1Gi"
      volumes:
      - name: config-volume
        configMap:
          name: traffic-config
```

---

**位置:** `k8s/deployment-prediction.yaml`

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: prediction-caller
  namespace: traffic-system
  labels:
    app: prediction-caller
spec:
  replicas: 1
  selector:
    matchLabels:
      app: prediction-caller
  template:
    metadata:
      labels:
        app: prediction-caller
    spec:
      containers:
      - name: prediction
        image: prediction-caller:latest
        imagePullPolicy: IfNotPresent
        command: ["python", "scripts/prediction_caller.py"]
        args: ["--loop", "--interval", "3600"]
        env:
        - name: USE_MOCK_PREDICTION
          value: "true"
        - name: RDS_PASSWORD
          valueFrom:
            secretKeyRef:
              name: traffic-secrets
              key: rds-password
        volumeMounts:
        - name: config-volume
          mountPath: /app/config
          readOnly: true
        resources:
          requests:
            cpu: "100m"
            memory: "128Mi"
          limits:
            cpu: "500m"
            memory: "512Mi"
      volumes:
      - name: config-volume
        configMap:
          name: traffic-config
---
# CronJob 定时推理（可选）
apiVersion: batch/v1
kind: CronJob
metadata:
  name: prediction-cronjob
  namespace: traffic-system
spec:
  schedule: "0 * * * *"  # 每小时执行
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: prediction
            image: prediction-caller:latest
            command: ["python", "scripts/prediction_caller.py"]
            volumeMounts:
            - name: config-volume
              mountPath: /app/config
          volumes:
          - name: config-volume
            configMap:
              name: traffic-config
          restartPolicy: OnFailure
```

---

**位置:** `k8s/namespace.yaml`

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: traffic-system
  labels:
    name: traffic-system
```

---

#### 9.3.2 部署到 Kubernetes 集群

**前提条件：**
- 已有 Kubernetes 集群（本地 minikube 或云端集群）
-kubectl 已安装并配置

**步骤：**

```bash
# 1. 创建 k8s 目录
cd /root/traffic-prediction-system
mkdir -p k8s

# 2. 创建清单文件（按上述内容）

# 3. 创建命名空间
kubectl apply -f k8s/namespace.yaml

# 4. 创建 ConfigMap 和 Secret
kubectl apply -f k8s/configmap.yaml
kubectl create secret generic traffic-secrets \
  --from-literal=huawei-ak=your-ak \
  --from-literal=huawei-sk=your-sk \
  --from-literal=rds-password=your-password \
  -n traffic-system

# 5. 部署应用
kubectl apply -f k8s/deployment-simulator.yaml
kubectl apply -f k8s/deployment-publisher.yaml
kubectl apply -f k8s/deployment-prediction.yaml

# 6. 查看部署状态
kubectl get all -n traffic-system
```

**预期输出：**
```
NAME                           READY   STATUS    RESTARTS   AGE
pod/traffic-simulator-xxx      1/1     Running   0          1m
pod/dis-publisher-xxx          1/1     Running   0          1m
pod/prediction-caller-xxx      1/1     Running   0          1m

NAME                      READY   UP-TO-DATE   AVAILABLE   AGE
deployment/traffic-simulator   1/1     1            1           1m
deployment/dis-publisher       1/1     1            1           1m
deployment/prediction-caller   1/1     1            1           1m
```

**截图:** 保存为 `49_k8s_deployments.png`

---

#### 9.3.3 验证 Kubernetes 部署

**步骤：**

```bash
# 查看Pod日志
kubectl logs -f deployment/traffic-simulator -n traffic-system

# 查看Pod详情
kubectl describe pod -n traffic-system

# 检查资源使用
kubectl top pods -n traffic-system

# 检查HPA状态
kubectl get hpa -n traffic-system
```

**截图:** 保存为 `50_k8s_pod_logs.png`

---

#### 9.3.4 Kubernetes 常用命令

| 命令 | 说明 |
|------|------|
| `kubectl get pods -n traffic-system` | 查看Pod状态 |
| `kubectl logs -f <pod>` | 查看实时日志 |
| `kubectl describe pod <pod>` | 查看Pod详情 |
| `kubectl apply -f <file>` | 应用配置 |
| `kubectl delete -f <file>` | 删除资源 |
| `kubectl scale deployment <name> --replicas=3` | 手动扩容 |
| `kubectl rollout restart deployment <name>` | 重启部署 |

---

### 9.4 华为云 CCE 容器引擎部署

#### 9.4.1 创建 CCE 集群

**步骤：**

1. 服务列表 → **容器** → **云容器引擎 CCE**

2. 点击 **购买集群**

3. 配置参数:
   ```
   集群名称: traffic-cce-cluster
   区域:华北-北京四
   集群版本: 1.23+（选择最新稳定版）
   
   集群规格:
   - 控制节点数: 3（高可用）
   - 控制节点规格: 2 vCPUs | 4 GB
   
   节点池配置:
   - 节点名称: traffic-node-pool
   - 节点规格: 2 vCPUs | 4 GB
   - 节点数量: 2
   - 操作系统: EulerOS 2.5
   
   网络配置:
   - 虚拟私有云: traffic-vpc
   - 子网: traffic-subnet
   - 容器网段: 172.16.0.0/16
   ```

4. 点击 **立即购买** → 等待集群创建（约10分钟）

**截图:** 保存为 `51_cce_cluster_created.png`

---

#### 9.4.2 推送镜像到 SWR 容器镜像仓库

**步骤：**

1. 服务列表 → **容器** → **容器镜像服务 SWR**

2. 点击 **创建组织**
   ```
   组织名称: traffic-project
   ```

3. 登录镜像仓库（在ECS执行）:
   ```bash
   # 获取登录指令（在SWR控制台点击"登录指令"）
   docker login -u cn-north-4@{AK} -p {SK} swr.cn-north-4.myhuaweicloud.com
   ```

4. 标记并推送镜像:
   ```bash
   # 标记镜像
   docker tag traffic-simulator:latest \
     swr.cn-north-4.myhuaweicloud.com/traffic-project/traffic-simulator:v1
   
   docker tag dis-publisher:latest \
     swr.cn-north-4.myhuaweicloud.com/traffic-project/dis-publisher:v1
   
   docker tag prediction-caller:latest \
     swr.cn-north-4.myhuaweicloud.com/traffic-project/prediction-caller:v1
   
   # 推送镜像
   docker push swr.cn-north-4.myhuaweicloud.com/traffic-project/traffic-simulator:v1
   docker push swr.cn-north-4.myhuaweicloud.com/traffic-project/dis-publisher:v1
   docker push swr.cn-north-4.myhuaweicloud.com/traffic-project/prediction-caller:v1
   ```

**截图:** 保存为 `52_swr_images_pushed.png`

---

#### 9.4.3 在 CCE 中部署应用

**方式一：使用控制台界面**

1. CCE控制台 → 点击集群名称进入

2. 点击左侧 **工作负载** → **无状态负载**

3. 点击 **创建无状态负载**

4. 配置:
   ```
   名称: traffic-simulator
   命名空间: traffic-system
   
   容器配置:
   - 镜像地址: swr.cn-north-4.myhuaweicloud.com/traffic-project/traffic-simulator:v1
   - 启动命令: python scripts/traffic_simulator.py
   
   资源配置:
   - CPU请求: 0.1核
   - CPU限制: 0.5核
   - 内存请求: 128MB
   - 内存限制: 512MB
   
   配置挂载:
   - ConfigMap: traffic-config → /app/config
   ```

5. 点击 **创建工作负载**

**方式二：使用kubectl**

```bash
# 下载CCE集群的kubeconfig文件
# 控制台 → 集群 → 资源管理 → kubeconfig下载

# 配置kubectl
export KUBECONFIG=/path/to/kubeconfig.yaml

# 使用之前创建的k8s清单文件部署
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl create secret generic traffic-secrets --from-literal=... -n traffic-system
kubectl apply -f k8s/deployment-simulator.yaml
kubectl apply -f k8s/deployment-publisher.yaml
kubectl apply -f k8s/deployment-prediction.yaml

# 修改镜像地址为SWR地址
kubectl set image deployment/traffic-simulator simulator=swr.cn-north-4.myhuaweicloud.com/traffic-project/traffic-simulator:v1 -n traffic-system
```

**截图:** 保存为 `53_cce_workload_deployed.png`

---

#### 9.4.4 配置 CCE 自动伸缩

**步骤：**

1. CCE控制台 → **工作负载** → 点击 deployment 名称

2. 点击 **自动伸缩**

3. 配置:
   ```
   策略名称: traffic-auto-scale
   
   伸缩策略:
   - 最小实例数: 1
   - 最大实例数: 5
   
   伸缩规则:
   - CPU使用率 > 70%: 增加1个实例
   - CPU使用率 < 30%: 减少1个实例
   
   冷却时间: 300秒
   ```

4. 点击 **确定**

**截图:** 保存为 `54_cce_auto_scaling.png`

---

#### 9.4.5 CCE 监控与日志

**查看监控：**

1. CCE控制台 → **监控** → **工作负载监控**

2. 查看:
   - CPU使用率趋势
   - 内存使用率趋势
   - 网络流量
   - Pod重启次数

**查看日志：**

1. CCE控制台 → **日志管理** → **日志采集**

2. 配置日志采集:
   ```
   日志策略名称: traffic-logs
   采集路径: /app/logs/*.log
   日志组: traffic-system
   日志流: traffic-logs
   ```

3. 查看 LTS 日志详情

**截图:** 保存为 `55_cce_monitoring.png`

---

### 9.5 容器化部署最佳实践

#### 9.5.1 镜像优化建议

| 建议 | 说明 |
|------|------|
| 使用精简基础镜像 | `python:3.9-slim` 比 `python:3.9` 小50%+ |
| 多阶段构建 | 分离编译环境和运行环境 |
| 合理使用缓存 | 依赖层放在代码层之前 |
| 使用 .dockerignore | 排除不必要的文件 |
| 固定版本标签 | 避免使用 `latest`，使用 `v1.0` 等 |

#### 9.5.2 安全建议

| 建议 | 说明 |
|------|------|
| 不要在镜像中硬编码密钥 | 使用 Secret 和 ConfigMap |
| 限制容器权限 | 设置 `runAsNonRoot: true` |
| 网络隔离 | 使用 NetworkPolicy |
| 定期更新基础镜像 | 修复安全漏洞 |
| 只开放必要端口 | 最小权限原则 |

#### 9.5.3 资源管理建议

| 建议 | 说明 |
|------|------|
| 设置资源请求和限制 | 避免 Pod 争夺资源 |
| 配置 HPA | 自动伸缩应对流量波动 |
| 使用 PodDisruptionBudget | 保证最小可用副本 |
| 配置健康检查 | LivenessProbe/ReadinessProbe |

---

### 9.6 部署模式对比总结

| 部署模式 | 适用场景 | 成本 | 维护难度 |
|----------|----------|------|----------|
| **手动部署** | 课程演示、短期测试 | 低 | 高 |
| **Docker Compose** | 本地开发、小型项目 | 低 | 中 |
| **Kubernetes** | 生产环境、需要伸缩 | 中 | 中 |
| **华为云 CCE** | 云上生产、企业级 | 中-高 | 低（托管） |

**课程推荐：**
- 课程演示：手动部署或 Docker Compose
- 报告附录：可展示 CCE 容器部署截图，体现云原生能力

---

## 10. 常见问题排查

### 10.1 DIS连接失败

**症状:** `dis_publisher.py` 报错连接失败

**排查:**
1. 检查AK/SK是否正确
2. 检查项目ID是否正确
3. 检查区域是否匹配（cn-north-4）
4. 检查DIS Stream名称是否正确

---

### 10.2 DLI Flink作业启动失败

**症状:** 作业状态为 **提交失败**

**排查:**
1. 检查SQL语法（语义校验）
2. 检查RDS连接参数（IP、密码）
3. 检查队列是否创建
4. 检查VPC安全组是否允许DLI访问RDS

---

### 10.3 RDS写入失败

**症状:** Flink作业运行但RDS表无数据

**排查:**
1. 检查RDS安全组规则（3306端口）
2. 检查表是否已创建
3. 检查字段名称是否匹配
4. 检查DLI与RDS是否在同一VPC

---

### 10.4 本地ML训练失败

**症状:** local_ml_predictor.py 训练报错

**排查:**
1. 检查pandas/numpy是否安装: `pip3 list | grep pandas`
2. 检查训练数据格式(CSV列名)
3. 检查数据量是否足够(至少7天数据)
4. Prophet安装失败可使用统计预测模式
5. 查看详细错误信息: `python3 local_ml_predictor.py --train --type statistical`

**解决:**
- Prophet安装困难: 使用 `--type statistical` 统计预测
- sklearn安装困难: 使用 `--type statistical` 统计预测

---

### 10.5 Grafana无法连接RDS

**症状:** Grafana数据源显示连接失败

**排查:**
1. 检查ECS安全组是否开放3000端口
2. 检查RDS安全组是否允许ECS内网IP访问3306端口
3. 检查datasources.yaml中的RDS_HOST和RDS_PASSWORD是否正确
4. 检查ECS与RDS是否在同一VPC
5. 在ECS上测试MySQL连接: `mysql -h <RDS内网IP> -u root -p`

**解决:**
- 添加ECS安全组入方向规则: 端口3000
- 添加RDS安全组入方向规则: 端口3306，源地址为ECS内网IP

---

### 10.6 Grafana仪表板无数据

**症状:** Grafana组件显示空或错误

**排查:**
1. 检查RDS数据库是否有数据
2. 检查SQL查询语法是否正确
3. 检查数据源配置是否正确
4. 在Grafana中点击面板 → Edit → 查看查询结果
5. 检查时间范围选择是否正确(右上角)

---

### 10.7 预警列表无数据

**症状:** 预警组件显示空

**原因:** 可能模拟数据未产生拥堵情况（速度都>15km/h）

**解决:** 调整流量生成规则，或手动触发拥堵模拟

---

## 附录: 服务资源清理

**课程结束后，释放资源避免持续计费:**

1. **停止Flink作业:** DLI → Flink作业 → 点击 **停止**

2. **释放ECS:** ECS → 实例列表 → 选择实例 → **更多** → **释放**

3. **删除RDS:** RDS → 实例列表 → 选择实例 → **更多** → **删除实例**

4. **删除DWS:** DWS → 集群列表 → 选择集群 → **删除集群**

5. **删除DIS通道:** DIS → 通道列表 → 选择通道 → **删除**

6. **删除OBS桶:** OBS → 桶列表 → 选择桶 → **删除**

**本地ML模型清理:**

```bash
rm -rf /root/traffic-prediction-system/models/*
```

**注意:** 释放前确保已保存所有截图和测试数据！