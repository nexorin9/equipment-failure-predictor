"""
数据清洗模块单元测试
"""

import pytest
import pandas as pd
import numpy as np

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data.cleaner import (
    standardize_columns, parse_dates, fill_missing,
    flag_outliers, add_derived_fields, clean_all
)


class TestStandardizeColumns:
    """测试列名标准化"""

    def test_standardize_basic(self):
        df = pd.DataFrame({
            '设备名': ['MRI-1'],
            '编号': ['EQ001'],
            '故障时间': ['2024-01-01'],
        })
        result = standardize_columns(df)
        assert '设备名称' in result.columns
        assert '设备编号' in result.columns
        assert '故障时间' in result.columns

    def test_standardize_already_standard(self):
        df = pd.DataFrame({
            '设备名称': ['MRI-1'],
            '设备编号': ['EQ001'],
            '故障时间': ['2024-01-01'],
        })
        result = standardize_columns(df)
        assert '设备名称' in result.columns

    def test_missing_required_columns(self):
        df = pd.DataFrame({
            '设备名': ['MRI-1'],
        })
        with pytest.raises(ValueError) as exc:
            standardize_columns(df)
        assert '必需列缺失' in str(exc.value)


class TestParseDates:
    """测试日期解析"""

    def test_parse_dates_basic(self):
        df = pd.DataFrame({
            '设备名称': ['MRI-1'],
            '设备编号': ['EQ001'],
            '故障时间': ['2024-01-15 10:00:00'],
        })
        result = parse_dates(df)
        assert 'parse_time' in result.columns
        assert result['parse_time'].iloc[0] is not None

    def test_parse_dates_multiple_formats(self):
        df = pd.DataFrame({
            '设备名称': ['MRI-1', 'CT-1'],
            '设备编号': ['EQ001', 'EQ002'],
            '故障时间': ['2024-01-15', '2024/02/20'],
        })
        result = parse_dates(df)
        assert result['parse_time'].notna().sum() == 2

    def test_parse_dates_invalid(self):
        df = pd.DataFrame({
            '设备名称': ['MRI-1'],
            '设备编号': ['EQ001'],
            '故障时间': ['invalid date'],
        })
        result = parse_dates(df)
        assert result['parse_time'].iloc[0] is None


class TestFillMissing:
    """测试缺失值填充"""

    def test_fill_missing_basic(self):
        df = pd.DataFrame({
            '设备名称': ['MRI-1', 'CT-1'],
            '设备编号': ['EQ001', 'EQ002'],
            '故障时间': ['2024-01-01', '2024-01-02'],
            '使用时长小时': [100, np.nan],
            '设备类型': ['MRI', 'CT'],
        })
        result = fill_missing(df)
        # CT 的使用时长应该被填充（同类设备均值或全局中位数）
        assert result['使用时长小时'].notna().all()


class TestFlagOutliers:
    """测试异常值标记"""

    def test_flag_outliers_iqr(self):
        df = pd.DataFrame({
            '设备名称': ['MRI-1'] * 10,
            '设备编号': ['EQ001'] * 10,
            '故障时间': ['2024-01-01'] * 10,
            '维修时长小时': [1, 2, 3, 4, 5, 6, 7, 8, 9, 100],  # 100 是异常值
        })
        result = flag_outliers(df, '维修时长小时', method='iqr')
        assert 'is_outlier' in result.columns
        assert result['is_outlier'].iloc[-1] == True


class TestAddDerivedFields:
    """测试派生字段"""

    def test_add_derived_fields(self):
        df = pd.DataFrame({
            '设备编号': ['EQ001', 'EQ001', 'EQ002'],
            '设备名称': ['MRI-1', 'MRI-1', 'CT-1'],
            '故障时间': ['2024-01-01', '2024-02-01', '2024-01-15'],
        })
        df = standardize_columns(df)
        df = parse_dates(df)
        result = add_derived_fields(df)

        assert '_interval_days' in result.columns
        assert '_days_since_last' in result.columns
        assert '_cumulative_failures' in result.columns


class TestCleanAll:
    """测试完整清洗流程"""

    def test_clean_all_pipeline(self, sample_df):
        result = clean_all(sample_df)

        # 验证标准化列存在
        assert '设备名称' in result.columns
        assert '设备编号' in result.columns
        assert '故障时间' in result.columns

        # 验证派生字段
        assert '_interval_days' in result.columns
        assert '_days_since_last' in result.columns
        assert '_cumulative_failures' in result.columns