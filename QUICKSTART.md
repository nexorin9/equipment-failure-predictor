# 5分钟快速上手指南

## 准备数据文件

本系统支持 CSV/Excel/JSON 三种格式的数据文件。

### 维修工单数据（必须）

CSV 文件应包含以下列：

```csv
设备编号,设备名称,设备类型,科室,故障时间,故障类型描述,维修方式,维修时长小时,使用小时数,维修工程师,备注
EQ001,CT机-1,CT,放射科,2024-01-15 09:30:00,球管老化,更换零件,4.5,15000,张工,已更换球管
```

### 设备台账（可选但推荐）

```csv
设备编号,设备名称,设备类型,采购日期,保修期月,设计寿命年,科室,额定使用小时每天
EQ001,CT机-1,CT,2020-06-15,60,10,放射科,8
```

### 使用小时数月报（可选）

```csv
设备编号,月份,实际使用小时数
EQ001,2024-01,180
EQ001,2024-02,195
```

## 安装依赖

```bash
pip install -r requirements.txt
# 或使用本地开发模式
pip install -e .
```

## 运行命令

```bash
# 基本用法（使用内置样例数据）
python -m src.cli.main --data-dir data/sample

# 指定输出格式
python -m src.cli.main --data-dir data/sample --format table

# 筛选特定科室
python -m src.cli.main --data-dir data/sample --filter科室 急诊

# 只看高风险前10名
python -m src.cli.main --data-dir data/sample --top-n 10

# 输出到文件
python -m src.cli.main --data-dir data/sample --output report.txt --format json

# 详细日志模式
python -m src.cli.main --data-dir data/sample --verbose
```

## 解读输出

### 风险分说明

- **80-100**：极高风险，设备随时可能故障，优先处理
- **60-79**：高风险，建议近期安排保养
- **40-59**：中风险，注意观察
- **0-39**：低风险，正常运行

### 预警级别

- **红色**：极高风险，需立即处理
- **橙色**：高风险，需尽快处理
- **黄色**：中风险，建议关注

### 推荐动作

根据风险维度组合，系统会给出：
- 更换滤网/耗材
- 全面检修
- 预防性保养
- 评估更换可行性
- 紧急巡检

---

## 常见问题

### Q: 数据格式不对怎么办？

检查 CSV 文件是否包含必需的列：
- `设备编号` 或 `设备名称` 至少有一个
- `故障时间` 需为可识别日期格式

### Q: 风险分为0是怎么回事？

可能原因：
1. 设备故障记录太少（<3条），无法计算趋势
2. 设备太新，还未到故障高发期
3. 数据中日期解析失败

### Q: 全部设备都是高风险？

这可能是预警阈值设置过低，可以通过 `--alert-threshold` 参数手动调整：

```bash
python -m src.cli.main --data-dir data/sample --alert-threshold 75
```

### Q: 如何查看详细日志？

```bash
python -m src.cli.main --data-dir data/sample --verbose
```

详细日志会显示：
- 数据加载过程
- Weibull 拟合参数
- 风险分计算过程
- 预警判定依据