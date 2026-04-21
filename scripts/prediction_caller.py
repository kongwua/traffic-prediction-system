#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能交通流量预测分析系统 - 定时推理脚本

功能:
- 查询RDS中最近1小时的交通数据
- 调用本地ML模型进行流量预测(无需ModelArts)
- 将预测结果写入RDS
- 检测预测高峰并写入预警表

推理模式说明:
- 本地ML推理(默认): 使用本地训练的模型进行预测，无需云AI服务
- Mock推理: 当本地模型未训练时，使用模拟预测数据
- ModelArts推理(可选): 如已开通ModelArts，可配置使用

成本提示:
- 本地ML推理无需云AI服务，免费使用
- Mock推理无需任何模型，适合快速测试
- ModelArts推理需保持在线服务运行，按需计费

依赖:
  pip install pymysql requests pyyaml pandas numpy prophet scikit-learn

使用方法:
  python prediction_caller.py           # 执行一次推理(默认本地ML)
  python prediction_caller.py --loop    # 循环执行(每小时)
  python prediction_caller.py --mock    # 使用Mock推理模式
"""
智能交通流量预测分析系统 - 定时推理脚本

功能:
- 查询RDS中最近1小时的交通数据
- 调用ModelArts推理服务进行流量预测（或使用Mock模拟推理）
- 将预测结果写入RDS
- 检测预测高峰并写入预警表

推理模式说明:
- Mock推理（默认）: 当modelarts.model_id未配置时，使用模拟预测数据
  预测值基于历史数据随机波动(±20%)，适用于开发测试和课程演示
- 真实推理: 配置model_id和token后，调用ModelArts在线推理服务
  需先在ModelArts训练并部署模型

成本提示:
- Mock推理无需ModelArts服务，节省成本，推荐课程演示使用
- 真实推理需保持ModelArts在线服务运行，按需计费

依赖:
  pip install pymysql requests pyyaml

使用方法:
  python prediction_caller.py           # 执行一次推理（默认Mock模式）
  python prediction_caller.py --loop    # 循环执行(每小时)
"""

import json
import yaml
import argparse
import time
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional

try:
    import pymysql
    pymysql_available = True
except ImportError:
    pymysql_available = False
    print("警告: pymysql未安装，请执行: pip install pymysql")

try:
    import requests
    requests_available = True
except ImportError:
    requests_available = False
    print("警告: requests未安装，请执行: pip install requests")

try:
    from local_ml_predictor import LocalMLPredictor, PANDAS_AVAILABLE
    local_ml_available = PANDAS_AVAILABLE
except ImportError:
    local_ml_available = False
    print("警告: 本地ML模块未可用，请确保安装 pandas numpy")


