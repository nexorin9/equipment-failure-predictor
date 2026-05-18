"""
共享测试 fixture
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


@pytest.fixture
def sample_df():
    """样例 DataFrame 用于测试"""
    return pd.DataFrame({
        '设备编号': ['EQ001', 'EQ001', 'EQ002', 'EQ002'],
        '设备名称': ['MRI-1', 'MRI-1', 'CT-1', 'CT-1'],
        '设备类型': ['MRI', 'MRI', 'CT', 'CT'],
        '科室': ['放射科', '放射科', '急诊科', '急诊科'],
        '故障时间': [
            '2024-01-15 10:00:00',
            '2024-02-20 14:00:00',
            '2024-01-10 09:00:00',
            '2024-02-05 16:00:00',
        ],
        '故障类型描述': ['电路故障', '机械故障', '软件故障', '传感器故障'],
        '维修方式': ['现场维修', '返厂维修', '更换部件', '软件升级'],
        '维修时长小时': [4, 8, 6, 12],
        '使用时长小时': [1500, 1600, 800, 900],
        '维修工程师': ['张工', '李工', '王工', '刘工'],
        '备注': ['', '急需', '', '配件已到'],
    })


@pytest.fixture
def sample_intervals():
    """故障间隔数组"""
    return np.array([30, 45, 60, 30, 45])