#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能交通流量预测分析系统 - 本地机器学习预测模块

功能:
- 使用开源ML库进行时间序列预测(无需ModelArts)
- 支持Prophet时间序列预测
- 支持基于历史统计的预测(无需Prophet)
- 模型可训练并持久化保存

优势:
- 无需云AI服务费用
- 真实预测能力展示
- 模型可自定义优化

依赖:
  pip install pandas numpy prophet scikit-learn joblib

使用方法:
  python local_ml_predictor.py --train --csv training_data.csv
  python local_ml_predictor.py --predict
"""

import os
import sys
import json
import pickle
import argparse
import warnings
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

warnings.filterwarnings('ignore')

PANDAS_AVAILABLE = False
PROPHET_AVAILABLE = False
SKLEARN_AVAILABLE = False

try:
    import pandas as pd
    import numpy as np
    PANDAS_AVAILABLE = True
except ImportError:
    print("警告: pandas/numpy未安装，请执行: pip install pandas numpy")

try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    print("警告: Prophet未安装，请执行: pip install prophet")

try:
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.preprocessing import StandardScaler
    import joblib
    SKLEARN_AVAILABLE = True
except ImportError:
    print("警告: scikit-learn未安装，请执行: pip install scikit-learn joblib")

MODEL_DIR = Path(__file__).parent.parent / "models"
MODEL_DIR.mkdir(exist_ok=True)


def load_config(config_path: str) -> Optional[Dict]:
    """加载配置文件"""
    try:
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception:
        return None


def load_training_data(csv_path: str) -> pd.DataFrame:
    """加载训练数据CSV"""
    if not PANDAS_AVAILABLE:
        raise ImportError("pandas未安装")
    
    df = pd.read_csv(csv_path)
    
    required_cols = ['timestamp', 'intersection_id', 'vehicle_count']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"训练数据缺少必要列: {col}")
    
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['hour'] = df['timestamp'].dt.hour
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    
    return df


class StatisticalPredictor:
    """基于统计的预测器 - 无需Prophet"""
    
    def __init__(self):
        self.hourly_patterns: Dict[str, Dict[int, float]] = {}
        self.daily_patterns: Dict[str, Dict[str, float]] = {}
    
    def train(self, df: pd.DataFrame):
        """训练统计模型"""
        for intersection_id in df['intersection_id'].unique():
            inter_df = df[df['intersection_id'] == intersection_id]
            
            hourly_avg = inter_df.groupby('hour')['vehicle_count'].mean().to_dict()
            self.hourly_patterns[intersection_id] = hourly_avg
            
            weekday_avg = inter_df[inter_df['day_of_week'] < 5]['vehicle_count'].mean()
            weekend_avg = inter_df[inter_df['day_of_week'] >= 5]['vehicle_count'].mean()
            self.daily_patterns[intersection_id] = {
                'weekday': weekday_avg if not pd.isna(weekday_avg) else 50.0,
                'weekend': weekend_avg if not pd.isna(weekend_avg) else 50.0
            }
        
        print(f"统计模型训练完成: {len(self.hourly_patterns)} 个路口")
    
    def predict(self, intersection_id: str, target_hour: int, is_weekend: bool) -> float:
        """预测指定路口在指定小时的流量"""
        if intersection_id not in self.hourly_patterns:
            return 50.0
        
        hourly_base = self.hourly_patterns[intersection_id].get(target_hour, 50.0)
        
        if is_weekend and intersection_id in self.daily_patterns:
            weekday_val = self.daily_patterns[intersection_id]['weekday']
            weekend_val = self.daily_patterns[intersection_id]['weekend']
            if weekday_val > 0:
                ratio = weekend_val / weekday_val
                hourly_base *= ratio
        
        return max(hourly_base, 10.0)
    
    def save(self, path: str):
        """保存模型"""
        data = {
            'hourly_patterns': self.hourly_patterns,
            'daily_patterns': self.daily_patterns
        }
        with open(path, 'wb') as f:
            pickle.dump(data, f)
        print(f"统计模型已保存: {path}")
    
    def load(self, path: str):
        """加载模型"""
        with open(path, 'rb') as f:
            data = pickle.load(f)
        self.hourly_patterns = data['hourly_patterns']
        self.daily_patterns = data['daily_patterns']
        print(f"统计模型已加载: {path}")


class ProphetPredictor:
    """Prophet时间序列预测器"""
    
    def __init__(self):
        self.models: Dict[str, Prophet] = {}
    
    def train(self, df: pd.DataFrame):
        """训练Prophet模型"""
        if not PROPHET_AVAILABLE:
            raise ImportError("Prophet未安装")
        
        for intersection_id in df['intersection_id'].unique():
            inter_df = df[df['intersection_id'] == intersection_id].copy()
            
            prophet_df = inter_df[['timestamp', 'vehicle_count']].copy()
            prophet_df.columns = ['ds', 'y']
            
            prophet_df = prophet_df.drop_duplicates(subset='ds').sort_values('ds')
            
            if len(prophet_df) < 10:
                print(f"路口 {intersection_id} 数据不足，跳过")
                continue
            
            model = Prophet(
                daily_seasonality=True,
                weekly_seasonality=True,
                yearly_seasonality=False,
                interval_width=0.80
            )
            
            try:
                model.fit(prophet_df)
                self.models[intersection_id] = model
                print(f"路口 {intersection_id} Prophet模型训练完成")
            except Exception as e:
                print(f"路口 {intersection_id} Prophet训练失败: {e}")
        
        print(f"Prophet模型训练完成: {len(self.models)} 个路口")
    
    def predict(self, intersection_id: str, periods: int = 60) -> Tuple[List, List, List]:
        """预测未来流量"""
        if intersection_id not in self.models:
            raise ValueError(f"路口 {intersection_id} 模型不存在")
        
        model = self.models[intersection_id]
        
        future = model.make_future_dataframe(periods=periods, freq='min')
        forecast = model.predict(future)
        
        future_forecast = forecast.tail(periods)
        timestamps = future_forecast['ds'].tolist()
        predicted_values = future_forecast['yhat'].tolist()
        confidence_lower = future_forecast['yhat_lower'].tolist()
        
        return timestamps, predicted_values, confidence_lower
    
    def save(self, path: str):
        """保存所有模型"""
        for intersection_id, model in self.models.items():
            model_path = Path(path) / f"prophet_{intersection_id}.pkl"
            with open(model_path, 'wb') as f:
                pickle.dump(model, f)
        print(f"Prophet模型已保存: {len(self.models)} 个路口")
    
    def load(self, path: str):
        """加载所有模型"""
        model_files = Path(path).glob("prophet_*.pkl")
        for model_file in model_files:
            intersection_id = model_file.stem.replace("prophet_", "")
            with open(model_file, 'rb') as f:
                self.models[intersection_id] = pickle.load(f)
        print(f"Prophet模型已加载: {len(self.models)} 个路口")


class RandomForestPredictor:
    """Random Forest预测器"""
    
    def __init__(self):
        self.models: Dict[str, RandomForestRegressor] = {}
        self.scalers: Dict[str, StandardScaler] = {}
    
    def train(self, df: pd.DataFrame):
        """训练RF模型"""
        if not SKLEARN_AVAILABLE:
            raise ImportError("scikit-learn未安装")
        
        for intersection_id in df['intersection_id'].unique():
            inter_df = df[df['intersection_id'] == intersection_id].copy()
            
            features = ['hour', 'day_of_week']
            
            X = inter_df[features].values
            y = inter_df['vehicle_count'].values
            
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            
            model = RandomForestRegressor(
                n_estimators=50,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
            model.fit(X_scaled, y)
            
            self.models[intersection_id] = model
            self.scalers[intersection_id] = scaler
            print(f"路口 {intersection_id} RF模型训练完成")
        
        print(f"RF模型训练完成: {len(self.models)} 个路口")
    
    def predict(self, intersection_id: str, target_hour: int, day_of_week: int) -> float:
        """预测"""
        if intersection_id not in self.models:
            return 50.0
        
        features = np.array([[target_hour, day_of_week]])
        scaler = self.scalers[intersection_id]
        model = self.models[intersection_id]
        
        X_scaled = scaler.transform(features)
        predicted = model.predict(X_scaled)[0]
        
        return max(predicted, 10.0)
    
    def save(self, path: str):
        """保存模型"""
        for intersection_id in self.models:
            model_path = Path(path) / f"rf_{intersection_id}.joblib"
            scaler_path = Path(path) / f"scaler_{intersection_id}.joblib"
            joblib.dump(self.models[intersection_id], model_path)
            joblib.dump(self.scalers[intersection_id], scaler_path)
        print(f"RF模型已保存: {len(self.models)} 个路口")
    
    def load(self, path: str):
        """加载模型"""
        model_files = Path(path).glob("rf_*.joblib")
        for model_file in model_files:
            intersection_id = model_file.stem.replace("rf_", "")
            scaler_file = Path(path) / f"scaler_{intersection_id}.joblib"
            
            self.models[intersection_id] = joblib.load(model_file)
            self.scalers[intersection_id] = joblib.load(scaler_file)
        print(f"RF模型已加载: {len(self.models)} 个路口")


class LocalMLPredictor:
    """本地机器学习预测器统一接口"""
    
    def __init__(self, config: Dict = None, predictor_type: str = 'statistical'):
        """初始化"""
        self.config = config
        self.predictor_type = predictor_type
        self.predictor = None
        self.trained = False
        
        if predictor_type == 'prophet' and PROPHET_AVAILABLE:
            self.predictor = ProphetPredictor()
        elif predictor_type == 'random_forest' and SKLEARN_AVAILABLE:
            self.predictor = RandomForestPredictor()
        else:
            self.predictor = StatisticalPredictor()
            self.predictor_type = 'statistical'
        
        print(f"使用预测器类型: {self.predictor_type}")
    
    def train(self, csv_path: str = None):
        """训练模型"""
        if csv_path is None:
            default_path = Path(__file__).parent.parent / "data" / "training_data_100k.csv"
            if default_path.exists():
                csv_path = str(default_path)
            else:
                print(f"默认训练数据不存在: {default_path}")
                print("请先运行: python scripts/traffic_simulator.py --history 168 --csv training_data.csv")
                return False
        
        if not os.path.exists(csv_path):
            print(f"训练数据不存在: {csv_path}")
            return False
        
        df = load_training_data(csv_path)
        print(f"加载训练数据: {len(df)} 条记录")
        
        self.predictor.train(df)
        self.trained = True
        
        self.predictor.save(str(MODEL_DIR))
        
        return True
    
    def load_model(self) -> bool:
        """加载已训练模型"""
        if self.predictor_type == 'prophet':
            prophet_files = list(MODEL_DIR.glob("prophet_*.pkl"))
            if prophet_files:
                self.predictor.load(str(MODEL_DIR))
                self.trained = True
                return True
        elif self.predictor_type == 'random_forest':
            rf_files = list(MODEL_DIR.glob("rf_*.joblib"))
            if rf_files:
                self.predictor.load(str(MODEL_DIR))
                self.trained = True
                return True
        else:
            stat_file = MODEL_DIR / "statistical_model.pkl"
            if stat_file.exists():
                self.predictor.load(str(stat_file))
                self.trained = True
                return True
        
        print("未找到已训练模型，需要先训练")
        return False
    
    def predict_batch(self, intersections: List[Dict], prediction_time: datetime = None) -> List[Dict]:
        """为所有路口执行预测"""
        if not self.trained:
            if not self.load_model():
                print("模型未训练，无法预测")
                return []
        
        if prediction_time is None:
            prediction_time = datetime.now() + timedelta(hours=1)
        
        predictions = []
        
        for inter in intersections:
            intersection_id = inter['intersection_id']
            intersection_name = inter['intersection_name']
            
            try:
                if self.predictor_type == 'prophet':
                    timestamps, values, _ = self.predictor.predict(intersection_id, periods=60)
                    predicted_flow = int(np.mean(values[-60:]))
                    confidence = 0.85
                elif self.predictor_type == 'random_forest':
                    predicted_flow = int(self.predictor.predict(
                        intersection_id,
                        prediction_time.hour,
                        prediction_time.weekday()
                    ))
                    confidence = 0.80
                else:
                    predicted_flow = int(self.predictor.predict(
                        intersection_id,
                        prediction_time.hour,
                        prediction_time.weekday() >= 5
                    ))
                    confidence = 0.75
                
                predictions.append({
                    'intersection_id': intersection_id,
                    'intersection_name': intersection_name,
                    'predicted_flow': predicted_flow,
                    'confidence': round(confidence, 2),
                    'peak_flag': predicted_flow > 100,
                    'model_version': f'local-{self.predictor_type}-v1',
                    'prediction_time': prediction_time.strftime("%Y-%m-%dT%H:%M:%S")
                })
                
            except Exception as e:
                print(f"路口 {intersection_id} 预测失败: {e}")
                predictions.append({
                    'intersection_id': intersection_id,
                    'intersection_name': intersection_name,
                    'predicted_flow': 50,
                    'confidence': 0.5,
                    'peak_flag': False,
                    'model_version': f'local-{self.predictor_type}-fallback',
                    'prediction_time': prediction_time.strftime("%Y-%m-%dT%H:%M:%S")
                })
        
        return predictions
    
    def get_model_info(self) -> Dict:
        """获取模型信息"""
        return {
            'predictor_type': self.predictor_type,
            'trained': self.trained,
            'model_path': str(MODEL_DIR),
            'prophet_available': PROPHET_AVAILABLE,
            'sklearn_available': SKLEARN_AVAILABLE
        }


def main():
    """主入口"""
    parser = argparse.ArgumentParser(description='本地机器学习预测模块')
    parser.add_argument('--train', action='store_true', help='训练模型')
    parser.add_argument('--predict', action='store_true', help='执行预测')
    parser.add_argument('--csv', type=str, help='训练数据CSV路径')
    parser.add_argument('--type', type=str, default='statistical',
                        choices=['prophet', 'random_forest', 'statistical'],
                        help='预测器类型')
    parser.add_argument('--config', type=str, default='config/settings.yaml',
                        help='配置文件路径')
    
    args = parser.parse_args()
    
    if not PANDAS_AVAILABLE:
        print("\n请先安装依赖:")
        print("pip install pandas numpy")
        if args.type == 'prophet':
            print("pip install prophet")
        if args.type == 'random_forest':
            print("pip install scikit-learn joblib")
        sys.exit(1)
    
    config = load_config(args.config)
    
    predictor = LocalMLPredictor(config, predictor_type=args.type)
    
    if args.train:
        print("\n=== 开始训练本地ML模型 ===")
        predictor.train(args.csv)
        print("=== 训练完成 ===")
    
    if args.predict:
        print("\n=== 开始执行预测 ===")
        
        if config and 'intersections' in config:
            intersections = config['intersections']
        else:
            intersections = [
                {'intersection_id': 'INT001', 'intersection_name': '人民路口'},
                {'intersection_id': 'INT002', 'intersection_name': '中山路口'},
                {'intersection_id': 'INT003', 'intersection_name': '解放路口'},
            ]
        
        predictions = predictor.predict_batch(intersections)
        
        print(f"\n预测结果 ({len(predictions)} 个路口):")
        for pred in predictions:
            print(f"  {pred['intersection_name']}: {pred['predicted_flow']} 辆/小时 "
                  f"(置信度: {pred['confidence']}, 高峰: {pred['peak_flag']})")
        
        print("\nJSON格式:")
        print(json.dumps(predictions, ensure_ascii=False, indent=2))
        print("\n=== 预测完成 ===")


if __name__ == "__main__":
    main()