def load_config(config_path: str = 'config/settings.yaml') -> Optional[Dict]:
    """加载配置文件"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        print(f"配置文件未找到: {config_path}")
        return None


def get_rds_connection(config: Dict) -> Optional[pymysql.Connection]:
    """获取RDS数据库连接"""
    if not pymysql_available:
        print("错误: pymysql未安装")
        return None
    
    try:
        conn = pymysql.connect(
            host=config['rds']['host'],
            port=config['rds']['port'],
            user=config['rds']['user'],
            password=config['rds']['password'],
            database=config['rds']['database'],
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        return conn
    except Exception as e:
        print(f"RDS连接失败: {e}")
        return None


def query_recent_data(conn: pymysql.Connection, hours: int = 1) -> List[Dict]:
    """查询最近N小时的数据"""
    cursor = conn.cursor()
    
    sql = """
    SELECT 
        intersection_id,
        intersection_name,
        SUM(total_flow) as recent_flow,
        AVG(avg_speed) as avg_speed
    FROM realtime_flow_stats
    WHERE window_end >= NOW() - INTERVAL %s HOUR
    GROUP BY intersection_id, intersection_name
    ORDER BY intersection_id
    """
    
    cursor.execute(sql, (hours,))
    results = cursor.fetchall()
    cursor.close()
    
    return results


def call_modelarts_prediction(config: Dict, input_data: List[Dict]) -> List[Dict]:
    """调用ModelArts推理服务"""
    if not requests_available:
        print("错误: requests未安装")
        return []
    
    endpoint = config['modelarts']['endpoint']
    project_id = config['huawei_cloud']['project_id']
    model_id = config['modelarts'].get('model_id', '')
    
    if not model_id:
        print("警告: model_id未配置，返回模拟预测数据")
        return generate_mock_predictions(input_data)
    
    # 构造请求体
    request_body = {
        "data": input_data,
        "prediction_length": 60
    }
    
    # 获取Token (需要IAM认证)
    token = config['huawei_cloud'].get('token')
    if not token:
        print("警告: token未配置，返回模拟预测数据")
        return generate_mock_predictions(input_data)
    
    headers = {
        "Content-Type": "application/json",
        "X-Auth-Token": token
    }
    
    try:
        url = f"{endpoint}/v1/{project_id}/services/{model_id}/inference"
        response = requests.post(url, headers=headers, json=request_body, timeout=30)
        
        if response.status_code == 200:
            return response.json().get('predictions', [])
        else:
            print(f"推理调用失败: {response.status_code}")
            return generate_mock_predictions(input_data)
            
    except Exception as e:
        print(f"推理调用异常: {e}")
        return generate_mock_predictions(input_data)


def generate_mock_predictions(input_data: List[Dict]) -> List[Dict]:
    """生成模拟预测数据(用于测试)"""
    import random
    
    predictions = []
    for data in input_data:
        base_flow = data.get('recent_flow', 50)
        predicted_flow = int(base_flow * random.uniform(0.8, 1.2))
        confidence = random.uniform(0.7, 0.95)
        
        predictions.append({
            'intersection_id': data['intersection_id'],
            'intersection_name': data['intersection_name'],
            'predicted_flow': predicted_flow,
            'confidence': round(confidence, 2),
            'peak_flag': predicted_flow > 100,
            'model_version': 'mock-v1'
        })
    
    return predictions


def call_local_ml_prediction(config: Dict, intersections: List[Dict]) -> List[Dict]:
    """调用本地ML模型进行预测"""
    if not local_ml_available:
        print("警告: 本地ML模块未可用，使用Mock推理")
        return generate_mock_predictions(intersections)
    
    predictor_type = config.get('prediction', {}).get('predictor_type', 'statistical')
    
    predictor = LocalMLPredictor(config, predictor_type=predictor_type)
    
    if not predictor.load_model():
        print("警告: 本地模型未训练，使用Mock推理")
        return generate_mock_predictions(intersections)
    
    predictions = predictor.predict_batch(intersections)
    
    print(f"本地ML推理完成: {len(predictions)} 个路口")
    
    return predictions


def insert_predictions(conn: pymysql.Connection, predictions: List[Dict]):
    """将预测结果写入RDS"""
    cursor = conn.cursor()
    
    sql = """
    INSERT INTO flow_predictions 
    (intersection_id, intersection_name, prediction_time, predicted_flow, confidence, peak_flag, model_version)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    
    prediction_time = datetime.now() + timedelta(hours=1)
    
    for pred in predictions:
        cursor.execute(sql, (
            pred['intersection_id'],
            pred['intersection_name'],
            prediction_time,
            pred.get('predicted_flow'),
            pred.get('confidence', 0.8),
            pred.get('peak_flag', False),
            pred.get('model_version', 'automl-v1')
        ))
    
    conn.commit()
    cursor.close()
    print(f"写入{len(predictions)}条预测结果")


