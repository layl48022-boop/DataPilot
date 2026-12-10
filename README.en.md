# DataPilot

[简体中文](README.md) · [MIT License](LICENSE)

## Overview

DataPilot is a lightweight Codex Skill for local data analysis. It combines short analysis guides with a checked SQL helper and optional statistical calculations. Provide accessible data files and a business question to start.

## What it does

- Inspect CSV and Parquet files for schema, coverage, missing values and duplicate keys.
- Generate SQL or Python for filtering, aggregation, joins and business metric comparisons.
- Choose methods for business trends, funnels, cohorts, retention or A/B experiments. The repository includes helpers for daily retention and binary experiment outcomes.
- Create charts and, on request, Markdown or offline HTML reports. Keep the underlying code and results when the analysis needs to be reproducible.

Use data you are authorized to process. Review metric definitions, coverage and statistical assumptions before making a decision. The local SQL helper runs bounded read-only queries. Host tools follow the host's permissions.

## Installation

Clone the repository and open it in Codex.

```bash
git clone https://github.com/layl48022-boop/DataPilot.git
cd DataPilot
```

To use DataPilot in another project, copy the entire `.agents/skills/datapilot/` folder into that project's `.agents/skills/` and start a new Codex chat.

Use Python 3.12 in a virtual environment to run the included scripts or demo.

```bash
python -m pip install -r requirements.txt
```

## Examples

Invoke `$datapilot` in Codex and provide file paths or accessible attachments.

### Basic order query

The synthetic order-and-payment example aggregates settled payments by order before joining the data. Over six complete weeks it finds **96 fulfilled orders** and **USD 1,908.75** in settled payments.

![Weekly fulfilled orders, from 12 in the first week to 22 in the last](examples/sample/trend.png)

[Markdown report](examples/sample/report.md) · [HTML report](examples/sample/report.html) · [Weekly results](examples/sample/weekly.csv) · [SQL](examples/sample/analysis.sql)

Run `python examples/demo.py --html` from the repository root, then open `runs/demo/report.html` locally. Use a new `--output` directory for subsequent runs. To generate inputs for your own analysis, run `python examples/demo.py --data-only --output runs/try` and use the two CSVs in `runs/try/data/`.

### GMV decline analysis

This synthetic e-commerce case covers April through June 2025. June GMV fell 24.4% from May. The analysis identifies the decline and measures the contributions from order volume, average order value, and each category.

Open a workspace containing DataPilot, its Python dependencies, and the sample [orders](examples/gmv-decline/orders.csv) and [data dictionary](examples/gmv-decline/DATA.md). The three prompts below are from the actual Codex chat, in the original Chinese.

> $datapilot 帮我看一下 orders.csv 里 4–6 月的经营表现，看看有没有值得追查的变化。

> 拆一下这次 GMV 下降，看看是订单少了还是客单价低了，哪些品类拖累最大？

> 请把这次分析整理成一份简短的 Markdown 报告，配两张图。

![June GMV change by category, with electronics driven mainly by lower order volume and home goods by lower average order value](examples/gmv-decline/report/category-contribution.png)

[Full report](examples/gmv-decline/report/gmv-report.md) · [Actual conversation and reproduction steps](examples/gmv-decline/conversation.md)

## Repository layout

```text
DataPilot/
├── .agents/skills/datapilot/
│   ├── SKILL.md
│   ├── references/
│   └── scripts/
├── examples/
├── tests/
├── requirements.txt
└── LICENSE
```

## License

[MIT](LICENSE). See the [third-party notices](THIRD_PARTY_NOTICES.md) for dependencies.
