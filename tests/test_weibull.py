"""
Weibull 拟合引擎单元测试
"""

import pytest
import numpy as np

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engine.weibull import (
    fit_weibull, compute_failure_rate, get_median_failure_time,
    predict_next_failure, per_device_fit, fallback_exponential
)


class TestFitWeibull:
    """测试 Weibull 拟合"""

    def test_fit_weibull_basic(self):
        intervals = np.array([30, 45, 60, 30, 45, 50, 55])
        result = fit_weibull(intervals)

        assert 'shape' in result
        assert 'scale' in result
        assert 'distribution' in result
        assert result['distribution'] == 'weibull'

    def test_fit_weibull_small_sample(self):
        intervals = np.array([30, 45])
        result = fit_weibull(intervals)

        # 2个样本足够拟合 Weibull，分布应为 weibull
        assert result['distribution'] == 'weibull'
        assert 'scale' in result

    def test_fit_weibull_insufficient_data(self):
        intervals = np.array([30])
        with pytest.raises(ValueError) as exc:
            fit_weibull(intervals)
        assert '间隔数据不足' in str(exc.value)


class TestComputeFailureRate:
    """测试故障率计算"""

    def test_compute_failure_rate_weibull(self):
        params = {'shape': 2.0, 'scale': 50, 'distribution': 'weibull'}
        rate = compute_failure_rate(params, 30)
        assert rate >= 0

    def test_compute_failure_rate_exponential(self):
        params = {'shape': 1.0, 'scale': 50, 'distribution': 'exponential'}
        rate = compute_failure_rate(params, 30)
        assert rate > 0

    def test_compute_failure_rate_zero_time(self):
        params = {'shape': 2.0, 'scale': 50, 'distribution': 'weibull'}
        rate = compute_failure_rate(params, 0)
        assert rate == 0


class TestGetMedianFailureTime:
    """测试中位故障时间"""

    def test_median_failure_time_weibull(self):
        params = {'shape': 2.0, 'scale': 50, 'distribution': 'weibull'}
        median = get_median_failure_time(params)
        assert median > 0

    def test_median_failure_time_exponential(self):
        params = {'scale': 50, 'distribution': 'exponential'}
        median = get_median_failure_time(params)
        assert median > 0


class TestPredictNextFailure:
    """测试下次故障预测"""

    def test_predict_next_failure(self):
        params = {'shape': 2.0, 'scale': 50, 'distribution': 'weibull'}
        result = predict_next_failure(30, params)

        assert 'next_failure_time_days' in result
        assert 'remaining_days' in result
        assert 'failure_rate' in result


class TestPerDeviceFit:
    """测试按设备拟合"""

    def test_per_device_fit_mock(self):
        import pandas as pd

        df = pd.DataFrame({
            '设备编号': ['EQ001', 'EQ001', 'EQ001'],
            '设备类型': ['MRI', 'MRI', 'MRI'],
            '_interval_days': [30, 45, 60],
            '故障时间': ['2024-01-01', '2024-02-01', '2024-03-01'],
        })

        result = per_device_fit(df)
        assert 'EQ001' in result
        assert 'shape' in result['EQ001']
        assert 'scale' in result['EQ001']


class TestFallbackExponential:
    """测试指数分布回退"""

    def test_fallback_exponential(self):
        intervals = np.array([30, 45, 60])
        result = fallback_exponential(intervals)

        assert result['distribution'] == 'exponential'
        assert result['scale'] > 0