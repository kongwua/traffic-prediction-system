# 部署执行清单

**执行者:** 按照以下步骤在华为云控制台操作，每完成一项打勾 ✓

---

## Section 2: 华为云服务开通

### 2.1 登录控制台
- [ ] 打开 https://console.huaweicloud.com 并登录
- [ ] 选择区域: **华北-北京四** (左上角下拉菜单)
- [ ] 截图: `docs/screenshots/01_console_login.png`

### 2.2 创建VPC
- [ ] 服务列表 → 网络 → 虚拟私有云 VPC
- [ ] 点击"创建虚拟私有云"
- [ ] 配置:
  ```
  名称: traffic-vpc
  CIDR: 192.168.0.0/16
  子网名称: traffic-subnet
  子网CIDR: 192.168.0.0/24
  ```
- [ ] 点击"立即创建"，等待完成
- [ ] 截图: `02_vpc_created.png`
- [ ] **记录:** VPC名称 = traffic-vpc

### 2.3 申请EIP
- [ ] 服务列表 → 网络 → 弹性公网IP EIP
- [ ] 点击"购买弹性公网IP"
- [ ] 配置:
  ```
  线路类型: 全动态BGP
  带宽: 5 Mbit/s
  带宽计费: 按带宽计费
  ```
- [ ] 点击"立即购买"
- [ ] 截图: `03_eip_created.png`
- [ ] **记录:** 公网IP = _______________

### 2.4 开通DIS
- [ ] 服务列表 → 大数据 → 数据接入服务 DIS
- [ ] 点击"开通服务"（如首次使用）
- [ ] 点击"购买数据通道"
- [ ] 配置:
  ```
  通道名称: traffic-flow-stream
  通道类型: 普通
  分区数量: 3
  数据格式: JSON
  生命周期: 24小时
  ```
- [ ] 点击"立即购买"
- [ ] 等待状态变为"正常运行"
- [ ] 截图: `04_dis_created.png`
- [ ] **记录:** Stream名称 = traffic-flow-stream

### 2.5 开通RDS MySQL
- [ ] 服务列表 → 数据库 → 云数据库 RDS
- [ ] 点击"购买数据库实例"
- [ ] 配置 (**注意网络配置!**):
  ```
  数据库引擎: MySQL 5.7
  实例类型: 单机
  存储类型: SSD云盘
  规格: 2vCPUs | 4GB
  
  网络 (关键!):
  - VPC: traffic-vpc (必须选这个!)
  - 子网: traffic-subnet
  
  实例名称: traffic-rds
  账号: root
  密码: _______________ (自己设置并记录!)
  ```
- [ ] 点击"立即购买"
- [ ] 等待创建完成 (5-10分钟)
- [ ] 点击实例名称 → 连接管理 → 记录内网IP
- [ ] 截图: `05_rds_created.png`
- [ ] **记录:** 
  - RDS内网IP = _______________
  - RDS密码 = _______________

### 2.6 开通DWS
- [ ] 服务列表 → 大数据 → 数据仓库服务 DWS
- [ ] 点击"购买数据仓库集群"
- [ ] 配置:
  ```
  集群名称: traffic-dws
  集群类型: 标准型
  节点规格: 最小规格 (省钱)
  节点数量: 3
  
  网络:
  - VPC: traffic-vpc
  - 子网: traffic-subnet
  
  管理员账号: dbadmin
  管理员密码: _______________
  ```
- [ ] 点击"立即购买"
- [ ] 等待创建完成 (10-15分钟)
- [ ] 截图: `06_dws_created.png`
- [ ] **记录:** 
  - DWS内网IP = _______________
  - DWS密码 = _______________

### 2.7 开通DLI
- [ ] 服务列表 → 大数据 → 数据湖探索 DLI
- [ ] 点击"开通服务"（如首次使用）
- [ ] 左侧 → 队列管理 → 购买队列
- [ ] 配置:
  ```
  队列名称: queue_flink
  队列类型: 通用队列
  CU数量: 2
  ```
- [ ] 点击"立即购买"
- [ ] 截图: `07_dli_queue_created.png`
- [ ] **记录:** 队列名称 = queue_flink

