# Olist Growth Ops

> 一个面向业务决策的电商经营分析项目：拆解收入增长、履约体验和品类投入之间的冲突。

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://YOUR-APP.streamlit.app)

![Dashboard preview](assets/dashboard.png)

## 项目亮点

- 基于约 **99k 订单、113k 订单明细** 构建可复现分析管道。
- 使用 **DuckDB + dbt** 完成 staging、fact 和 mart 分层建模，包含 14 个数据质量测试。
- 通过 **Streamlit + Plotly** 提供三个业务视图：经营总览、履约体验、品类机会。
- 在线演示只读取 17 MB 预聚合数据库，不需要数据库服务器、API Key 或付费云服务。
- 不只展示图表，而是将发现转换为可执行的运营建议。

## 核心发现

以 2018 年 1–8 月为主要分析窗口，并对比 2017 年同期：

1. 已交付收入从 R$ 3.47M 增至 R$ 8.45M，同比增长 **143.3%**；订单量增长 **139.9%**，客单价仅增长 1.4%。增长主要由订单规模驱动。
2. 同期晚到率由 **4.18% 上升至 9.37%**，平均评分由 4.23 降至 4.14。增长与履约压力同步出现。
3. 准时或提前交付订单的平均评分为 **4.29**；晚到 4–7 天骤降至 **2.10**，低分率从 **9.3% 升至 67.7%**。
4. AL、MA、CE、TO、PI、PA 等州晚到率超过 17%，且平均评分普遍低于全国水平。
5. 2018 年 **Top 5% 卖家贡献 48.3% 的收入**，供给端存在明显集中风险。
6. 期间复购率仅 **2.1%**，增长仍高度依赖持续获客，而非客户留存。
7. `watches_gifts`、`bed_bath_table`、`computers_accessories` 等品类同时具备高增长和低于 4.10 的平均评分，应优先改善体验，再扩大流量投入。

完整分析过程与口径见 [analysis/insights.md](analysis/insights.md)。

## 数据架构

```mermaid
flowchart LR
    A[Olist 7 张原始表] --> B[Python + DuckDB 接入]
    B --> C[dbt staging]
    C --> D[fact_orders / fact_order_items]
    D --> E[mart: 经营 / 履约 / 品类]
    E --> F[Streamlit 决策看板]
```

核心模型：

| 层 | 模型 | 用途 |
|---|---|---|
| Staging | `stg_orders`、`stg_payments`、`stg_reviews` 等 | 类型转换、字段标准化、评价去重 |
| Fact | `fact_orders` | 订单粒度收入、客户、评分、配送时效 |
| Fact | `fact_order_items` | 商品与品类粒度收入、卖家和配送表现 |
| Mart | `mart_*` | 经营健康度、州级履约、品类表现 |

## 指标口径

- **已交付收入**：已交付订单的支付金额汇总。
- **品类收入**：已交付订单的商品价格加运费。
- **晚到**：实际送达日期晚于承诺送达日期。
- **复购率**：所选周期内下单 2 次及以上的独立客户占比。
- **同比**：所选日期区间整体向前平移一年。
- 配送延迟与评分属于观察性关联，不直接表述为严格因果关系。

## 本地运行

### 直接运行看板

仓库已包含演示数据库：

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

### 从原始数据完整重建

```bash
pip install -r requirements-pipeline.txt
python scripts/rebuild.py --download
```

该命令会完成下载、原始表接入、dbt 构建、数据测试和演示数据库发布。

### Docker

```bash
docker compose up --build
```

访问 `http://localhost:8501`。

## 质量验证

```bash
pytest -q
```

测试覆盖订单粒度、评价范围、金额合法性、配送与评分分层关系、品类样本量以及三个页面加载。

## 在线部署

完整步骤见 [DEPLOY.md](DEPLOY.md)。部署时需要登录自己的 GitHub 和 Streamlit 账号，项目本身不需要填写任何 Secret。

## 简历表述

可直接改写为：

> **Olist 电商增长与履约分析｜DuckDB / dbt / Streamlit**  
> 构建 99k+ 订单的分析管道与三页交互式决策看板；发现 2018 年收入同比增长 143.3% 的同时晚到率由 4.18% 升至 9.37%，并量化晚到 4–7 天订单平均评分由 4.29 降至 2.10。识别高增长低评分品类及区域履约风险，输出按“增长潜力 × 体验风险”排序的运营建议。

英文版本：

> Built a reproducible analytics platform on 99k+ Olist orders with DuckDB, dbt, and Streamlit. Quantified a 143.3% YoY revenue increase alongside a rise in late-delivery rate from 4.18% to 9.37%; showed that 4–7-day-late orders averaged 2.10 stars versus 4.29 for on-time orders, then translated the findings into a category-level growth-vs-experience prioritization framework.

## 数据与许可证

- 数据源：[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)。
- 项目代码使用 MIT License。
- 数据使用范围请以 Kaggle 数据页面的许可条款为准；用于商业场景前需单独确认。

