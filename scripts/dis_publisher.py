#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能交通流量预测分析系统 - DIS数据写入器

功能:
- 将模拟的交通流量数据写入华为云DIS数据流
- 支持持续推送模式(每秒推送)
- 支持批量推送模式

依赖:
  pip install huaweicloudsdkdis

使用方法:
  python dis_publisher.py              # 持续推送模式(每秒)
  python dis_publisher.py --batch 50   # 批量推送50条后停止
  python dis_publisher.py --interval 2 # 每2秒推送一次
"""

import json
import time
import yaml
import argparse
import signal
import sys
from datetime import datetime
from typing import Dict, List, Optional

# 华为云SDK导入
try:
    from huaweicloudsdkdis.v2 import DisClient, PutRecordsRequest, PutRecordsEntry
    from huaweicloudsdkcore.auth.credentials import BasicCredentials
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False
    print("警告: 华为云SDK未安装，请执行: pip install huaweicloudsdkdis")

from traffic_simulator import (
    load_config,
    get_intersection_config,
    generate_single_record,
    generate_all_intersections_data,
    generate_batch_data
)


class DISPublisher:
    """DIS数据流写入器"""
    
    def __init__(self, config_path: str = 'config/settings.yaml'):
        """初始化"""
        self.config = load_config(config_path)
        self.client = None
        self.stream_name = None
        self.running = True
        
        # 注册信号处理(Ctrl+C停止)
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """信号处理"""
        print(f"\n收到停止信号，正在终止...")
        self.running = False
    
    def create_client(self) -> bool:
        """创建DIS客户端"""
        if not SDK_AVAILABLE:
            print("错误: SDK未安装，无法创建客户端")
            return False
        
        if not self.config:
            print("错误: 配置文件未找到或无效")
            return False
        
        try:
            ak = self.config['huawei_cloud'].get('ak')
            sk = self.config['huawei_cloud'].get('sk')
            project_id = self.config['huawei_cloud'].get('project_id')
            region = self.config['huawei_cloud'].get('region', 'cn-north-4')
            
            if not all([ak, sk, project_id]):
                print("错误: 配置中缺少AK/SK/ProjectID")
                return False
            
            credentials = BasicCredentials(ak, sk, project_id)
            
            self.client = DisClient.new_builder() \
                .with_credentials(credentials) \
                .with_endpoint(f"dis.{region}.myhuaweicloud.com") \
                .build()
            
            self.stream_name = self.config['dis'].get('stream_name', 'traffic-flow-stream')
            print(f"DIS客户端创建成功")
            print(f"Stream名称: {self.stream_name}")
            return True
            
        except Exception as e:
            print(f"创建DIS客户端失败: {e}")
            return False
    
    def put_single_record(self, record: Dict) -> bool:
        """写入单条记录"""
        if not self.client:
            return False
        
        try:
            entry = PutRecordsEntry(
                data=json.dumps(record, ensure_ascii=False),
                partition_key=record['intersection_id']
            )
            
            request = PutRecordsRequest(
                stream_name=self.stream_name,
                records=[entry]
            )
            
            response = self.client.put_records(request)
            return True
            
        except Exception as e:
            print(f"写入失败: {e}")
            return False
    
    def put_batch_records(self, records: List[Dict]) -> bool:
        """批量写入记录"""
        if not self.client:
            return False
        
        try:
            entries = [
                PutRecordsEntry(
                    data=json.dumps(record, ensure_ascii=False),
                    partition_key=record['intersection_id']
                )
                for record in records
            ]
            
            request = PutRecordsRequest(
                stream_name=self.stream_name,
                records=entries
            )
            
            response = self.client.put_records(request)
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 写入{len(records)}条到DIS Stream")
            return True
            
        except Exception as e:
            print(f"批量写入失败: {e}")
            return False
    
    def continuous_publish(self, interval: int = 1):
        """持续推送模式"""
        print(f"\n=== 开始持续推送 ===")
        print(f"推送间隔: {interval}秒")
        print(f"按Ctrl+C停止\n")
        
        count = 0
        start_time = datetime.now()
        
        while self.running:
            # 为所有路口生成数据
            records = generate_all_intersections_data()
            
            # 推送到DIS
            if self.put_batch_records(records):
                count += len(records)
            
            # 每100次显示统计
            if count % 1000 == 0:
                elapsed = (datetime.now() - start_time).total_seconds()
                rate = count / elapsed if elapsed > 0 else 0
                print(f"累计推送: {count}条, 平均速率: {rate:.1f}条/秒")
            
            time.sleep(interval)
        
        # 显示最终统计
        elapsed = (datetime.now() - start_time).total_seconds()
        print(f"\n=== 推送结束 ===")
        print(f"总计推送: {count}条")
        print(f"运行时间: {elapsed:.1f}秒")
        print(f"平均速率: {count/elapsed:.1f}条/秒")
    
    def batch_publish(self, batch_size: int = 100):
        """批量推送模式"""
        print(f"批量生成{batch_size}条数据...")
        records = generate_batch_data(batch_size)
        
        if self.put_batch_records(records):
            print(f"批量推送完成: {batch_size}条")


def main():
    """主入口"""
    parser = argparse.ArgumentParser(description='DIS数据写入器')
    parser.add_argument('--batch', type=int, help='批量推送数量(推送后停止)')
    parser.add_argument('--interval', type=int, default=1, help='持续推送间隔(秒)')
    parser.add_argument('--config', type=str, default='config/settings.yaml', help='配置文件路径')
    
    args = parser.parse_args()
    
    if not SDK_AVAILABLE:
        print("\n请先安装华为云SDK:")
        print("pip install huaweicloudsdkdis")
        sys.exit(1)
    
    publisher = DISPublisher(args.config)
    
    # 创建客户端
    if not publisher.create_client():
        print("\n请检查配置文件中的华为云凭证:")
        print("- AK (Access Key)")
        print("- SK (Secret Key)")
        print("- Project ID")
        sys.exit(1)
    
    # 执行推送
    if args.batch:
        publisher.batch_publish(args.batch)
    else:
        publisher.continuous_publish(args.interval)


if __name__ == "__main__":
    main()