### 2.8 开通ECS
- [ ] 服务列表 → 计算 → 弹性云服务器 ECS
- [ ] 点击"购买弹性云服务器"
- [ ] 配置:
  ```
  CPU架构: x86计算型
  规格: s6.large.2 (2vCPUs | 4GB)
  镜像: Ubuntu 22.04 64bit
  
  网络:
  - VPC: traffic-vpc
  - 子网: traffic-subnet
  - 弹性公网IP: 使用已有 (选之前申请的EIP)
  
  登录方式: 密码
  用户名: root
  密码: _______________
  ```
- [ ] 点击"立即购买"
- [ ] 等待创建完成 (约3分钟)
- [ ] 截图: `08_ecs_created.png`
- [ ] **记录:** 
  - ECS公网IP = _______________
  - ECS密码 = _______________

### 2.9 开通OBS
- [ ] 服务列表 → 存储 → 对象存储服务 OBS
- [ ] 点击"创建桶"
- [ ] 第一个桶:
  ```
  桶名称: traffic-history-data-xxx (全局唯一)
  存储类别: 标准存储
  桶策略: 私有
  ```
- [ ] 点击"立即创建"
- [ ] 第二个桶:
  ```
  桶名称: traffic-model-storage-xxx
  其他配置同上
  ```
- [ ] 截图: `09_obs_created.png`

### 2.10 获取AK/SK
- [ ] 控制台首页 → 右上角账号名 → "我的凭证"
- [ ] 点击"访问密钥" → "新增访问密钥"
- [ ] 输入密码验证 → 下载CSV文件
- [ ] 打开CSV，记录:
  - Access Key ID = _______________
  - Secret Access Key = _______________
- [ ] 记录项目ID:
  - 项目ID (华北-北京四) = _______________

---

## Section 3: 数据库初始化

### 3.1 RDS MySQL初始化
- [ ] 服务列表 → 数据库 → 数据管理服务 DAS
- [ ] 点击"新增数据库实例连接"
- [ ] 配置:
  ```
  实例类型: 云数据库RDS实例
  实例: traffic-rds
  账号: root
  密码: (你的RDS密码)
  ```
- [ ] 点击"连接"
- [ ] 进入SQL窗口 → 点击"打开文件"
- [ ] 选择 `database/rds_init.sql` → 执行
- [ ] 确认左侧显示 `traffic_monitor` 数据库和4个表:
  - realtime_flow_stats
  - congestion_alerts
  - flow_predictions
  - intersection_info
- [ ] 截图: `10_rds_tables_created.png`

### 3.2 插入路口数据
- [ ] DAS SQL窗口 → 打开文件
- [ ] 选择 `database/intersection_data.sql` → 执行
- [ ] 验证查询:
  ```sql
  SELECT * FROM intersection_info;
  ```
- [ ] 确认返回10条路口数据
- [ ] 截图: `11_intersection_data_inserted.png`

### 3.3 DWS初始化
- [ ] 服务列表 → 大数据 → 数据仓库服务 DWS
- [ ] 点击集群名称 → 连接集群 → SQL编辑器
- [ ] 打开文件 `database/dws_init.sql` 或手动粘贴执行
- [ ] 验证查询:
  ```sql
  SELECT table_name FROM information_schema.tables 
  WHERE table_schema = 'traffic_analytics';
  ```
- [ ] 确认返回2个表:
  - hourly_flow_history
  - daily_pattern
- [ ] 截图: `12_dws_tables_created.png`

---

## Section 4: 代码部署到ECS

### 4.1 SSH连接ECS
- [ ] 本地终端执行:
  ```bash
  ssh root@<ECS公网IP>
  ```
- [ ] 输入密码登录
- [ ] 截图: `13_ssh_connected.png`

### 4.2 上传代码
- [ ] 在ECS创建目录:
  ```bash
  mkdir -p /root/traffic-prediction-system
  ```
- [ ] 本地执行SCP上传:
  ```bash
  scp -r /Users/a0000/Documents/云计算实验/2 课程大作业/project/traffic-prediction-system/* root@<ECS公网IP>:/root/traffic-prediction-system/
  ```
- [ ] 截图: `14_code_uploaded.png`

### 4.3 安装Python依赖
- [ ] ECS上执行:
  ```bash
  apt update
  apt install python3 python3-pip -y
  
  pip3 install huaweicloudsdkdis
  pip3 install pymysql
  pip3 install requests
  pip3 install pyyaml
  pip3 install pandas numpy
  
  # 可选(高精度预测)
  pip3 install prophet
  pip3 install scikit-learn
  ```
