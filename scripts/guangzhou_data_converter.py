#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
广州交通速度数据集预处理脚本

功能:
- 下载广州交通速度数据集
- 转换字段格式适配本项目
- 估算流量数据（注意：流量是从速度估算的，非真实测量值）
- 生成训练数据CSV

数据来源: https://github.com/sysuits/urban-traffic-speed-dataset-Guangzhou

数据集说明:
- 原始数据位于: traffic-prediction-system/data/ 目录
- 下载后文件: speeddata_Aug.csv, speeddata_Sep.csv
- 输出文件: guangzhou_training_data.csv (或自定义)

重要提示:
- 本数据集仅包含真实速度数据，流量(vehicle_count)是根据速度估算生成的
- 估算公式: 拥堵(<15km/h)→高流量, 畅通(>35km/h)→低流量
- 若需真实流量数据，建议使用PEMS数据集

使用方法:
  # 下载原始数据（约185万条记录）
  python guangzhou_data_converter.py --download
  
  # 转换全部数据
  python guangzhou_data_converter.py --convert
  
  # 快速测试：采样1万条
  python guangzhou_data_converter.py --download --convert --sample 10000
  
  # 指定数据目录
  python guangzhou_data_converter.py --convert --data-dir ../urban-traffic-speed-dataset-Guangzhou
