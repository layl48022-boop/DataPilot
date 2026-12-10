# DataPilot

[English](README.en.md) · [MIT 许可证](LICENSE)

## 项目简介

DataPilot 是面向 Codex 的轻量级数据分析 Skill。它通过分析指南和辅助脚本，帮助用户探索本地数据、确认指标口径、选择分析方法和复核计算结果。

## 核心功能

- **数据探索与质量检查**。查看 CSV、Parquet 的字段和记录数，按需检查缺失值、重复键和异常值。
- **SQL 查询与 Python 分析**。将业务问题转成查询，处理筛选、分组聚合、多表关联和指标拆解。内置 SQL 工具对指定文件执行受限的只读查询。
- **统计分析**。提供经营分析、漏斗、同期群留存和 A/B 实验的分析指南，附带每日留存和二元实验结果的计算脚本。
- **图表与报告**。根据分析目标生成图表，按需交付 Markdown 或本地 HTML 报告。需要复算时，可同时保留 SQL 或 Python 代码、关键参数和结果。

请使用有权处理的数据，并在据此决策前复核指标定义、数据覆盖和统计假设。内置查询工具有单次资源限制。宿主的 Python 和文件工具遵循宿主自身的权限。

## 安装方法

克隆仓库并在 Codex 中打开项目目录。

```bash
git clone https://github.com/layl48022-boop/DataPilot.git
cd DataPilot
```

如需在其他项目使用，将 `.agents/skills/datapilot/` 整个目录复制到目标项目的 `.agents/skills/` 下，再在 Codex 中开启新会话。

运行内置脚本或合成演示前，建议在 Python 3.12 虚拟环境中安装依赖。

```bash
python -m pip install -r requirements.txt
```

## 使用示例

在 Codex 中输入 `$datapilot`，并提供可读取的数据文件或路径。

- **数据探索** — `$datapilot 检查 orders.csv 的缺失值和重复订单，列出异常金额及检查口径。`
- **经营分析** — `$datapilot 使用 orders.csv 和 payments.csv，计算 2025 年 3 月 3 日至 4 月 13 日的每周履约订单数和实付金额。只统计已履约订单和已结算支付。`
- **用户留存** — `$datapilot 用 users.csv 和 events.csv，按注册日分组计算次日及第 7 日留存。以登录为回访事件，观察期未满的结果留空。`
- **实验分析** — `$datapilot 用 experiment.csv 比较实验组与对照组的转化率。以用户为随机化单位，按原分配分析，检查分流比例并报告两组转化率、绝对差和置信区间。`

## 效果展示

### 基础订单查询

合成订单示例先按订单汇总已结算支付，再关联订单表。六个完整周共计 **96 笔履约订单**，实付 **1,908.75 美元**。

![每周履约订单折线图，首周 12 笔，末周 22 笔](examples/sample/trend.png)

[Markdown 报告](examples/sample/report.md) · [HTML 报告](examples/sample/report.html) · [每周结果](examples/sample/weekly.csv) · [SQL](examples/sample/analysis.sql) · [查询参数](examples/sample/bindings.json)

在仓库根目录运行以下命令可复现报告。

```bash
python examples/demo.py --html
```

结果写入 `runs/demo/`。在本地浏览器打开 `runs/demo/report.html` 查看图表。重复运行时请通过 `--output` 指定新的输出目录。若只需生成原始示例数据供 Codex 分析，运行 `python examples/demo.py --data-only --output runs/try`，然后使用 `runs/try/data/` 下的两个 CSV 文件。

### GMV 下滑分析

案例使用 2025 年 4–6 月的合成电商订单。6 月 GMV 环比下降 24.4%。分析先定位跌幅最大的月份，再拆分订单量、客单价及各品类的贡献。

在已安装 DataPilot 和 Python 依赖的工作区放入 [orders.csv](examples/gmv-decline/orders.csv) 和[字段说明](examples/gmv-decline/DATA.md)。以下是同一 Codex 会话中实际发送的三条消息。

> $datapilot 帮我看一下 orders.csv 里 4–6 月的经营表现，看看有没有值得追查的变化。

> 拆一下这次 GMV 下降，看看是订单少了还是客单价低了，哪些品类拖累最大？

> 请把这次分析整理成一份简短的 Markdown 报告，配两张图。

![6 月 GMV 变化的品类贡献，电子主要受支付单量影响，家居主要受客单价影响](examples/gmv-decline/report/category-contribution.png)

[完整报告](examples/gmv-decline/report/gmv-report.md) · [实际对话与复算方法](examples/gmv-decline/conversation.md)

## 项目结构

```text
DataPilot/
├── .agents/skills/datapilot/
│   ├── SKILL.md       # Skill 入口
│   ├── references/   # 分析指南
│   └── scripts/      # 查询与计算辅助脚本
├── examples/          # 合成数据演示与报告样例
├── tests/             # 自动化测试
├── requirements.txt  # Python 依赖
└── LICENSE
```

## 许可证

本项目采用 [MIT 许可证](LICENSE)。第三方依赖说明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
