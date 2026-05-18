"""
综合风险评分计算模块
多维度风险评分：故障间隔趋势 + 使用时长 + 上次维修距今天数 + 故障频次
"""

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# 默认权重（可配置）
DEFAULT_WEIGHTS = {
    'trend': 0.30,       # 故障间隔趋势权重
    'usage': 0.25,       # 使用时长权重
    'recency': 0.25,     # 上次维修距今权重
    'frequency': 0.20,   # 故障频次权重
}

# 默认阈值（按使用小时数）
DEFAULT_USAGE_THRESHOLDS = {
    'MRI': 2000,
    'CT': 2000,
    'X光机': 1500,
    '超声': 1500,
    '监护仪': 1000,
    '输液泵': 500,
    '呼吸机': 800,
    '麻醉机': 1000,
    'default': 1000,
}


def compute_interval_trend(df_group: pd.DataFrame) -> float:
    """
    计算故障间隔趋势（短期平均/长期平均比值）
    :param df_group: 单个设备的历史记录（按时间排序）
    :return: 趋势值，>1表示间隔缩短=高风险；<1表示间隔延长=低风险
    """
    if '_interval_days' not in df_group.columns:
        return 1.0

    intervals = df_group['_interval_days'].dropna().values
    if len(intervals) < 4:
        return 1.0  # 样本不足返回中性

    # 取最近 3 次间隔 vs 全部历史平均
    recent_avg = np.mean(intervals[-3:])
    all_avg = np.mean(intervals)

    if all_avg == 0:
        return 1.0

    return recent_avg / all_avg


def compute_usage_risk(hours: float, threshold_map: Dict = None) -> float:
    """
    基于设备类型使用小时数计算使用风险
    :param hours: 实际使用小时数
    :param threshold_map: 阈值映射 {设备类型: 阈值}
    :return: 风险分 0-100
    """
    if threshold_map is None:
        threshold_map = DEFAULT_USAGE_THRESHOLDS

    if hours <= 0:
        return 0.0

    # 计算风险：超阈值越多，风险越高
    threshold = threshold_map.get('default', 1000)
    if hours > threshold:
        ratio = hours / threshold
        # 超出阈值线性增长到 100
        risk = min(100, 50 + (ratio - 1) * 50)
    else:
        # 未超阈值，风险较低
        risk = (hours / threshold) * 40

    return risk


def compute_recency_risk(days_since_last: float, params: Dict = None) -> float:
    """
    上次维修距今越久风险越高（基于 Weibull 参数）
    :param days_since_last: 距今天数
    :param params: Weibull 参数（若不提供则用简单线性模型）
    :return: 风险分 0-100
    """
    if params and 'scale' in params:
        scale = params['scale']
        shape = params.get('shape', 1.0)

        # Weibull 风险：距上次故障越久，累积失效概率越高
        # 累积失效函数 F(t) = 1 - exp(-(t/scale)^shape)
        if days_since_last <= 0:
            return 0.0

        cumulative_prob = 1 - np.exp(-(days_since_last / scale) ** shape)
        risk = min(100, cumulative_prob * 100)
    else:
        # 简化模型：每90天风险增加 25%
        risk = min(100, (days_since_last / 90) * 25)

    return risk


def compute_frequency_risk(failure_count: int, period_days: int = 365) -> float:
    """
    故障频次风险
    :param failure_count: 故障次数
    :param period_days: 统计周期（天）
    :return: 风险分 0-100
    """
    if failure_count <= 0:
        return 0.0

    # 一年超过 4 次属于高频
    rate = failure_count / (period_days / 365)

    if rate <= 1:
        risk = rate * 30  # 1次/年以下低风险
    elif rate <= 4:
        risk = 30 + (rate - 1) * 20  # 1-4次中等
    else:
        risk = min(100, 90 + (rate - 4) * 5)  # 4次以上高风险

    return risk


def composite_risk_score(
    trend: float,
    usage: float,
    recency: float,
    frequency: float,
    weights: Dict = None
) -> float:
    """
    加权综合评分（0-100）
    :param trend: 趋势风险分
    :param usage: 使用风险分
    :param recency: 上次维修距今风险分
    :param frequency: 频次风险分
    :param weights: 权重字典
    :return: 综合风险分 0-100
    """
    if weights is None:
        weights = DEFAULT_WEIGHTS

    total = (
        trend * weights.get('trend', 0.30) +
        usage * weights.get('usage', 0.25) +
        recency * weights.get('recency', 0.25) +
        frequency * weights.get('frequency', 0.20)
    )

    # 确保范围
    return max(0, min(100, total))


def get_risk_level(score: float) -> str:
    """根据风险分返回风险等级"""
    if score >= 70:
        return '高'
    elif score >= 40:
        return '中'
    else:
        return '低'


