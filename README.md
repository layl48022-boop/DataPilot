# DataPilot

我是应用统计专业的研究生。做分析时，我经常得先弄清一行代表什么，把业务问题写成查询，再检查结果有没有算错。我做了 DataPilot，想把这些经验放进一个自己也愿意日常使用的 Codex Skill。

## 用自己的数据试一试

克隆或下载这个仓库，在 Codex 中打开项目目录。新建会话，输入 `$datapilot` 和你的问题。提供 Codex 能读取的文件路径或附件即可。

> $datapilot 用 orders.csv 和 payments.csv 看一下，2025 年 3 月 3 日到 4 月 13 日每周有多少笔履约订单，实付金额是多少？只统计已履约订单和已结算的支付。先给数字和口径。

你可以接着问“订单变化主要来自哪个地区”，也可以直接请它看得深入一些，或加一张图和一份简短报告。口径清楚时就直接算，只有缺少会改变结果的定义时才需要确认。下一步由你决定。

想在别的项目使用时，把 `.agents/skills/datapilot` 整个文件夹复制到那个项目的 `.agents/skills/` 下，再开启新会话。要运行自带的 SQL 工具和绘图示例，可以按下面的方法安装 Python 依赖。

## 跑一遍示例

示例用的是自建的合成店铺数据。一笔订单可以有多条支付记录，所以先按订单合计已结算金额，再和订单表关联。六个完整周共计 96 笔履约订单，实付 1,908.75 美元。

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe examples/demo.py --html
```

**macOS 或 Linux**

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python examples/demo.py --html
```

示例在 Windows 和 Python 3.12 上实跑。生成后可本地打开 `runs/demo/report.html`，或先看仓库中的[英文 Markdown 样例](examples/sample/report.md)。图表旁保留了实际 SQL、查询参数和每周结果。如果想自己提问，可先用 `examples/demo.py --data-only --output runs/try` 只生成输入，再把 `runs/try/data/` 里的两个文件交给 Codex。重复运行时请换一个输出目录。

![每周履约订单折线图，从首周 12 笔升至末周 22 笔](examples/sample/trend.png)

## 使用范围

使用你有权处理的本地数据。准备据此做决策时，请复核指标定义、数据覆盖和结果，尤其是实验和未完整观测的时段。内置 SQL 工具只读指定的 CSV 或 Parquet，并有单次查询资源限制。数据只有部分可用时，请提供获授权的摘录。宿主的 Python 和文件工具遵循宿主自身的权限。大数据或专项分析可按实际需要选择其他工具。

[MIT 许可证](LICENSE)