- [ ] 截图: `15_python_deps_installed.png`

### 4.4 配置settings.yaml
- [ ] 复制并编辑配置:
  ```bash
  cd /root/traffic-prediction-system
  cp config/settings.yaml.example config/settings.yaml
  vi config/settings.yaml
  ```
- [ ] 替换占位符:
  ```yaml
  huawei_cloud:
    project_id: "填入项目ID"
    ak: "填入AK"
    sk: "填入SK"
  
  rds:
    host: "填入RDS内网IP"
    password: "填入RDS密码"
  
  dws:
    host: "填入DWS内网IP"
    password: "填入DWS密码"
  ```
- [ ] 截图: `16_settings_configured.png`

### 4.5 测试模拟器
- [ ] ECS执行:
  ```bash
  cd /root/traffic-prediction-system/scripts
  python3 traffic_simulator.py --batch 10
  ```
- [ ] 确认输出JSON格式数据
- [ ] 截图: `17_simulator_test.png`

### 4.6 测试DIS写入
- [ ] ECS执行:
  ```bash
  python3 dis_publisher.py --batch 50
  ```
- [ ] DIS控制台 → 通道 → 监控 → 确认数据写入量增加
- [ ] 截图: `18_dis_publisher_test.png`

---

## Section 5: DLI Flink作业配置

### 5.1 创建Flink作业
- [ ] 服务列表 → 大数据 → 数据湖探索 DLI
- [ ] 左侧 → 作业管理 → Flink作业
- [ ] 点击"创建作业"
- [ ] 配置:
  ```
  类型: Flink SQL
  名称: traffic_realtime_processing
  ```
- [ ] 截图: `19_flink_job_created.png`

### 5.2 编辑SQL
- [ ] 点击作业名称进入编辑
- [ ] 打开文件或粘贴 `flink/traffic_streaming.sql`
- [ ] **修改占位符:**
  ```sql
  -- Line 40: 替换RDS内网IP
  db_url = 'jdbc:mysql://192.168.0.xxx:3306/traffic_monitor'
  
  -- Line 42: 替换密码
  db_password = 'your-password'
  
  -- Line 58: 同样替换
  ```
- [ ] 点击"语义校验"
- [ ] 确认显示"校验成功"
- [ ] 截图: `20_flink_sql_validated.png`

### 5.3 配置运行参数
- [ ] 点击右侧"运行参数"
- [ ] 配置:
  ```
  CU数量: 2
  所属队列: queue_flink
  运行模式: 流模式
  检查点间隔: 60秒
  ```
- [ ] 截图: `21_flink_params.png`

### 5.4 启动作业
- [ ] 点击"立即启动"
- [ ] 等待状态变为"运行中" (1-2分钟)
- [ ] 点击"作业监控"查看输入/输出记录数
- [ ] 截图: `22_flink_running.png`

### 5.5 验证数据
- [ ] DAS执行:
  ```sql
  SELECT * FROM realtime_flow_stats ORDER BY window_end DESC LIMIT 20;
  ```
- [ ] 确认有数据
- [ ] 截图: `23_rds_streaming_data.png`

---

## Section 6: 本地ML训练与推理

### 6.1 生成训练数据
- [ ] ECS执行:
  ```bash
  cd /root/traffic-prediction-system/scripts
  python3 traffic_simulator.py --history 168 --csv training_data.csv
  ```
- [ ] 确认生成约1680条数据
- [ ] 截图: `24_training_data.png`

### 6.2 训练模型
- [ ] ECS执行:
  ```bash
  python3 local_ml_predictor.py --train --type statistical
  ```
- [ ] 确认输出"训练完成"和模型保存路径
- [ ] 截图: `25_ml_trained.png`

### 6.3 测试预测
- [ ] ECS执行:
  ```bash
  python3 local_ml_predictor.py --predict --type statistical
  ```
- [ ] 确认输出10个路口预测结果
- [ ] 截图: `26_ml_predict.png`

### 6.4 写入预测结果
- [ ] ECS执行:
  ```bash
  python3 prediction_caller.py --mode local_ml
  ```
- [ ] DAS验证:
  ```sql
  SELECT * FROM flow_predictions ORDER BY prediction_time DESC LIMIT 10;
  ```
- [ ] 截图: `27_predictions_in_rds.png`

---

## Section 7: Grafana可视化部署

