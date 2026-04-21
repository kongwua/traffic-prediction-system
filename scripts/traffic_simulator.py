#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能交通流量预测分析系统 - 交通数据模拟器

功能:
- 模拟城市主要路口的实时交通流量数据
- 数据包含: 路口ID、流量、平均速度、方向等
- 支持批量生成和单条生成
- 可保存到文件或直接输出

使用方法:
  python traffic_simulator.py           # 测试模式，生成10条数据
  python traffic_simulator.py --batch 100   # 批量生成100条
  python traffic_simulator.py --all     # 为所有路口各生成一条
"""

import random
import json
import yaml
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional

# 默认路口配置（模拟城市10个主要路口）
DEFAULT_INTERSECTIONS: List[Tuple[str, str, str, int]] = [
    ('INT001', '人民路口', 'north_south', 4),
    ('INT002', '中山路口', 'east_west', 3),
    ('INT003', '解放路口', 'north_south', 4),
    ('INT004', '建设路口', 'east_west', 2),
    ('INT005', '胜利路口', 'north_south', 4),
    ('INT006', '和平路口', 'east_west', 3),
    ('INT007', '光明路口', 'north_south', 4),
    ('INT008', '幸福路口', 'east_west', 2),
    ('INT009', '团结路口', 'north_south', 3),
    ('INT010', '民主路口', 'east_west', 4),
]


def load_config(config_path: str = 'config/settings.yaml') -> Optional[Dict]:
    """加载配置文件"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        return None


def get_intersection_config(config: Optional[Dict] = None) -> List[Dict]:
    """返回路口配置字典列表"""
    if config and 'intersections' in config:
        return config['intersections']
    
    return [
        {
            'intersection_id': id,
            'intersection_name': name,
            'direction': direction,
            'lane_count': lanes
        }
        for id, name, direction, lanes in DEFAULT_INTERSECTIONS
    ]


def generate_flow(hour: int) -> int:
    """
    根据时间段生成流量值
    
    参数:
        hour: 当前小时 (0-23)
    
    返回:
        流量值
    
    流量规则:
    - 高峰期 (7-9, 17-19): 80-150
    - 平峰期 (10-16): 40-80
    - 低峰期 (0-6, 20-24): 10-40
    """
    if 7 <= hour <= 9 or 17 <= hour <= 19:
        return random.randint(80, 150)
    elif 10 <= hour <= 16:
        return random.randint(40, 80)
    else:
        return random.randint(10, 40)


def generate_speed(flow: int) -> float:
    """
    根据流量生成平均速度 (km/h)
    
    参数:
        flow: 流量值
    
    返回:
        平均速度
    
    速度规则:
    - 流量>100: 拥堵, 速度8-15 km/h
    - 流量>50: 正常, 速度20-35 km/h
    - 流量<=50: 畅通, 速度35-50 km/h
    """
    if flow > 100:
        return round(random.uniform(8, 15), 2)
    elif flow > 50:
        return round(random.uniform(20, 35), 2)
    else:
        return round(random.uniform(35, 50), 2)


def generate_single_record(
    intersection: Dict,
    timestamp: Optional[datetime] = None
) -> Dict:
    """
    生成单条交通流量记录
    
    参数:
        intersection: 路口配置字典
        timestamp: 时间戳(可选，默认当前时间)
    
    返回:
        交通流量记录字典
    """
    if timestamp is None:
        timestamp = datetime.now()
    
    hour = timestamp.hour
    flow = generate_flow(hour)
    speed = generate_speed(flow)
    
    record = {
        "timestamp": timestamp.strftime("%Y-%m-%dT%H:%M:%S"),
        "intersection_id": intersection['intersection_id'],
        "intersection_name": intersection['intersection_name'],
        "vehicle_count": flow,
        "avg_speed": speed,
        "direction": intersection['direction'],
        "lane_count": intersection.get('lane_count', 4)
    }
    
    return record


