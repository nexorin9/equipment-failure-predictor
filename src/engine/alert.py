"""
预警阈值与触发模块
Bootstrap 自举法估算预警阈值、预警列表生成
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class AlertEntry:
    """预警条目"""
    device: str
    device_name: str
    department: str
    score: float
    level: str  # 'red', 'orange', 'yellow'
    reason: str
    recommended_action: str


@dataclass
class AlertReport:
    """预警报告"""
    alerts: List[AlertEntry]
    threshold: float
    stats: Dict
    generated_at: str


def compute_baseline_threshold(scores: np.ndarray, method: str = 'percentile', level: float = 90) -> float:
    """
    用历史风险分 Bootstrap 自举估算正常波动区间
    :param scores: 风险分数组
    :param method: 'percentile' 或 'bootstrap'
    :param level: 百分位（默认90%）
    :return: 预警阈值
    """
    if len(scores) < 5:
        # 样本不足，用简单百分位
        logger.warning(f"样本量 {len(scores)} < 5，使用默认阈值 50")
        return 50.0

    scores = scores[~np.isnan(scores)]

    if method == 'percentile':
        threshold = np.percentile(scores, level)
        logger.info(f"百分位法阈值: {threshold:.1f} (p{level})")
        return threshold

    elif method == 'bootstrap':
        # Bootstrap 重采样估算置信区间
        n_iterations = 1000
        boot_means = []

        for _ in range(n_iterations):
            sample = np.random.choice(scores, size=len(scores), replace=True)
            boot_means.append(np.mean(sample))

        # 取指定百分位
        threshold = np.percentile(boot_means, level)
        logger.info(f"Bootstrap 阈值: {threshold:.1f} (p{level}, {n_iterations}次重采样)")
        return threshold

    else:
        raise ValueError(f"未知方法: {method}")


def is_alert(score: float, threshold: float) -> bool:
    """判断是否触发预警"""
    return score >= threshold


def get_alert_level(score: float, thresholds: Tuple[float, float] = None) -> str:
    """
    返回预警级别：红色/橙色/黄色
    :param score: 风险分
    :param thresholds: (高阈值, 中阈值)，默认 (70, 40)
    """
    if thresholds is None:
        thresholds = (70, 40)

    high, medium = thresholds

    if score >= high:
        return 'red'
    elif score >= medium:
        return 'orange'
    else:
        return 'yellow'


def generate_alerts(
    scored_df: pd.DataFrame,
    threshold: float,
    top_n: int = 20,
    thresholds: Tuple[float, float] = None
) -> List[AlertEntry]:
    """
    生成预警列表（按风险分降序取 top N）
    :param scored_df: 带风险分的 DataFrame
    :param threshold: 预警阈值
    :param top_n: 返回数量
    :param thresholds: 预警级别阈值
    :return: AlertEntry 列表
    """
    if thresholds is None:
        thresholds = (70, 40)

    # 过滤高于阈值的设备
    above_threshold = scored_df[scored_df['风险分'] >= threshold].copy()

    # 按风险分降序
    above_threshold = above_threshold.sort_values('风险分', ascending=False)

    # 取 top_n
    top_devices = above_threshold.head(top_n)

    alerts = []
    for _, row in top_devices.iterrows():
        device = row.get('设备编号', 'UNKNOWN')
        device_name = row.get('设备名称', device)
        department = row.get('科室', '未知科室')

        score = row.get('风险分', 0)
        level = get_alert_level(score, thresholds)

        # 构建原因说明
        reasons = []
        trend = row.get('_trend_risk', 0)
        usage = row.get('_usage_risk', 0)
        recency = row.get('_recency_risk', 0)
        freq = row.get('_frequency_risk', 0)

        if trend >= 50:
            reasons.append('故障间隔缩短')
        if usage >= 50:
            reasons.append('使用时长超限')
        if recency >= 50:
            reasons.append('维修间隔过长')
        if freq >= 50:
            reasons.append('故障频次增加')

        reason_str = '；'.join(reasons) if reasons else '综合风险偏高'

        alert = AlertEntry(
            device=device,
            device_name=device_name,
            department=department,
            score=score,
            level=level,
            reason=reason_str,
            recommended_action=''  # 由维护推荐引擎填充
        )
        alerts.append(alert)

    logger.info(f"生成 {len(alerts)} 条预警（阈值={threshold:.1f}）")
    return alerts


def build_alert_config(config_path: str = None) -> Dict:
    """
    从 config/alert_rules.yaml 读取预警规则
    :param config_path: 配置文件路径
    :return: 配置字典
    """
    import yaml
    import os

    if config_path is None:
        config_path = os.path.join(
            os.path.dirname(__file__), '../../config/alert_rules.yaml'
        )

    default_config = {
        'high_risk_threshold': 70,
        'medium_risk_threshold': 40,
        'alert_threshold_percentile': 90,
        'device_weights': {
            'MRI': 1.2,
            'CT': 1.2,
            '急救设备': 1.5,
            'default': 1.0,
        },
        'blacklist': [],  # 已报废/已计划淘汰设备不参与预警
    }

    if not os.path.exists(config_path):
        logger.warning(f"预警配置文件不存在: {config_path}，使用默认配置")
        return default_config

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            logger.info(f"预警配置加载成功: {config_path}")
            return {**default_config, **config}
    except Exception as e:
        logger.warning(f"预警配置加载失败: {e}，使用默认配置")
        return default_config


def generate_report(
    scored_df: pd.DataFrame,
    config: Dict = None,
    top_n: int = 20
) -> AlertReport:
    """
    生成完整预警报告
    :param scored_df: 带风险分的 DataFrame
    :param config: 预警配置
    :param top_n: 返回预警数量
    :return: AlertReport
    """
    if config is None:
        config = build_alert_config()

    # 计算阈值
    scores = scored_df['风险分'].values
    threshold = compute_baseline_threshold(
        scores,
        method='percentile',
        level=config.get('alert_threshold_percentile', 90)
    )

    # 生成预警列表
    alerts = generate_alerts(
        scored_df,
        threshold=threshold,
        top_n=top_n,
        thresholds=(config.get('high_risk_threshold', 70), config.get('medium_risk_threshold', 40))
    )

    # 统计信息
    stats = {
        'total_devices': scored_df['设备编号'].nunique(),
        'above_threshold': len(alerts),
        'red_alerts': sum(1 for a in alerts if a.level == 'red'),
        'orange_alerts': sum(1 for a in alerts if a.level == 'orange'),
        'yellow_alerts': sum(1 for a in alerts if a.level == 'yellow'),
        'threshold': threshold,
    }

    from datetime import datetime
    report = AlertReport(
        alerts=alerts,
        threshold=threshold,
        stats=stats,
        generated_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )

    return report