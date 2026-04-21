-- 智能交通流量预测分析系统 - RDS数据库初始化
-- 在MySQL客户端或华为云DAS中执行

-- ============================================
-- 创建数据库
-- ============================================

CREATE DATABASE IF NOT EXISTS traffic_monitor 
DEFAULT CHARACTER SET utf8mb4 
DEFAULT COLLATE utf8mb4_general_ci;

USE traffic_monitor;

-- ============================================
-- 实时流量统计表
-- ============================================

CREATE TABLE IF NOT EXISTS realtime_flow_stats (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  intersection_id VARCHAR(20) NOT NULL,
  intersection_name VARCHAR(100),
  total_flow INT DEFAULT 0,
  avg_speed DECIMAL(10,2),
  window_start TIMESTAMP,
  window_end TIMESTAMP,
  update_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_intersection (intersection_id),
  INDEX idx_time (window_end),
  INDEX idx_update (update_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================
-- 拥堵预警表
-- ============================================

CREATE TABLE IF NOT EXISTS congestion_alerts (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  intersection_id VARCHAR(20) NOT NULL,
  intersection_name VARCHAR(100),
  alert_type ENUM('CONGESTION', 'PREDICTED_PEAK') DEFAULT 'CONGESTION',
  current_speed DECIMAL(10,2),
  predicted_flow INT,
  alert_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  status ENUM('ACTIVE', 'RESOLVED') DEFAULT 'ACTIVE',
  INDEX idx_alert_time (alert_time),
  INDEX idx_status (status),
  INDEX idx_intersection (intersection_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================
-- AI预测结果表
-- ============================================

CREATE TABLE IF NOT EXISTS flow_predictions (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  intersection_id VARCHAR(20) NOT NULL,
  intersection_name VARCHAR(100),
  prediction_time TIMESTAMP NOT NULL,
  predicted_flow INT,
  confidence DECIMAL(5,2),
  peak_flag BOOLEAN DEFAULT FALSE,
  model_version VARCHAR(50),
  create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_prediction_time (prediction_time),
  INDEX idx_intersection (intersection_id),
  INDEX idx_create (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================
-- 路口维度信息表
-- ============================================

CREATE TABLE IF NOT EXISTS intersection_info (
  intersection_id VARCHAR(20) PRIMARY KEY,
  intersection_name VARCHAR(100) NOT NULL,
  latitude DECIMAL(10,6),
  longitude DECIMAL(10,6),
  lane_count INT DEFAULT 4,
  road_type ENUM('MAIN', 'SECONDARY', 'INTERSECTION') DEFAULT 'MAIN',
  district VARCHAR(50),
  direction VARCHAR(20),
  create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================
-- 验证表创建
-- ============================================

SHOW TABLES;

SELECT 'RDS数据库初始化完成' AS status;