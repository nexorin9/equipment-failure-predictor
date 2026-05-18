# Medical Equipment Failure Prediction & Proactive Maintenance Alert System

## Project Overview

This project parses maintenance records, usage hours, and failure interval data, using **Weibull distribution** to fit failure curves. It outputs risk alert lists and recommended maintenance actions **3\~7 days before** equipment failures actually occur, transforming reactive repairs into proactive maintenance.

**Tech Stack**: Python + Rich CLI

## Features

- **Multi-source Data Loading**: Supports CSV/Excel/JSON formats, auto-detects encoding (GBK/GB18030)
- **Data Cleaning**: Field standardization, date parsing, missing value imputation, outlier flagging
- **Weibull Failure Distribution Fitting**: Fits equipment failure curves based on historical failure interval data
- **Multi-dimensional Risk Scoring**: Failure interval trend + usage hours + days since last repair + failure frequency
- **Alert Engine**: Bootstrap method for threshold setting, outputs red/orange/yellow three-level alerts
- **Maintenance Recommendations**: Rule-based engine, outputs recommended maintenance actions based on risk dimension combinations
- **Rich Colorful CLI**: Terminal color output, risk dashboard, alert tables

## Installation

```bash
pip install -r requirements.txt
# or use local development mode
pip install -e .
```

## Usage

```bash
# Basic usage
python -m src.cli.main --data-dir data/sample

# Specify output format
python -m src.cli.main --data-dir data/sample --format table

# Filter by department and high-risk equipment
python -m src.cli.main --data-dir data/sample --filter科室 急诊 --top-n 10

# Output to file
python -m src.cli.main --data-dir data/sample --output report.txt --format json

# Detailed logs
python -m src.cli.main --data-dir data/sample --verbose
```

## Output Example

After running, outputs an alert equipment list containing:
- Equipment name, department, risk score, alert level
- Risk breakdown by dimension (trend, usage hours, days since, frequency)
- Recommended maintenance actions

---

## Support the Author

If you find this project helpful, your support is welcome!
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Crypto | Address |
|--------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAUqvbWW92zabJdCmN3CSwpsVM6sd` |