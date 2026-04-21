-- 智能交通流量预测分析系统 - DLI Flink SQL流处理作业
-- 在华为云DLI控制台创建Flink SQL作业，复制以下内容

-- ============================================
-- 第一部分: 创建DIS源表
-- ============================================

CREATE SOURCE STREAM traffic_stream (
  timestamp STRING,
  intersection_id STRING,
  intersection_name STRING,
  vehicle_count INT,
  avg_speed FLOAT,
  direction STRING,
  lane_count INT
) WITH (
  type = 'dis',
  region = 'cn-north-4',  -- 替换为你的区域
  channel = 'traffic-flow-stream',  -- 替换为你的DIS Stream名称
  partition_count = '3',
  encode = 'json',
  json_config = 'timestamp=/timestamp;intersection_id=/intersection_id;intersection_name=/intersection_name;vehicle_count=/vehicle_count;avg_speed=/avg_speed;direction=/direction;lane_count=/lane_count'
);

-- ============================================
-- 第二部分: 创建RDS结果表连接
-- ============================================

-- 实时流量统计结果表
CREATE SINK STREAM realtime_flow_stats_sink (
  intersection_id STRING,
  intersection_name STRING,
  total_flow INT,
  avg_speed FLOAT,
  window_start STRING,
  window_end STRING
) WITH (
  type = 'rds',
  region = 'cn-north-4',  -- 替换为你的区域
  db_url = 'jdbc:mysql://192.168.0.xxx:3306/traffic_monitor',  -- 替换为RDS内网IP
  db_username = 'root',
  db_password = 'your-password',  -- 替换为你的密码
  table_name = 'realtime_flow_stats',
  field_names = 'intersection_id,intersection_name,total_flow,avg_speed,window_start,window_end'
);

-- 拥堵预警结果表
CREATE SINK STREAM congestion_alerts_sink (
  intersection_id STRING,
  intersection_name STRING,
  alert_type STRING,
  current_speed FLOAT,
  alert_time STRING,
  status STRING
) WITH (
  type = 'rds',
  region = 'cn-north-4',
  db_url = 'jdbc:mysql://192.168.0.xxx:3306/traffic_monitor',  -- 替换为RDS内网IP
  db_username = 'root',
  db_password = 'your-password',  -- 替换为你的密码
  table_name = 'congestion_alerts',
  field_names = 'intersection_id,intersection_name,alert_type,current_speed,alert_time,status'
);

-- ============================================
-- 第三部分: 5秒滚动窗口聚合
-- ============================================

CREATE VIEW intersection_flow_5s AS
SELECT 
  intersection_id,
  intersection_name,
  SUM(vehicle_count) as window_flow,
  AVG(avg_speed) as window_avg_speed,
  COUNT(*) as record_count,
  CAST(TUMBLE_START(timestamp, INTERVAL '5' SECOND) AS STRING) as window_start,
  CAST(TUMBLE_END(timestamp, INTERVAL '5' SECOND) AS STRING) as window_end
FROM traffic_stream
GROUP BY 
  intersection_id,
  intersection_name,
  TUMBLE(timestamp, INTERVAL '5' SECOND);

-- ============================================
-- 第四部分: 写入实时统计结果
-- ============================================

INSERT INTO realtime_flow_stats_sink
SELECT 
  intersection_id,
  intersection_name,
  CAST(window_flow AS INT) as total_flow,
  window_avg_speed,
  window_start,
  window_end
FROM intersection_flow_5s;

-- ============================================
-- 第五部分: 拥堵检测逻辑
-- ============================================

-- 拥堵检测视图 (速度<15km/h判定为拥堵)
CREATE VIEW congestion_detection AS
SELECT 
  intersection_id,
  intersection_name,
  window_avg_speed,
  window_end,
  CASE WHEN window_avg_speed < 15 THEN 'CONGESTION' ELSE 'NORMAL' END as status
FROM intersection_flow_5s;

-- 写入拥堵预警
INSERT INTO congestion_alerts_sink
SELECT 
  intersection_id,
  intersection_name,
  'CONGESTION' as alert_type,
  window_avg_speed as current_speed,
  window_end as alert_time,
  'ACTIVE' as status
FROM congestion_detection
WHERE status = 'CONGESTION';

-- ============================================
-- 配置说明
-- ============================================
-- 运行参数配置:
-- CU数量: 2
-- 所属队列: queue_flink (需提前创建)
-- 运行模式: 流模式
-- 检查点间隔: 60秒

-- 启动前确保:
-- 1. DIS Stream已创建并有数据流入
-- 2. RDS表结构已初始化
-- 3. DLI队列已创建
-- 4. 网络安全组允许DLI访问RDS