"""
预警引擎单元测试
"""

import pytest
import numpy as np
import pandas as pd

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engine.alert import (
    compute_baseline_threshold, is_alert, get_alert_level,
    generate_alerts, build_alert_config, generate_report
)


class TestComputeBaselineThreshold:
    """测试阈值计算"""

    def test_compute_threshold_percentile(self):
        scores = np.array([10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
        threshold = compute_baseline_threshold(scores, method='percentile', level=90)
        assert threshold >= 80

    def test_compute_threshold_small_sample(self):
        scores = np.array([10, 20])
        threshold = compute_baseline_threshold(scores)
        assert threshold == 50.0  # 默认阈值


class TestIsAlert:
    """测试预警判断"""

    def test_is_alert_above(self):
        assert is_alert(75, 50) == True

    def test_is_alert_below(self):
        assert is_alert(30, 50) == False


class TestGetAlertLevel:
    """测试预警级别"""

    def test_get_alert_level_red(self):
        assert get_alert_level(80) == 'red'

    def test_get_alert_level_orange(self):
        assert get_alert_level(55) == 'orange'

    def test_get_alert_level_yellow(self):
        assert get_alert_level(30) == 'yellow'


class TestGenerateAlerts:
    """测试预警生成"""

    def test_generate_alerts_basic(self):
        df = pd.DataFrame({
            '设备编号': ['EQ001', 'EQ002'],
            '设备名称': ['MRI-1', 'CT-1'],
            '科室': ['放射科', '急诊科'],
            '风险分': [85, 45],
            '_trend_risk': [80, 40],
            '_usage_risk': [70, 30],
            '_recency_risk': [90, 50],
            '_frequency_risk': [60, 20],
        })

        alerts = generate_alerts(df, threshold=50, top_n=10)
        assert len(alerts) >= 1
        assert alerts[0].score >= 50


class TestBuildAlertConfig:
    """测试预警配置"""

    def test_build_alert_config_default(self):
        config = build_alert_config()
        assert 'high_risk_threshold' in config
        assert 'medium_risk_threshold' in config


class TestGenerateReport:
    """测试报告生成"""

    def test_generate_report_basic(self):
        df = pd.DataFrame({
            '设备编号': ['EQ001', 'EQ002', 'EQ003'],
            '设备名称': ['MRI-1', 'CT-1', 'X光机-1'],
            '设备类型': ['MRI', 'CT', 'X光机'],
            '科室': ['放射科', '急诊科', '放射科'],
            '故障时间': ['2024-01-01', '2024-01-15', '2024-02-01'],
            '使用时长小时': [1500, 800, 600],
            '_interval_days': [30, 45, 60],
            '_days_since_last': [30, 60, 90],
            '_cumulative_failures': [2, 1, 3],
            '_trend_risk': [60, 40, 80],
            '_usage_risk': [70, 30, 50],
            '_recency_risk': [50, 60, 70],
            '_frequency_risk': [40, 20, 80],
            '风险分': [75, 45, 80],
            '风险等级': ['高', '中', '高'],
            'parse_time': ['2024-01-01', '2024-01-15', '2024-02-01'],
        })

        config = {'high_risk_threshold': 70, 'medium_risk_threshold': 40, 'alert_threshold_percentile': 90}
        report = generate_report(df, config, top_n=20)

        assert 'alerts' in report.__dict__
        assert 'threshold' in report.__dict__
        assert 'stats' in report.__dict__