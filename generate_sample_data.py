"""
生成模拟样例数据
30台设备 × 12个月历史故障记录
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# 设置随机种子以便复现
np.random.seed(42)
random.seed(42)

# 设备台账
DEVICE_TYPES = ['MRI', 'CT', 'X光机', '超声', '监护仪', '输液泵', '呼吸机', '麻醉机']
DEPARTMENTS = ['放射科', '急诊科', 'ICU', '手术室', '内科', '外科', '儿科', '妇产科']

EQUIPMENT_BASELINE = []
device_id = 1
for dtype in DEVICE_TYPES:
    for i in range(3):  # 每种类型3台
        # 采购日期随机（2-5年前）
        years_ago = random.randint(2, 5)
        purchase_date = datetime.now() - timedelta(days=years_ago * 365)
        # 设计寿命（年）
        lifespan = random.choice([5, 7, 8, 10])
        # 额定使用小时/天
        daily_hours = random.choice([8, 10, 12, 16])

        EQUIPMENT_BASELINE.append({
            '设备编号': f'EQ{device_id:03d}',
            '设备名称': f'{dtype}-{i+1}',
            '设备类型': dtype,
            '采购日期': purchase_date.strftime('%Y-%m-%d'),
            '保修期月': random.choice([12, 24, 36]),
            '设计寿命年': lifespan,
            '科室': random.choice(DEPARTMENTS),
            '额定使用小时每天': daily_hours,
        })
        device_id += 1

baseline_df = pd.DataFrame(EQUIPMENT_BASELINE)

# 生成维修工单
maintenance_records = []
FAULT_TYPES = ['电路故障', '机械故障', '软件故障', '传感器故障', '显示屏故障', '制冷故障', '其他']
REPAIR_METHODS = ['现场维修', '返厂维修', '更换部件', '软件升级', '预防性维护']
ENGINEERS = ['张工', '李工', '王工', '刘工', '陈工', '赵工']

for _, equip in baseline_df.iterrows():
    # 每台设备每月1-3条工单
    months = 12
    for month in range(months):
        num_records = random.randint(1, 3)
        for _ in range(num_records):
            # 故障时间：每个月随机一天
            days_ago = (months - month) * 30 + random.randint(1, 28)
            fault_date = datetime.now() - timedelta(days=days_ago)

            # 使用小时数（基于额定和实际）
            usage_hours = random.randint(
                int(equip['额定使用小时每天'] * 20),
                int(equip['额定使用小时每天'] * 30)
            )

            # 维修时长（小时）
            repair_hours = random.choice([2, 4, 6, 8, 12, 24, 48])

            maintenance_records.append({
                '设备编号': equip['设备编号'],
                '设备名称': equip['设备名称'],
                '设备类型': equip['设备类型'],
                '科室': equip['科室'],
                '故障时间': fault_date.strftime('%Y-%m-%d %H:%M:%S'),
                '故障类型描述': random.choice(FAULT_TYPES),
                '维修方式': random.choice(REPAIR_METHODS),
                '维修时长小时': repair_hours,
                '使用小时数': usage_hours,
                '维修工程师': random.choice(ENGINEERS),
                '备注': random.choice(['', '急需', '配件已到', '等待配件', '已修复']),
            })

maintenance_df = pd.DataFrame(maintenance_records)
# 打乱顺序
maintenance_df = maintenance_df.sample(frac=1).sort_values('故障时间').reset_index(drop=True)

# 生成使用小时月报
usage_records = []
for _, equip in baseline_df.iterrows():
    for month in range(12):
        # 使用小时：基于额定，稍有变化
        base_usage = equip['额定使用小时每天'] * 30
        actual_usage = int(base_usage * random.uniform(0.7, 1.3))
        usage_records.append({
            '设备编号': equip['设备编号'],
            '月份': f'2024-{month+1:02d}',
            '实际使用小时数': actual_usage,
        })

usage_df = pd.DataFrame(usage_records)

import os

# 输出目录
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLE_DIR = os.path.join(OUTPUT_DIR, 'data', 'sample')

# 保存
maintenance_df.to_csv(os.path.join(SAMPLE_DIR, 'maintenance_orders.csv'), index=False, encoding='utf-8-sig')
baseline_df.to_csv(os.path.join(SAMPLE_DIR, 'equipment_baseline.csv'), index=False, encoding='utf-8-sig')
usage_df.to_csv(os.path.join(SAMPLE_DIR, 'usage_hours.csv'), index=False, encoding='utf-8-sig')

print(f"生成样例数据完成:")
print(f"  维修工单: {len(maintenance_df)} 条 ({len(baseline_df)} 台设备 × 12月)")
print(f"  设备台账: {len(baseline_df)} 台")
print(f"  使用小时: {len(usage_df)} 条")
print(f"\n设备类型分布:")
print(baseline_df['设备类型'].value_counts())