"""
保养推荐动作规则引擎
基于规则的推荐保养动作查表，根据风险维度组合输出推荐动作
"""

import logging
import os
from typing import Dict, List, Optional, Tuple

import pandas as pd
import yaml

logger = logging.getLogger(__name__)


DEFAULT_RULES = [
    {
        'name': '故障间隔缩短超过30%',
        'condition': {'type': 'trend', 'operator': '>', 'value': 1.3},
        'action': '建议全面检修',
        'priority': 'high',
    },
    {
        'name': '使用时长超过阈值',
        'condition': {'type': 'usage', 'operator': '>', 'value': 1.0},
        'action': '更换滤网/耗材',
        'priority': 'medium',
    },
    {
        'name': '连续故障3次以上',
        'condition': {'type': 'frequency', 'operator': '>=', 'value': 3},
        'action': '评估更换可行性',
        'priority': 'high',
    },
    {
        'name': '上次维修距今超过180天',
        'condition': {'type': 'recency', 'operator': '>', 'value': 180},
        'action': '预防性保养',
        'priority': 'medium',
    },
    {
        'name': '任意维度高风险',
        'condition': {'type': 'any', 'operator': '>=', 'value': 70},
        'action': '紧急巡检',
        'priority': 'high',
    },
]


def load_recommendation_rules(config_path: str = None) -> List[Dict]:
    """
    加载推荐规则（YAML格式）
    :param config_path: 规则配置文件路径
    :return: 规则列表
    """
    if config_path is None:
        config_path = os.path.join(
            os.path.dirname(__file__), '../../config/maintenance_rules.yaml'
        )

    if not os.path.exists(config_path):
        logger.warning(f"保养规则配置文件不存在: {config_path}，使用内置默认规则")
        return DEFAULT_RULES

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            rules = config.get('rules', DEFAULT_RULES)
            logger.info(f"保养规则加载成功: {len(rules)} 条")
            return rules
    except Exception as e:
        logger.warning(f"保养规则加载失败: {e}，使用默认规则")
        return DEFAULT_RULES


def rule_match(rule: Dict, risk_breakdown: Dict, device_info: Dict = None) -> bool:
    """
    判断规则是否匹配
    :param rule: 规则字典
    :param risk_breakdown: 风险维度分项 {trend, usage, recency, frequency}
    :param device_info: 设备信息
    :return: 是否匹配
    """
    condition = rule.get('condition', {})
    cond_type = condition.get('type')
    operator = condition.get('operator')
    threshold = condition.get('value')

    if cond_type == 'any':
        # 任意维度超过阈值
        for key in ['trend', 'usage', 'recency', 'frequency']:
            val = risk_breakdown.get(key, 0)
            if compare_values(val, operator, threshold):
                return True
        return False

    elif cond_type in risk_breakdown:
        val = risk_breakdown.get(cond_type, 0)
        return compare_values(val, operator, threshold)

    return False


def compare_values(value: float, operator: str, threshold: float) -> bool:
    """比较操作"""
    if operator == '>':
        return value > threshold
    elif operator == '>=':
        return value >= threshold
    elif operator == '<':
        return value < threshold
    elif operator == '<=':
        return value <= threshold
    elif operator == '==':
        return value == threshold
    else:
        return False


def recommend_actions(
    risk_breakdown: Dict,
    device_info: Dict = None,
    rules: List[Dict] = None
) -> List[Dict]:
    """
    根据设备信息+风险维度组合返回推荐保养动作列表
    :param risk_breakdown: 风险维度分项 {trend, usage, recency, frequency}
    :param device_info: 设备基本信息（可选）
    :param rules: 规则列表
    :return: [{'action': str, 'priority': str, 'reason': str}]
    """
    if rules is None:
        rules = load_recommendation_rules()

    actions = []

    for rule in rules:
        if rule_match(rule, risk_breakdown, device_info):
            action_text = rule.get('action', '常规检查')
            priority = rule.get('priority', 'medium')
            name = rule.get('name', '')

            # 避免重复添加相同动作
            if not any(a['action'] == action_text for a in actions):
                actions.append({
                    'action': action_text,
                    'priority': priority,
                    'reason': name,
                })

    # 按优先级排序
    priority_order = {'high': 0, 'medium': 1, 'low': 2}
    actions.sort(key=lambda x: priority_order.get(x['priority'], 1))

    # 如果没有匹配规则，返回默认动作
    if not actions:
        actions.append({
            'action': '常规巡检',
            'priority': 'low',
            'reason': '无特殊风险指标',
        })

    return actions


def enrich_alerts_with_actions(alerts: List, risk_map: Dict, device_df: pd.DataFrame = None) -> List:
    """
    为预警列表补充推荐动作
    :param alerts: AlertEntry 列表
    :param risk_map: {设备编号: risk_breakdown字典}
    :param device_df: 设备信息 DataFrame（可选）
    :return: 补充动作后的 AlertEntry 列表
    """
    for alert in alerts:
        risk_breakdown = risk_map.get(alert.device, {})

        if device_df is not None and alert.device in device_df['设备编号'].values:
            device_info = device_df[device_df['设备编号'] == alert.device].iloc[0].to_dict()
        else:
            device_info = {'device': alert.device, 'device_name': alert.device_name}

        actions = recommend_actions(risk_breakdown, device_info)

        # 合并为逗号分隔的字符串
        action_text = '；'.join([a['action'] for a in actions])
        alert.recommended_action = action_text

        # 更新原因
        if not alert.reason:
            alert.reason = '综合风险评估'

    return alerts