def per_device_score(
    df_row: pd.Series,
    params: Dict,
    thresholds: Dict = None,
    weights: Dict = None
) -> Tuple[float, Dict]:
    """
    计算单设备风险分
    :param df_row: 单行设备记录
    :param params: Weibull 参数
    :param thresholds: 使用时长阈值
    :param weights: 权重
    :return: (综合风险分, 各维度分项字典)
    """
    # 从 df_row 中提取数据（兼容多种列名）
    interval_trend = df_row.get('_interval_trend', 1.0)
    if pd.isna(interval_trend):
        interval_trend = 1.0

    usage_hours = df_row.get('使用时长小时', 0)
    if pd.isna(usage_hours):
        usage_hours = 0

    days_since = df_row.get('_days_since_last', 0)
    if pd.isna(days_since):
        days_since = 0

    failure_count = df_row.get('_cumulative_failures', 1)
    if pd.isna(failure_count):
        failure_count = 1

    device_type = df_row.get('设备类型', 'default')

    # 计算各维度风险
    trend_risk = compute_interval_trend_for_score(interval_trend)
    usage_risk = compute_usage_risk(usage_hours, thresholds)
    recency_risk = compute_recency_risk(days_since, params)
    freq_risk = compute_frequency_risk(failure_count)

    # 综合评分
    score = composite_risk_score(trend_risk, usage_risk, recency_risk, freq_risk, weights)

    breakdown = {
        'trend': round(trend_risk, 1),
        'usage': round(usage_risk, 1),
        'recency': round(recency_risk, 1),
        'frequency': round(freq_risk, 1),
    }

    return round(score, 1), breakdown


def compute_interval_trend_for_score(trend_ratio: float) -> float:
    """
    将趋势比值转换为风险分
    :param trend_ratio: 短期/长期比值，>1 表示恶化
    :return: 风险分 0-100
    """
    if trend_ratio >= 2.0:
        # 间隔缩短超过一半，高风险
        return min(100, 50 + (trend_ratio - 1) * 40)
    elif trend_ratio >= 1.0:
        # 轻微缩短
        return 20 + (trend_ratio - 1) * 30
    else:
        # 间隔延长，低风险
        return max(0, 20 - (1 - trend_ratio) * 20)


def score_all_devices(
    df: pd.DataFrame,
    params_dict: Dict[str, Dict],
    thresholds: Dict = None,
    weights: Dict = None
) -> pd.DataFrame:
    """
    批量计算所有设备风险分
    :param df: 清洗后的 DataFrame
    :param params_dict: {设备编号: Weibull参数}
    :param thresholds: 使用时长阈值
    :param weights: 权重
    :return: 带有风险分的 DataFrame
    """
    if weights is None:
        weights = DEFAULT_WEIGHTS
    if thresholds is None:
        thresholds = DEFAULT_USAGE_THRESHOLDS

    # 计算每个设备的趋势
    trend_scores = []
    for device, group in df.groupby('设备编号'):
        group_sorted = group.sort_values('parse_time')
        trend = compute_interval_trend(group_sorted)
        trend_scores.append((device, trend))

    trend_map = {d: t for d, t in trend_scores}

    # 为每行计算风险
    scores = []
    breakdowns = []

    for idx, row in df.iterrows():
        device = row.get('设备编号', 'UNKNOWN')
        params = params_dict.get(device, {'shape': 1.0, 'scale': 180})

        # 趋势评分
        trend_val = trend_map.get(device, 1.0)
        trend_risk = compute_interval_trend_for_score(trend_val)

        # 其他维度
        usage_hours = row.get('使用时长小时', 0)
        if pd.isna(usage_hours):
            usage_hours = 0

        days_since = row.get('_days_since_last', 0)
        if pd.isna(days_since):
            days_since = 0

        failure_count = row.get('_cumulative_failures', 1)
        if pd.isna(failure_count):
            failure_count = 1

        device_type = row.get('设备类型', 'default')

        # 各维度风险
        usage_risk = compute_usage_risk(usage_hours, thresholds)
        recency_risk = compute_recency_risk(days_since, params)
        freq_risk = compute_frequency_risk(failure_count)

        # 综合评分
        score = composite_risk_score(trend_risk, usage_risk, recency_risk, freq_risk, weights)

        scores.append(round(score, 1))
        breakdowns.append({
            'trend': round(trend_risk, 1),
            'usage': round(usage_risk, 1),
            'recency': round(recency_risk, 1),
            'frequency': round(freq_risk, 1),
        })

    df = df.copy()
    df['风险分'] = scores
    df['风险等级'] = df['风险分'].apply(get_risk_level)

    breakdown_df = pd.DataFrame(breakdowns)
    for col in ['trend', 'usage', 'recency', 'frequency']:
        df[f'_{col}_risk'] = breakdown_df[col]

    logger.info(f"风险评分完成，共 {len(df)} 条记录")
    return df


def get_top_risk_devices(df: pd.DataFrame, n: int = 20) -> pd.DataFrame:
    """
    获取风险最高的 N 台设备
    :param df: 带风险分的 DataFrame
    :param n: 返回数量
    :return: Top N 设备列表
    """
    # 按设备聚合（取最新一条记录）
    if 'parse_time' in df.columns:
        latest = df.sort_values('parse_time').groupby('设备编号').last()
    else:
        latest = df.groupby('设备编号').last()

    top = latest.sort_values('风险分', ascending=False).head(n)
    return top