def generate_batch_data(count: int = 100) -> List[Dict]:
    """
    批量生成多条交通流量数据
    
    参数:
        count: 生成数量
    
    返回:
        记录列表
    """
    intersections = get_intersection_config()
    records = []
    
    for _ in range(count):
        intersection = random.choice(intersections)
        record = generate_single_record(intersection)
        records.append(record)
    
    return records


def generate_all_intersections_data() -> List[Dict]:
    """
    为所有路口各生成一条数据
    
    返回:
        所有路口的记录列表
    """
    intersections = get_intersection_config()
    return [generate_single_record(inter) for inter in intersections]


def generate_historical_data(hours: int = 168) -> List[Dict]:
    """
    生成历史训练数据(用于ModelArts)
    
    参数:
        hours: 历史数据小时数(默认7天=168小时)
    
    返回:
        历史数据记录列表
    """
    intersections = get_intersection_config()
    records = []
    base_time = datetime.now() - timedelta(hours=hours)
    
    weather_options = ['晴', '雨', '阴', '多云']
    
    for hour_offset in range(hours):
        current_time = base_time + timedelta(hours=hour_offset)
        hour = current_time.hour
        
        for intersection in intersections:
            flow = generate_flow(hour)
            speed = generate_speed(flow)
            
            record = {
                "timestamp": current_time.strftime("%Y-%m-%dT%H:%M:%S"),
                "intersection_id": intersection['intersection_id'],
                "intersection_name": intersection['intersection_name'],
                "vehicle_count": flow,
                "avg_speed": speed,
                "weather": random.choice(weather_options),
                "holiday_flag": current_time.weekday() >= 5  # 周末视为假期
            }
            records.append(record)
    
    return records


def records_to_json(records: List[Dict]) -> str:
    """将记录列表转换为JSON字符串"""
    return json.dumps(records, ensure_ascii=False)


def save_to_file(records: List[Dict], filepath: str):
    """保存数据到JSON文件"""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    print(f"数据已保存到: {filepath}")


def save_to_csv(records: List[Dict], filepath: str):
    """保存数据到CSV文件(用于ModelArts训练)"""
    import csv
    
    fieldnames = ['timestamp', 'intersection_id', 'intersection_name', 
                  'vehicle_count', 'avg_speed', 'weather', 'holiday_flag']
    
    with open(filepath, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            # 只写入训练所需的字段
            row = {k: record.get(k, '') for k in fieldnames}
            writer.writerow(row)
    
    print(f"CSV数据已保存到: {filepath}")


def main():
    """主入口"""
    parser = argparse.ArgumentParser(description='交通流量数据模拟器')
    parser.add_argument('--batch', type=int, default=10, help='批量生成数量')
    parser.add_argument('--all', action='store_true', help='为所有路口各生成一条')
    parser.add_argument('--history', type=int, help='生成历史数据(小时数)')
    parser.add_argument('--output', type=str, help='输出文件路径')
    parser.add_argument('--csv', type=str, help='输出CSV文件路径(用于训练)')
    
    args = parser.parse_args()
    
    # 生成数据
    if args.history:
        print(f"生成{args.history}小时历史数据...")
        records = generate_historical_data(args.history)
        print(f"生成完成: {len(records)}条记录")
        
        if args.csv:
            save_to_csv(records, args.csv)
        elif args.output:
            save_to_file(records, args.output)
        else:
            print(records_to_json(records[:5]))
    
    elif args.all:
        records = generate_all_intersections_data()
        print(f"为{len(records)}个路口各生成一条数据:")
        for record in records:
            print(json.dumps(record, ensure_ascii=False))
    
    else:
        records = generate_batch_data(args.batch)
        print(f"生成{len(records)}条数据:")
        for record in records[:5]:
            print(json.dumps(record, ensure_ascii=False))
        
        if args.output:
            save_to_file(records, args.output)


if __name__ == "__main__":
    main()