### 7.1 安装Docker
- [ ] ECS执行:
  ```bash
  apt update
  apt install -y ca-certificates curl gnupg
  
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
  chmod a+r /etc/apt/keyrings/docker.gpg
  
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo \"$VERSION_CODENAME\") stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
  
  apt update
  apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  
  systemctl start docker
  systemctl enable docker
  ```
- [ ] 截图: `28_docker_installed.png`

### 7.2 配置Grafana数据源
- [ ] 修改grafana配置:
  ```bash
  cd /root/traffic-prediction-system/grafana
  vi datasources.yaml
  
  # 修改 url 和 password:
  url: <RDS内网IP>:3306
  password: <RDS密码>
  ```
- [ ] 截图: `29_grafana_datasource.png`

### 7.3 启动Grafana
- [ ] ECS执行:
  ```bash
  cd /root/traffic-prediction-system/grafana
  docker compose up -d
  docker ps | grep grafana
  ```
- [ ] 截图: `30_grafana_running.png`

### 7.4 配置安全组
- [ ] 华为云控制台 → ECS → 安全组 → 入方向规则
- [ ] 添加规则:
  ```
  协议: TCP
  端口: 3000
  源地址: 0.0.0.0/0
  ```
- [ ] 截图: `31_security_group_3000.png`

### 7.5 访问Grafana
- [ ] 浏览器访问: `http://<ECS公网IP>:3000`
- [ ] 登录: admin / admin123
- [ ] 点击 Dashboards → 查看仪表板
- [ ] 截图: `32_grafana_dashboard.png`

---

## Section 8: 系统联调测试

### 8.1 启动完整数据流
- [ ] ECS执行:
  ```bash
  cd /root/traffic-prediction-system/scripts
  python3 dis_publisher.py --interval 1
  ```
- [ ] 观察:
  - DIS监控数据写入增加
  - DLI Flink输入记录增加
  - RDS表数据更新
- [ ] 截图: `33_full_pipeline.png`

### 8.2 验证各组件
- [ ] DIS控制台: 数据写入量 ✓
- [ ] DLI控制台: 输入/输出记录数 ✓
- [ ] RDS DAS: 
  ```sql
  SELECT COUNT(*) FROM realtime_flow_stats;
  SELECT COUNT(*) FROM congestion_alerts WHERE status='ACTIVE';
  ```
- [ ] Grafana: 各组件显示数据 ✓
- [ ] 截图: `34_all_verified.png`

---

## 关键信息汇总表

| 服务 | 关键参数 | 值 |
|------|----------|-----|
| VPC | 名称 | traffic-vpc |
| EIP | 公网IP | _______________ |
| DIS | Stream名称 | traffic-flow-stream |
| RDS | 内网IP | _______________ |
| RDS | 密码 | _______________ |
| DWS | 内网IP | _______________ |
| DWS | 密码 | _______________ |
| DLI | 队列名称 | queue_flink |
| ECS | 公网IP | _______________ |
| ECS | 密码 | _______________ |
| AK/SK | Access Key | _______________ |
| AK/SK | Secret Key | _______________ |
| 项目ID | cn-north-4 | _______________ |

---

## 截图清单 (共34张)

1. 01_console_login.png
2. 02_vpc_created.png
3. 03_eip_created.png
4. 04_dis_created.png
5. 05_rds_created.png
6. 06_dws_created.png
7. 07_dli_queue_created.png
8. 08_ecs_created.png
9. 09_obs_created.png
10. 10_rds_tables_created.png
11. 11_intersection_data_inserted.png
12. 12_dws_tables_created.png
13. 13_ssh_connected.png
14. 14_code_uploaded.png
15. 15_python_deps_installed.png
16. 16_settings_configured.png
17. 17_simulator_test.png
18. 18_dis_publisher_test.png
19. 19_flink_job_created.png
20. 20_flink_sql_validated.png
21. 21_flink_params.png
22. 22_flink_running.png
23. 23_rds_streaming_data.png
24. 24_training_data.png
25. 25_ml_trained.png
26. 26_ml_predict.png
27. 27_predictions_in_rds.png
28. 28_docker_installed.png
29. 29_grafana_datasource.png
30. 30_grafana_running.png
31. 31_security_group_3000.png
32. 32_grafana_dashboard.png
33. 33_full_pipeline.png
34. 34_all_verified.png

---

**完成后:** 将截图文件夹用于课程报告附录