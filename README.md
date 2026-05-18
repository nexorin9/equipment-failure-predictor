# 医疗设备故障预测与主动维保预警系统

## 项目简介

本项目解析维修工单、使用时长、故障间隔数据，用 **Weibull 分布**拟合故障曲线，在设备实际故障前 **3\~7 天**输出风险预警列表+推荐保养动作，变被动维修为主动维保。

**技术栈**：Python + Rich CLI

## 功能说明

- **多源数据加载**：支持 CSV/Excel/JSON 格式，自动识别编码（GBK/GB18030）
- **数据清洗**：字段标准化、日期解析、缺失值填充、异常值标记
- **Weibull 故障分布拟合**：基于历史故障间隔数据，拟合设备故障曲线
- **多维度风险评分**：故障间隔趋势 + 使用时长 + 上次维修距今 + 故障频次
- **预警引擎**：Bootstrap 自举法设定阈值，输出红/橙/黄三级预警
- **保养推荐**：基于规则引擎，根据风险维度组合输出推荐保养动作
- **Rich 彩色 CLI**：终端彩色输出，风险仪表盘、预警表格

## 安装

```bash
pip install -r requirements.txt
# 或使用本地开发模式
pip install -e .
```

## 使用

```bash
# 基本用法
python -m src.cli.main --data-dir data/sample

# 指定输出格式
python -m src.cli.main --data-dir data/sample --format table

# 筛选科室和高风险设备
python -m src.cli.main --data-dir data/sample --filter科室 急诊 --top-n 10

# 输出到文件
python -m src.cli.main --data-dir data/sample --output report.txt --format json

# 详细日志
python -m src.cli.main --data-dir data/sample --verbose
```

## 输出示例

运行后输出预警设备列表，包含：
- 设备名称、科室、风险分、预警级别
- 各维度风险分项（趋势、使用时长、距今、频次）
- 推荐保养动作

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAUqvbWW92zabJdCmN3CSwpsVM6sd` |