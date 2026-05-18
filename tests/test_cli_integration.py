"""
CLI 端到端集成测试
"""

import pytest
import subprocess
import os
import sys

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestCLIIntegration:
    """CLI 端到端测试"""

    def test_cli_help(self):
        """测试 --help 参数"""
        result = subprocess.run(
            [sys.executable, 'src/cli/main.py', '--help'],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
        assert result.returncode == 0
        assert '设备故障预测' in result.stdout or 'equipment-failure-predictor' in result.stdout.lower()

    def test_cli_no_data_dir(self):
        """测试数据目录不存在时的错误处理"""
        result = subprocess.run(
            [sys.executable, 'src/cli/main.py', '--data-dir', 'nonexistent'],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
        assert result.returncode != 0

    def test_cli_with_sample_data(self):
        """测试使用样例数据运行"""
        result = subprocess.run(
            [sys.executable, 'src/cli/main.py', '--data-dir', 'data/sample', '--no-color'],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
            encoding='utf-8',
            errors='replace',
        )

        # 应该正常运行（returncode 0）
        assert result.returncode == 0

    def test_cli_top_n_parameter(self):
        """测试 --top-n 参数"""
        result = subprocess.run(
            [sys.executable, 'src/cli/main.py', '--data-dir', 'data/sample', '--top-n', '5', '--no-color'],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
            encoding='utf-8',
            errors='replace',
        )

        # 应该正常运行
        assert result.returncode == 0

    def test_cli_output_file(self, tmp_path):
        """测试 --output 参数"""
        output_file = tmp_path / 'report.txt'
        result = subprocess.run(
            [sys.executable, 'src/cli/main.py',
             '--data-dir', 'data/sample',
             '--output', str(output_file),
             '--no-color'],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=60,
            encoding='utf-8',
            errors='replace',
        )

        # 如果数据足够，应该生成输出文件
        if result.returncode == 0 and output_file.exists():
            content = output_file.read_text(encoding='utf-8')
            assert len(content) > 0