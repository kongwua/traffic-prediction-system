-- 智能交通流量预测分析系统 - 路口维度数据
-- 在RDS MySQL中执行

USE traffic_monitor;

-- ============================================
-- 插入10个模拟路口的维度信息
-- ============================================

INSERT INTO intersection_info (
  intersection_id, 
  intersection_name, 
  latitude, 
  longitude, 
  lane_count, 
  road_type, 
  district, 
  direction
) VALUES
('INT001', '人民路口', 23.125000, 113.280000, 4, 'MAIN', '中心区', 'north_south'),
('INT002', '中山路口', 23.126000, 113.281000, 3, 'MAIN', '中心区', 'east_west'),
('INT003', '解放路口', 23.127000, 113.282000, 4, 'MAIN', '商业区', 'north_south'),
('INT004', '建设路口', 23.128000, 113.283000, 2, 'SECONDARY', '商业区', 'east_west'),
('INT005', '胜利路口', 23.129000, 113.284000, 4, 'MAIN', '工业区', 'north_south'),
('INT006', '和平路口', 23.130000, 113.285000, 3, 'SECONDARY', '工业区', 'east_west'),
('INT007', '光明路口', 23.131000, 113.286000, 4, 'MAIN', '居民区', 'north_south'),
('INT008', '幸福路口', 23.132000, 113.287000, 2, 'SECONDARY', '居民区', 'east_west'),
('INT009', '团结路口', 23.133000, 113.288000, 3, 'INTERSECTION', '居民区', 'north_south'),
('INT010', '民主路口', 23.134000, 113.289000, 4, 'MAIN', '居民区', 'east_west')
ON DUPLICATE KEY UPDATE 
  intersection_name = VALUES(intersection_name),
  lane_count = VALUES(lane_count);

-- ============================================
-- 验证数据插入
-- ============================================

SELECT * FROM intersection_info ORDER BY intersection_id;

SELECT '路口维度数据插入完成' AS status;