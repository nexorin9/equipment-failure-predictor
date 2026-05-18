"""
Rich 彩色 CLI 渲染模块
预警设备表、风险分拆线图（简化ASCII）、风险仪表盘
"""

import sys
import logging
from typing import List

from rich.console import Console, Group
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.tree import Tree
from rich import box

logger = logging.getLogger(__name__)


def render_alert_table(alerts, console: Console) -> None:
    """
    用 Rich Table 渲染预警设备列表
    列：设备名称/科室/风险分/预警级别/推荐动作
    高风险用红色，中风险用黄色
    """
    if not alerts:
        console.print("[yellow]暂无预警设备[/yellow]")
        return

    table = Table(
        title="[bold]设备故障预警列表[/bold]",
        show_header=True,
        header_style="bold cyan",
        box=box.ROUNDED,
    )

    table.add_column("设备名称", style="bold", width=20)
    table.add_column("科室", width=12)
    table.add_column("风险分", justify="right", width=8)
    table.add_column("预警级别", width=10)
    table.add_column("预警原因", width=20)
    table.add_column("推荐动作", width=20)

    for alert in alerts:
        # 根据预警级别设置颜色
        if alert.level == 'red':
            level_style = "[bold red]高[/bold red]"
        elif alert.level == 'orange':
            level_style = "[bold yellow]中[/bold yellow]"
        else:
            level_style = "[bold green]低[/bold green]"

        # 风险分颜色
        score_style = "bold red" if alert.score >= 70 else ("bold yellow" if alert.score >= 40 else "bold green")

        table.add_row(
            f"[bold]{alert.device_name}[/bold]",
            alert.department,
            f"[{score_style}]{alert.score:.1f}[/{score_style}]",
            level_style,
            alert.reason[:20],
            alert.recommended_action[:20],
        )

    console.print(table)


def render_risk_distribution(scored_df, console: Console) -> None:
    """
    用 Rich Bar 渲染风险分分布直方图（高/中/低各多少台）
    """
    if '风险等级' not in scored_df.columns:
        console.print("[yellow]风险等级列不存在，跳过分布渲染[/yellow]")
        return

    # 按设备聚合
    if 'parse_time' in scored_df.columns:
        latest = scored_df.sort_values('parse_time').groupby('设备编号').last().reset_index()
    else:
        latest = scored_df.groupby('设备编号').last().reset_index()

    high_count = (latest['风险等级'] == '高').sum()
    medium_count = (latest['风险等级'] == '中').sum()
    low_count = (latest['风险等级'] == '低').sum()
    total = len(latest)

    console.print("\n[bold]风险分分布概览[/bold]")
    console.print(f"总设备数: {total}")

    # 简化 ASCII 图
    max_bar = 40
    for label, count in [('高风险', high_count), ('中风险', medium_count), ('低风险', low_count)]:
        bar_len = int(count / total * max_bar) if total > 0 else 0
        color = 'red' if label == '高风险' else ('yellow' if label == '中风险' else 'green')
        bar = f"[{color}]{'█' * bar_len}[/{color}]{'░' * (max_bar - bar_len)}"
        console.print(f"  {label}: {count:3d} ({count/total*100:.1f}%) {bar}")


def render_device_detail(device_row, console: Console) -> None:
    """
    渲染单设备详细信息（风险分6个维度的条形图 breakdown）
    """
    device_name = device_row.get('设备名称', device_row.get('设备编号', 'Unknown'))
    score = device_row.get('风险分', 0)
    level = device_row.get('风险等级', '低')

    console.print(Panel(
        f"[bold]{device_name}[/bold]  风险分: [red]{score:.1f}[/red]  等级: [yellow]{level}[/yellow]",
        title="设备详情",
        box=box.ROUNDED,
    ))

    # 各维度条形图
    dimensions = [
        ('趋势风险', device_row.get('_trend_risk', 0)),
        ('使用风险', device_row.get('_usage_risk', 0)),
        ('间隔风险', device_row.get('_recency_risk', 0)),
        ('频次风险', device_row.get('_frequency_risk', 0)),
    ]

    max_bar = 30
    for dim_name, value in dimensions:
        bar_len = int(value / 100 * max_bar)
        color = 'red' if value >= 70 else ('yellow' if value >= 40 else 'green')
        bar = f"[{color}]{'█' * bar_len}[/{color}]{'░' * (max_bar - bar_len)}"
        console.print(f"  {dim_name:10s}: {value:5.1f} {bar}")


def render_summary_stats(stats_dict, console: Console) -> None:
    """
    渲染汇总统计（总设备数/预警数/各科室风险概况）
    """
    table = Table(
        title="[bold]预警统计汇总[/bold]",
        show_header=False,
        box=box.SIMPLE,
    )

    table.add_column("指标", style="cyan")
    table.add_column("数值", style="bold")

    stats_items = [
        ("总设备数", stats_dict.get('total_devices', 0)),
        ("预警设备数", stats_dict.get('above_threshold', 0)),
        ("高风险（红色）", stats_dict.get('red_alerts', 0)),
        ("中风险（橙色）", stats_dict.get('orange_alerts', 0)),
        ("低风险（黄色）", stats_dict.get('yellow_alerts', 0)),
        ("预警阈值", f"{stats_dict.get('threshold', 0):.1f}"),
    ]

    for label, value in stats_items:
        table.add_row(label, str(value))

    console.print(table)


def render_report(alert_report, scored_df, args, console: Console) -> None:
    """
    组合上述渲染形成完整报告输出
    """
    console.print(f"\n[bold cyan]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold cyan]")
    console.print(f"[bold]设备故障预警报告[/bold]")
    console.print(f"生成时间: {alert_report.generated_at}")
    console.print(f"[bold cyan]━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━[/bold cyan]\n")

    # 统计摘要
    render_summary_stats(alert_report.stats, console)

    # 风险分布
    render_risk_distribution(scored_df, console)

    # 预警列表
    console.print()
    render_alert_table(alert_report.alerts, console)

    # 底部说明
    console.print(f"\n[dim]预警阈值: {alert_report.threshold:.1f}（风险分 ≥ 此值即触发预警）[/dim]")
    console.print(f"[dim]共 [cyan]{alert_report.stats.get('above_threshold', 0)}[/cyan] 台设备触发预警[/dim]")