def insert_peak_alerts(conn: pymysql.Connection, predictions: List[Dict], threshold: int = 100):
    """插入预测高峰预警"""
    cursor = conn.cursor()
    
    peak_predictions = [p for p in predictions if p.get('predicted_flow', 0) > threshold]
    
    if not peak_predictions:
        print("无预测高峰预警")
        cursor.close()
        return
    
    sql = """
    INSERT INTO congestion_alerts 
    (intersection_id, intersection_name, alert_type, predicted_flow, alert_time, status)
    VALUES (%s, %s, 'PREDICTED_PEAK', %s, %s, 'ACTIVE')
    """
    
    prediction_time = datetime.now() + timedelta(hours=1)
    
    for pred in peak_predictions:
        cursor.execute(sql, (
            pred['intersection_id'],
            pred['intersection_name'],
            pred.get('predicted_flow'),
            prediction_time
        ))
    
    conn.commit()
    cursor.close()
    print(f"写入{len(peak_predictions)}条高峰预警")


def run_prediction_cycle(config: Dict, mode: str = 'local_ml') -> bool:
    """执行一次完整的预测周期"""
    print(f"\n=== 开始预测周期 [{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] ===")
    print(f"推理模式: {mode}")
    
    conn = get_rds_connection(config)
    if not conn:
        print("RDS连接失败，跳过本轮")
        return False
    
    try:
        print("查询最近1小时数据...")
        recent_data = query_recent_data(conn, hours=1)
        print(f"查询到{len(recent_data)}条数据")
        
        if not recent_data:
            print("无最近数据，跳过本轮")
            return False
        
        intersections = [
            {'intersection_id': d['intersection_id'], 'intersection_name': d['intersection_name']}
            for d in recent_data
        ]
        
        if mode == 'local_ml':
            print("调用本地ML推理...")
            predictions = call_local_ml_prediction(config, intersections)
        elif mode == 'modelarts':
            print("调用ModelArts推理服务...")
            predictions = call_modelarts_prediction(config, recent_data)
        else:
            print("使用Mock推理...")
            predictions = generate_mock_predictions(recent_data)
        
        print(f"获得{len(predictions)}条预测结果")
        
        insert_predictions(conn, predictions)
        
        threshold = config.get('prediction', {}).get('threshold', 100)
        insert_peak_alerts(conn, predictions, threshold)
        
        print("=== 预测周期完成 ===")
        return True
        
    except Exception as e:
        print(f"预测周期执行异常: {e}")
        return False
        
    finally:
        conn.close()


def main():
    """主入口"""
    parser = argparse.ArgumentParser(description='定时推理脚本')
    parser.add_argument('--loop', action='store_true', help='循环执行模式')
    parser.add_argument('--interval', type=int, default=3600, help='循环间隔(秒)')
    parser.add_argument('--config', type=str, default='config/settings.yaml', help='配置文件路径')
    parser.add_argument('--mode', type=str, default='local_ml',
                        choices=['local_ml', 'mock', 'modelarts'],
                        help='推理模式: local_ml(本地ML), mock(模拟), modelarts(云AI)')
    parser.add_argument('--train', action='store_true', help='训练本地ML模型')
    
    args = parser.parse_args()
    
    if not pymysql_available:
        print("\n请先安装依赖:")
        print("pip install pymysql pyyaml")
        sys.exit(1)
    
    config = load_config(args.config)
    if not config:
        print("配置加载失败")
        sys.exit(1)
    
    if args.train and args.mode == 'local_ml':
        print("\n=== 训练本地ML模型 ===")
        predictor_type = config.get('prediction', {}).get('predictor_type', 'statistical')
        predictor = LocalMLPredictor(config, predictor_type=predictor_type)
        predictor.train()
        print("=== 训练完成 ===")
    
    if args.loop:
        print(f"循环执行模式，间隔{args.interval}秒")
        print(f"推理模式: {args.mode}")
        print("按Ctrl+C停止\n")
        
        while True:
            run_prediction_cycle(config, mode=args.mode)
            time.sleep(args.interval)
    else:
        run_prediction_cycle(config, mode=args.mode)


if __name__ == "__main__":
    main()