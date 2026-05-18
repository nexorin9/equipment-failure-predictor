"""
保养推荐引擎单元测试
"""

import pytest
import numpy as np

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.engine.maintenance_recommender import (
    rule_match, compare_values, recommend_actions,
    load_recommendation_rules, DEFAULT_RULES
)


class TestCompareValues:
    """测试比较操作"""

    def test_compare_greater(self):
        assert compare_values(10, '>', 5) == True
        assert compare_values(5, '>', 5) == False

    def test_compare_greater_equal(self):
        assert compare_values(5, '>=', 5) == True
        assert compare_values(4, '>=', 5) == False

    def test_compare_less(self):
        assert compare_values(3, '<', 5) == True
        assert compare_values(5, '<', 5) == False


class TestRuleMatch:
    """测试规则匹配"""

    def test_rule_match_trend(self):
        rule = {'condition': {'type': 'trend', 'operator': '>', 'value': 1.3}}
        risk_breakdown = {'trend': 1.5, 'usage': 0.5, 'recency': 0.3, 'frequency': 0.2}
        assert rule_match(rule, risk_breakdown) == True

    def test_rule_match_any(self):
        rule = {'condition': {'type': 'any', 'operator': '>=', 'value': 70}}
        risk_breakdown = {'trend': 60, 'usage': 75, 'recency': 50, 'frequency': 40}
        assert rule_match(rule, risk_breakdown) == True


class TestRecommendActions:
    """测试推荐动作"""

    def test_recommend_actions_basic(self):
        risk_breakdown = {
            'trend': 80,
            'usage': 60,
            'recency': 40,
            'frequency': 30,
        }
        actions = recommend_actions(risk_breakdown, rules=DEFAULT_RULES)
        assert len(actions) >= 1

    def test_recommend_actions_no_match(self):
        risk_breakdown = {
            'trend': 10,
            'usage': 10,
            'recency': 10,
            'frequency': 10,
        }
        actions = recommend_actions(risk_breakdown, rules=DEFAULT_RULES)
        # 应该有默认动作
        assert len(actions) >= 1


class TestLoadRecommendationRules:
    """测试规则加载"""

    def test_load_recommendation_rules_default(self):
        rules = load_recommendation_rules()
        assert len(rules) >= 1
        assert 'action' in rules[0]