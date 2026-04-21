-- 智能交通流量预测分析系统 - DWS数据仓库初始化
-- DWS使用PostgreSQL语法，在DWS控制台SQL编辑器中执行
-- 注意: DWS集群默认只有postgres数据库，需要创建schema来组织表

-- ============================================
-- 创建Schema (相当于数据库)
-- ============================================

CREATE SCHEMA IF NOT EXISTS traffic_analytics;

-- 设置默认schema
SET search_path TO traffic_analytics;

-- ============================================
-- 每小时历史流量表 (用于AI训练)
-- ============================================

CREATE TABLE IF NOT EXISTS traffic_analytics.hourly_flow_history (
  hour_timestamp TIMESTAMP NOT NULL,
  intersection_id VARCHAR(20) NOT NULL,
  intersection_name VARCHAR(100),
  vehicle_count INTEGER,
  avg_speed DECIMAL(10,2),
  peak_minute INTEGER,
  weather VARCHAR(20),
  holiday_flag BOOLEAN,
  PRIMARY KEY (hour_timestamp, intersection_id)
);

COMMENT ON TABLE traffic_analytics.hourly_flow_history IS '每小时历史流量表，用于AI模型训练';

-- ============================================
-- 日流量模式表 (统计分析)
-- ============================================

CREATE TABLE IF NOT EXISTS traffic_analytics.daily_pattern (
  date DATE NOT NULL,
  intersection_id VARCHAR(20) NOT NULL,
  total_flow INTEGER,
  peak_hour INTEGER,
  peak_flow INTEGER,
  low_hour INTEGER,
  low_flow INTEGER,
  avg_daily_flow DECIMAL(10,2),
  PRIMARY KEY (date, intersection_id)
);

COMMENT ON TABLE traffic_analytics.daily_pattern IS '日流量模式统计表';

-- ============================================
-- 验证表创建
-- ============================================

SELECT table_name FROM information_schema.tables 
WHERE table_schema = 'traffic_analytics';

SELECT 'DWS数据仓库初始化完成' AS status;