"""
CLI入口与参数解析
"""

import argparse
import logging
import sys
import os
from pathlib import Path

import pandas as pd
from rich.console import Console

# 添加项目根目录到 path（向上两级到项目根目录）
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'src'))  # 确保本地 src 优先

from data.loader import load_all, validate_required_columns
from data.cleaner import clean_all
from engine.weibull import per_device_fit, per_type_fit
from engine.risk_scorer import score_all_devices, get_top_risk_devices, get_risk_level
from engine.alert import generate_report, build_alert_config
from engine.maintenance_recommender import load_recommendation_rules, enrich_alerts_with_actions
from cli.render import render_report

logger = logging.getLogger(__name__)
console = Console()


def setup_logging(verbose: bool = False):
    """配置日志"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
        ]
    )


def build_parser() -> argparse.ArgumentParser:
    """构建CLI参数解析器"""
    parser = argparse.ArgumentParser(
        description='医疗设备故障预测与主动维保预警系统',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        '--data-dir',
        default='data/sample',
        help='数据文件目录（默认: data/sample）'
    )
    parser.add_argument(
        '--format',
        choices=['table', 'json', 'csv'],
        default='table',
        help='输出格式（默认: table）'
    )
    parser.add_argument(
        '--filter科室',
        dest='filter_dept',
        default=None,
        help='按科室过滤（如：急诊）'
    )
    parser.add_argument(
        '--filter类型',
        dest='filter_type',
        default=None,
        help='按设备类型过滤（如：MRI）'
    )
    parser.add_argument(
        '--filter风险等级',
        dest='filter_level',
        default=None,
        choices=['高', '中', '低'],
        help='按风险等级过滤'
    )
    parser.add_argument(
        '--top-n',
        type=int,
        default=20,
        help='预警设备数量（默认: 20）'
    )
    parser.add_argument(
        '--output',
        default=None,
        help='保存报告到文件'
    )
    parser.add_argument(
        '--alert-threshold',
        type=float,
        default=None,
        help='覆盖预警阈值'
    )
    parser.add_argument(
        '--no-color',
        action='store_true',
        help='关闭彩色输出'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='输出详细日志'
    )

    return parser


def validate_data_dir(data_dir: str) -> None:
    """检查数据目录是否存在且有数据文件"""
    if not os.path.isdir(data_dir):
        raise FileNotFoundError(
            f"数据目录不存在: {data_dir}\n"
            f"请先准备数据文件，或运行项目根目录的生成样例数据任务"
        )

    files = []
    for ext in ['*.csv', '*.xlsx', '*.xls', '*.json']:
        files.extend(list(Path(data_dir).glob(ext)))

    if not files:
        raise ValueError(
            f"目录中未找到数据文件: {data_dir}\n"
            f"请在 data/ 目录下放置 CSV/Excel/JSON 格式的维修工单数据"
        )


def filter_dataframe(df, args) -> pd.DataFrame:
    """根据命令行参数过滤数据"""
    if args.filter_dept:
        df = df[df['科室'].str.contains(args.filter_dept, na=False)]
        logger.info(f"按科室过滤: {args.filter_dept}, 剩余 {len(df)} 行")

    if args.filter_type:
        if '设备类型' in df.columns:
            df = df[df['设备类型'].str.contains(args.filter_type, na=False)]
            logger.info(f"按类型过滤: {args.filter_type}, 剩余 {len(df)} 行")

    if args.filter_level:
        df = df[df['风险等级'] == args.filter_level]
        logger.info(f"按风险等级过滤: {args.filter_level}, 剩余 {len(df)} 行")

    return df


def main():
    """主入口"""
    parser = build_parser()
    args = parser.parse_args()

    setup_logging(args.verbose)

    try:
        # 1. 加载数据
        logger.info(f"开始加载数据目录: {args.data_dir}")
        df = load_all(args.data_dir)
        logger.info(f"数据加载完成: {len(df)} 行")

        # 2. 清洗数据
        logger.info("开始清洗数据...")
        df = clean_all(df)
        logger.info(f"数据清洗完成: {len(df)} 行")

        # 3. 拟合 Weibull
        logger.info("开始拟合 Weibull 分布...")
        params_dict = per_device_fit(df)
        logger.info(f"Weibull 拟合完成: {len(params_dict)} 个设备")

        # 4. 计算风险分
        logger.info("开始计算风险分...")
        df_scored = score_all_devices(df, params_dict)
        logger.info(f"风险评分完成")

        # 5. 生成预警报告
        logger.info("生成预警报告...")
        config = build_alert_config()
        report = generate_report(df_scored, config, top_n=args.top_n)

        # 补充推荐动作
        risk_map = {}
        for device in df_scored['设备编号'].unique():
            device_df = df_scored[df_scored['设备编号'] == device]
            if len(device_df) > 0:
                latest = device_df.sort_values('parse_time').iloc[-1]
                risk_map[device] = {
                    'trend': latest.get('_trend_risk', 0),
                    'usage': latest.get('_usage_risk', 0),
                    'recency': latest.get('_recency_risk', 0),
                    'frequency': latest.get('_frequency_risk', 0),
                }

        enrich_alerts_with_actions(report.alerts, risk_map, df_scored)

        # 6. 过滤
        if args.filter_dept or args.filter_type or args.filter_level:
            alerts_filtered = []
            for alert in report.alerts:
                keep = True
                if args.filter_dept and args.filter_dept not in alert.department:
                    keep = False
                if args.filter_level and get_risk_level(alert.score) != args.filter_level:
                    keep = False
                if keep:
                    alerts_filtered.append(alert)
            report.alerts = alerts_filtered

        # 覆盖阈值
        if args.alert_threshold:
            report.threshold = args.alert_threshold

        # 7. 渲染输出
        console.color = not args.no_color
        render_report(report, df_scored, args, console)

        # 8. 保存到文件
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                if args.format == 'json':
                    import json
                    alert_data = [
                        {
                            'device': a.device,
                            'device_name': a.device_name,
                            'department': a.department,
                            'score': a.score,
                            'level': a.level,
                            'reason': a.reason,
                            'action': a.recommended_action,
                        }
                        for a in report.alerts
                    ]
                    json.dump({
                        'threshold': report.threshold,
                        'stats': report.stats,
                        'alerts': alert_data,
                        'generated_at': report.generated_at,
                    }, f, ensure_ascii=False, indent=2)
                else:
                    # 文本格式
                    f.write(f"设备故障预警报告\n")
                    f.write(f"生成时间: {report.generated_at}\n")
                    f.write(f"预警阈值: {report.threshold:.1f}\n")
                    f.write(f"预警设备数: {len(report.alerts)}\n\n")
                    for alert in report.alerts:
                        f.write(f"{alert.device_name} ({alert.device}) - 风险分: {alert.score} - {alert.reason} - {alert.recommended_action}\n")
            logger.info(f"报告已保存到: {args.output}")

        return 0

    except FileNotFoundError as e:
        console.print(f"[red]错误:[/red] {e}")
        return 1
    except ValueError as e:
        console.print(f"[red]错误:[/red] {e}")
        return 1
    except Exception as e:
        console.print(f"[red]未知错误:[/red] {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())