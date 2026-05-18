"""
数据加载器单元测试
"""

import pytest
import os
import tempfile
import pandas as pd
from pathlib import Path

# 加载模块
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.data.loader import (
    detect_format, load_csv, load_excel, load_json,
    load_data, load_all, validate_required_columns,
    COLUMN_MAPPING
)
from src.data.cleaner import standardize_columns


class TestDetectFormat:
    """测试格式检测"""

    def test_csv_format(self):
        assert detect_format('test.csv') == 'csv'
        assert detect_format('test.txt') == 'csv'

    def test_excel_format(self):
        assert detect_format('test.xlsx') == 'excel'
        assert detect_format('test.xls') == 'excel'

    def test_json_format(self):
        assert detect_format('test.json') == 'json'

    def test_unsupported_format(self):
        with pytest.raises(ValueError) as exc:
            detect_format('test.xyz')
        assert '不支持' in str(exc.value)


class TestLoadCSV:
    """测试 CSV 加载"""

    def test_load_csv_basic(self, tmp_path):
        # 创建临时 CSV 文件
        csv_file = tmp_path / 'test.csv'
        df = pd.DataFrame({'设备编号': ['EQ001', 'EQ002'], '设备名称': ['MRI-1', 'CT-1']})
        df.to_csv(csv_file, index=False)

        result = load_csv(str(csv_file))
        assert len(result) == 2
        assert '设备编号' in result.columns

    def test_load_nonexistent_file(self):
        with pytest.raises(FileNotFoundError):
            load_csv('nonexistent_file.csv')


class TestLoadData:
    """测试通用加载接口"""

    def test_load_data_auto_detect(self, tmp_path):
        csv_file = tmp_path / 'test.csv'
        df = pd.DataFrame({'设备编号': ['EQ001'], '设备名称': ['MRI-1']})
        df.to_csv(csv_file, index=False)

        result = load_data(str(csv_file))
        assert len(result) == 1


class TestLoadAll:
    """测试目录批量加载"""

    def test_load_all_directory(self, tmp_path):
        # 创建多个 CSV 文件
        df1 = pd.DataFrame({'设备编号': ['EQ001'], '设备名称': ['MRI-1'], '故障时间': ['2024-01-01']})
        df2 = pd.DataFrame({'设备编号': ['EQ002'], '设备名称': ['CT-1'], '故障时间': ['2024-01-02']})

        df1.to_csv(tmp_path / 'file1.csv', index=False)
        df2.to_csv(tmp_path / 'file2.csv', index=False)

        result = load_all(str(tmp_path))
        assert len(result) == 2

    def test_load_all_nonexistent_dir(self):
        with pytest.raises(NotADirectoryError):
            load_all('nonexistent_directory')


class TestColumnStandardization:
    """测试列名标准化"""

    def test_standardize_columns(self):
        df = pd.DataFrame({
            '设备名': ['MRI-1'],
            '编号': ['EQ001'],
            'fault_time': ['2024-01-01'],
        })

        result = standardize_columns(df)
        assert '设备名称' in result.columns
        assert '设备编号' in result.columns
        assert '故障时间' in result.columns

    def test_validate_required_columns(self):
        df = pd.DataFrame({
            '设备名称': ['MRI-1'],
            '设备编号': ['EQ001'],
            '故障时间': ['2024-01-01'],
        })
        # 不应抛出异常
        validate_required_columns(df)

    def test_validate_missing_required(self):
        df = pd.DataFrame({
            '设备名称': ['MRI-1'],
        })
        with pytest.raises(ValueError) as exc:
            validate_required_columns(df)
        assert '必需列缺失' in str(exc.value)