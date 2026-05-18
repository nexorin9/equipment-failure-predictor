"""
Weibull 故障分布拟合引擎
计算设备/类型的故障率曲线参数
"""

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy import stats

logger = logging.getLogger(__name__)


def fit_weibull(intervals: np.ndarray) -> Dict:
    """
    用 scipy.stats.weibull_min.fit() 拟合历史故障间隔数据
    :param intervals: 故障间隔天数数组（numpy array）
    :return: 参数字典 {scale, shape, distribution}
    """
    if len(intervals) < 2:
        raise ValueError(f"间隔数据不足，至少需要2条记录，当前: {len(intervals)}")

    intervals = intervals[~np.isnan(intervals)]
    if len(intervals) < 2:
        raise ValueError("有效间隔数据不足2条")

    # Weibull 分布拟合 (shifted to be positive)
    # shape = c (Weibull shape/exponent)
    # scale = loc + scale (offset + scale)
    try:
        shape, loc, scale = stats.weibull_min.fit(intervals, floc=0)
        logger.info(f"Weibull fit: shape={shape:.3f}, scale={scale:.3f}")
        return {
            'shape': shape,
            'scale': scale,
            'loc': loc,
            'distribution': 'weibull',
        }
    except Exception as e:
        logger.warning(f"Weibull拟合失败: {e}，回退到指数分布")
        return fallback_exponential(intervals)


def fallback_exponential(intervals: np.ndarray) -> Dict:
    """小样本时回退到指数分布（简单平均间隔）"""
    mean_interval = np.mean(intervals)
    logger.info(f"指数分布回退: mean={mean_interval:.3f}")
    return {
        'shape': 1.0,
        'scale': mean_interval,
        'loc': 0.0,
        'distribution': 'exponential',
    }


def compute_failure_rate(params: Dict, t: float) -> float:
    """
    计算在时间t的条件故障率（hazard function）
    f(t) / S(t) = (shape/scale) * (t/scale)^(shape-1)
    :param params: Weibull参数
    :param t: 时间点
    :return: 故障率
    """
    shape = params['shape']
    scale = params['scale']

    if params['distribution'] == 'exponential':
        # 指数分布的故障率是常数
        return 1.0 / scale

    # Weibull 故障率函数
    if t <= 0:
        return 0.0

    # h(t) = (shape/scale) * (t/scale)^(shape-1)
    rate = (shape / scale) * (t / scale) ** (shape - 1)
    return rate


def get_median_failure_time(params: Dict) -> float:
    """
    返回中位故障时间（参考值）
    T_med = scale * ln(2)^(1/shape)
    """
    if params['distribution'] == 'exponential':
        return params['scale'] * np.log(2)

    shape = params['shape']
    scale = params['scale']
    return scale * (np.log(2) ** (1.0 / shape))


def predict_next_failure(last_failure_time: float, params: Dict) -> Dict:
    """
    预测下次故障时间点
    :param last_failure_time: 上次故障时间（datetime 或相对天数）
    :param params: Weibull参数
    :return: {next_failure_time, remaining_days, failure_rate_at_prediction}
    """
    median_time = get_median_failure_time(params)

    # 当前时刻距离上次故障的天数
    if hasattr(last_failure_time, 'days'):
        days_since = last_failure_time.days
    else:
        days_since = float(last_failure_time)

    remaining = median_time - days_since

    return {
        'next_failure_time_days': median_time,
        'remaining_days': max(0, remaining),
        'failure_rate': compute_failure_rate(params, days_since),
    }


def per_device_fit(df, device_col='设备编号') -> Dict[str, Dict]:
    """
    对每种设备类型单独拟合 Weibull，返回参数字典
    :param df: DataFrame（含 _interval_days 列，需先运行 cleaner）
    :param device_col: 设备编号列名
    :return: {设备编号: {scale, shape, distribution, sample_count}}
    """
    results = {}

    if '_interval_days' not in df.columns:
        raise ValueError("缺少 _interval_days 列，请先运行 clean_all()")

    devices = df[device_col].unique()
    logger.info(f"开始拟合 {len(devices)} 种设备的 Weibull 分布")

    for device in devices:
        device_df = df[df[device_col] == device].copy()
        intervals = device_df['_interval_days'].dropna().values

        if len(intervals) < 5:
            logger.warning(f"设备 {device} 样本不足（{len(intervals)}条），使用指数分布")
            params = fallback_exponential(intervals) if len(intervals) >= 2 else {
                'shape': 1.0, 'scale': 180, 'loc': 0.0, 'distribution': 'exponential'
            }
        else:
            try:
                params = fit_weibull(intervals)
            except Exception as e:
                logger.warning(f"设备 {device} 拟合失败: {e}")
                params = fallback_exponential(intervals)

        params['sample_count'] = len(intervals)
        results[device] = params
        logger.debug(f"  {device}: {params}")

    logger.info(f"Weibull 拟合完成，{len(results)} 个设备")
    return results


def per_type_fit(df, type_col='设备类型') -> Dict[str, Dict]:
    """
    按设备类型拟合 Weibull（同类设备汇总拟合）
    :param df: DataFrame
    :param type_col: 设备类型列名
    :return: {设备类型: {scale, shape, distribution, sample_count}}
    """
    results = {}

    if '_interval_days' not in df.columns:
        raise ValueError("缺少 _interval_days 列，请先运行 clean_all()")

    if type_col not in df.columns:
        logger.warning(f"缺少 {type_col} 列，使用全设备汇总拟合")
        intervals = df['_interval_days'].dropna().values
        params = fit_weibull(intervals) if len(intervals) >= 5 else fallback_exponential(intervals)
        return {'ALL': params}

    types = df[type_col].unique()
    logger.info(f"按类型拟合 {len(types)} 种设备")

    for dtype in types:
        type_df = df[df[type_col] == dtype].copy()
        intervals = type_df['_interval_days'].dropna().values

        if len(intervals) < 5:
            logger.warning(f"类型 {dtype} 样本不足，使用指数分布")
            params = fallback_exponential(intervals) if len(intervals) >= 2 else {
                'shape': 1.0, 'scale': 180, 'loc': 0.0, 'distribution': 'exponential'
            }
        else:
            try:
                params = fit_weibull(intervals)
            except Exception as e:
                logger.warning(f"类型 {dtype} 拟合失败: {e}")
                params = fallback_exponential(intervals)

        params['sample_count'] = len(intervals)
        results[dtype] = params

    return results


def get_risk_params(df, params_dict=None, device_col='设备编号', type_col='设备类型') -> Dict[str, Dict]:
    """
    获取每个设备的 Weibull 参数（优先设备个体，其次按类型）
    :param df: DataFrame
    :param params_dict: 已有的参数字典
    :param device_col: 设备编号列
    :param type_col: 设备类型列
    :return: {设备编号: params}
    """
    if params_dict is None:
        params_dict = {}

    device_params = {}

    for device in df[device_col].unique():
        if device in params_dict:
            device_params[device] = params_dict[device]
        elif type_col in df.columns:
            dtype = df[df[device_col] == device][type_col].iloc[0]
            if dtype in params_dict:
                device_params[device] = params_dict[dtype]
                logger.debug(f"设备 {device} 使用类型 {dtype} 的参数")
            else:
                device_params[device] = {'shape': 1.0, 'scale': 180, 'loc': 0.0, 'distribution': 'exponential'}
        else:
            device_params[device] = {'shape': 1.0, 'scale': 180, 'loc': 0.0, 'distribution': 'exponential'}

    return device_params