"""

import os
import csv
import random
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import urllib.request

# 数据集URL
DATA_URLS = {
    'aug': 'https://raw.githubusercontent.com/sysuits/urban-traffic-speed-dataset-Guangzhou/master/speeddata_Aug.csv',
    'sep': 'https://raw.githubusercontent.com/sysuits/urban-traffic-speed-dataset-Guangzhou/master/speeddata_Sep.csv'
}

# 路段名称映射（214个路段）
ROAD_NAMES = [
    '人民路口', '中山路口', '解放路口', '建设路口', '胜利路口',
    '和平路口', '光明路口', '幸福路口', '团结路口', '民主路口',
    '天河路口', '珠江路口', '白云路口', '荔湾路口', '越秀路口',
    '海珠路口', '番禺路口', '花都路口', '增城路口', '从化路口',
]  # 示例名称，可根据实际情况扩展


def download_data(data_dir: str = 'data'):
    """
    下载原始数据集
    
    参数:
        data_dir: 数据存储目录，默认为 'data'（相对于脚本所在目录）
                  可通过 --data-dir 参数指定其他路径
    
    文件:
        - speeddata_Aug.csv: 8月数据（约1.5GB）
        - speeddata_Sep.csv: 9月数据（约1.5GB）
    """
    os.makedirs(data_dir, exist_ok=True)
    
    for month, url in DATA_URLS.items():
        filepath = os.path.join(data_dir, f'speeddata_{month.capitalize()}.csv')
        
        if os.path.exists(filepath):
            print(f"文件已存在: {filepath}")
            continue
        
        print(f"下载{month}月数据: {url}")
        try:
            urllib.request.urlretrieve(url, filepath)
            print(f"下载完成: {filepath}")
        except Exception as e:
            print(f"下载失败: {e}")
            print(f"请手动下载: {url}")


def day_time_to_timestamp(day_id: int, time_id: int, base_date: Optional[datetime] = None) -> datetime:
    """
    将day_id和time_id转换为完整时间戳
    
    参数:
        day_id: 日期ID (1=Aug.1, 61=Sep.30)
        time_id: 时间窗口ID (1=00:00-00:10, 144=23:50-24:00)
    
    返回:
        datetime对象
    """
    if base_date is None:
        base_date = datetime(2016, 8, 1)
    
    # 计算日期偏移
    date = base_date + timedelta(days=day_id - 1)
    
    # 计算时间偏移（每个time_id代表10分钟）
    minutes = (time_id - 1) * 10
    time_offset = timedelta(minutes=minutes)
    
    return date + time_offset


def estimate_flow_from_speed(speed: float) -> int:
    """
    根据速度估算流量
    
    模型假设:
    - 速度低(拥堵) → 流量高（车多排队）
    - 速度高(畅通) → 流量低（车少）
    """
    if speed < 15:
        return random.randint(100, 150)
    elif speed < 25:
        return random.randint(60, 100)
    elif speed < 35:
        return random.randint(30, 60)
    else:
        return random.randint(10, 30)


def get_weather_simulation(timestamp: datetime) -> str:
    """模拟天气数据"""
    month = timestamp.month
    if month == 8:
        return random.choice(['晴', '晴', '晴', '雨', '阴'])
    else:
        return random.choice(['晴', '阴', '雨', '多云'])


def convert_record(row: Dict, road_name_map: Dict) -> Dict:
    """
    转换单条记录格式
    
    原始字段: road_id, day_id, time_id, speed
    目标字段: timestamp, intersection_id, intersection_name, vehicle_count, avg_speed, weather, holiday_flag
    """
    road_id = int(row['road_id'])
    day_id = int(row['day_id'])
    time_id = int(row['time_id'])
    speed = float(row['speed'])
    
    # 转换时间戳
    timestamp = day_time_to_timestamp(day_id, time_id)
    
    # 获取路段名称
    intersection_name = road_name_map.get(road_id, f'路段{road_id}')
    
    # 估算流量
    flow = estimate_flow_from_speed(speed)
    
    # 模拟天气
    weather = get_weather_simulation(timestamp)
    
    # 判断是否假期（周末）
    holiday_flag = timestamp.weekday() >= 5
    
    return {
        'timestamp': timestamp.strftime('%Y-%m-%dT%H:%M:%S'),
        'intersection_id': f'INT{road_id:03d}',
        'intersection_name': intersection_name,
        'vehicle_count': flow,
        'avg_speed': round(speed, 2),
        'weather': weather,
        'holiday_flag': holiday_flag
    }


def process_csv_files(
    input_dir: str = 'data',
    output_file: str = 'guangzhou_training_data.csv',
    sample_size: Optional[int] = None
):
    """
    处理CSV文件并转换格式
    
    参数:
        input_dir: 原始数据目录，包含 speeddata_Aug.csv 和 speeddata_Sep.csv
                   默认为 'data'（相对于脚本所在目录）
        output_file: 输出CSV文件路径，默认为当前目录下的 guangzhou_training_data.csv
        sample_size: 采样数量限制（用于快速测试），None表示处理全部数据
    
    输出字段:
        timestamp, intersection_id, intersection_name, vehicle_count, avg_speed, weather, holiday_flag
    
    注意:
        vehicle_count 是从 speed 估算生成的，非真实测量值
    """
    # 构建路段名称映射
    road_name_map = {}
    for i, name in enumerate(ROAD_NAMES, 1):
        road_name_map[i] = name
    # 对于超过ROAD_NAMES数量的路段，使用默认名称
    for i in range(len(ROAD_NAMES) + 1, 215):
        road_name_map[i] = f'广州路段{i}'
    
    converted_records = []
    total_count = 0
    
    # 处理8月和9月数据
    for month in ['Aug', 'Sep']:
        filepath = os.path.join(input_dir, f'speeddata_{month}.csv')
        
        if not os.path.exists(filepath):
            print(f"文件不存在: {filepath}")
            continue
        
        print(f"处理文件: {filepath}")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                converted = convert_record(row, road_name_map)
                converted_records.append(converted)
                total_count += 1
                
                # 如果指定了采样数量，提前停止
                if sample_size and total_count >= sample_size:
                    break
        
        print(f"处理完成: {len(converted_records)}条")
        
        if sample_size and total_count >= sample_size:
            break
    
    # 写入输出文件
    fieldnames = [
        'timestamp', 'intersection_id', 'intersection_name',
        'vehicle_count', 'avg_speed', 'weather', 'holiday_flag'
    ]
    
    with open(output_file, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(converted_records)
    
    print(f"\n=== 数据转换完成 ===")
    print(f"总记录数: {len(converted_records)}")
    print(f"输出文件: {output_file}")
    print(f"字段: {fieldnames}")
    
    return converted_records


def show_statistics(records: List[Dict]):
    """显示数据统计信息"""
    if not records:
        return
    
    print("\n=== 数据统计 ===")
    
    # 路段统计
    unique_roads = set(r['intersection_id'] for r in records)
    print(f"路段数量: {len(unique_roads)}")
    
    # 时间范围
    timestamps = [datetime.strptime(r['timestamp'], '%Y-%m-%dT%H:%M:%S') for r in records]
    print(f"时间范围: {min(timestamps)} 至 {max(timestamps)}")
    
    # 速度统计
    speeds = [r['avg_speed'] for r in records]
    print(f"速度范围: {min(speeds)} - {max(speeds)} km/h")
    print(f"平均速度: {sum(speeds)/len(speeds):.2f} km/h")
    
    # 流量统计
    flows = [r['vehicle_count'] for r in records]
    print(f"流量范围: {min(flows)} - {max(flows)}")
    print(f"平均流量: {sum(flows)/len(flows):.0f}")


def main():
    parser = argparse.ArgumentParser(description='广州交通数据转换器')
    parser.add_argument('--download', action='store_true', help='下载原始数据')
    parser.add_argument('--convert', action='store_true', help='转换数据格式')
    parser.add_argument('--sample', type=int, help='采样数量（用于快速测试）')
    parser.add_argument('--output', type=str, default='guangzhou_training_data.csv', help='输出文件名')
    parser.add_argument('--data-dir', type=str, default='data', help='原始数据目录')
    
    args = parser.parse_args()
    
    if args.download:
        download_data(args.data_dir)
    
    if args.convert:
        records = process_csv_files(
            input_dir=args.data_dir,
            output_file=args.output,
            sample_size=args.sample
        )
        show_statistics(records)
    
    if not args.download and not args.convert:
        print("请指定操作:")
        print("  --download: 下载原始数据")
        print("  --convert: 转换数据格式")
        print("  --sample N: 采样N条数据")
        print("\n示例:")
        print("  python guangzhou_data_converter.py --download")
        print("  python guangzhou_data_converter.py --convert")
        print("  python guangzhou_data_converter.py --download --convert --sample 10000")


if __name__ == "__main__":
    main()