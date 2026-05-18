"""
风险评分器单元测试
"""

import pytest
import numpy as np
import pandas as pd

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engine.risk_scorer import (
    compute_interval_trend, compute_usage_risk, compute_recency_risk,
    compute_frequency_risk, composite_risk_score, per_device_score,
    score_all_devices, get_risk_level
)


class TestComputeIntervalTrend:
    """测试故障间隔趋势计算"""

    def test_compute_interval_trend_normal(self):
        df = pd.DataFrame({
            '_interval_days': [60, 60, 60, 60, 60],
        })
        trend = compute_interval_trend(df)
        assert 0.8 <= trend <= 1.2  # 应该在1附近

    def test_compute_interval_trend_shortening(self):
        # 数据从旧到新排列：间隔越来越短 [30, 40, 50, 60, 70]
        df = pd.DataFrame({
            '_interval_days': [30, 40, 50, 60, 70],
        })
        trend = compute_interval_trend(df)
        assert trend > 1  # 越来越短


class TestComputeUsageRisk:
    """测试使用风险计算"""

    def test_compute_usage_risk_normal(self):
        risk = compute_usage_risk(500)
        assert risk >= 0

    def test_compute_usage_risk_high(self):
        risk = compute_usage_risk(2500)
        assert risk >= 70

    def test_compute_usage_risk_zero(self):
        risk = compute_usage_risk(0)
        assert risk == 0


class TestComputeRecencyRisk:
    """测试上次维修距今风险"""

    def test_compute_recency_risk_no_params(self):
        risk = compute_recency_risk(30)
        assert risk >= 0

    def test_compute_recency_risk_with_params(self):
        params = {'shape': 2.0, 'scale': 50}
        risk = compute_recency_risk(60, params)
        assert risk >= 0


class TestComputeFrequencyRisk:
    """测试故障频次风险"""

    def test_compute_frequency_risk_low(self):
        risk = compute_frequency_risk(1)
        assert risk <= 30  # 边界情况

    def test_compute_frequency_risk_high(self):
        risk = compute_frequency_risk(10)
        assert risk >= 80


class TestCompositeRiskScore:
    """测试综合评分"""

    def test_composite_risk_score(self):
        score = composite_risk_score(50, 50, 50, 50)
        assert 0 <= score <= 100

    def test_composite_risk_score_all_zero(self):
        score = composite_risk_score(0, 0, 0, 0)
        assert score == 0

    def test_composite_risk_score_all_max(self):
        score = composite_risk_score(100, 100, 100, 100)
        assert score == 100


class TestGetRiskLevel:
    """测试风险等级"""

    def test_get_risk_level_high(self):
        assert get_risk_level(75) == '高'

    def test_get_risk_level_medium(self):
        assert get_risk_level(55) == '中'

    def test_get_risk_level_low(self):
        assert get_risk_level(30) == '低'


class TestScoreAllDevices:
    """测试批量评分"""

    def test_score_all_devices_basic(self):
        df = pd.DataFrame({
            '设备编号': ['EQ001', 'EQ001', 'EQ002'],
            '设备名称': ['MRI-1', 'MRI-1', 'CT-1'],
            '设备类型': ['MRI', 'MRI', 'CT'],
            '科室': ['放射科', '放射科', '急诊科'],
            '故障时间': ['2024-01-01', '2024-02-01', '2024-01-15'],
            '使用时长小时': [1000, 1100, 800],
            '_interval_days': [30, 45, 60],
            '_days_since_last': [30, 15, 45],
            '_cumulative_failures': [1, 2, 1],
            '_trend_risk': [40, 50, 30],
            '_usage_risk': [50, 60, 40],
            '_recency_risk': [30, 40, 50],
            '_frequency_risk': [20, 30, 10],
            'parse_time': ['2024-01-01', '2024-02-01', '2024-01-15'],
        })

        params_dict = {
            'EQ001': {'shape': 2.0, 'scale': 50},
            'EQ002': {'shape': 1.5, 'scale': 60},
        }

        result = score_all_devices(df, params_dict)
        assert '风险分' in result.columns
        assert '风险等级' in result.columns