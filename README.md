# 概率论期末 Project（B7 两资产配置）代码包

**选题**：鸡蛋别放一个篮子——两样资产怎么搭配更稳？
**组员**：顾奕辰（2233210083）、陈卓然（2234210299）
**摘要**：基于沪深300（sh000300）与上证国债指数（sh000012）2006–2026 年 5089 个交易日数据，估计两资产收益的期望、波动与相关系数，用均值—方差模型回答"目标收益下如何配置使波动最小、低相关能降多少风险"。

---

## 一键复现

### 环境要求

- Python 3.10+，依赖：`pip install pandas numpy scipy matplotlib akshare`
- 报告重编译（可选）：pandoc 3.x + TeX Live（xelatex，含 ctex 宏包）
- PPT 重新生成（可选）：`pip install python-pptx`

### 步骤（约 3 分钟）

```bash
# 第 0 步（可选）：重新抓取行情数据（需联网，新浪财经）
# 数据快照已随包附带于 data/，跳过本步可直接复现全部数值
python fetch_data.py

# 第 1 步：全部数值结果 → results/results.json（报告中每个数字的来源）
python analysis.py

# 第 2 步：报告两张图 → figures/*.png
python make_figures.py

# 第 3 步（可选）：重编译 4 页报告 PDF
pandoc report.md -o report.pdf --pdf-engine=xelatex \
  -V documentclass=ctexart -V classoption=fontset=windows \
  -V fontsize=10pt -V linestretch=1.5 \
  -V geometry:margin=2.5cm -V papersize=a4 -H preamble.tex

# 第 4 步（可选）：重新生成展示 PPT
python make_ppt.py
```

## 关键参数（可复现性声明）

| 参数 | 取值 |
|---|---|
| 样本窗口 | 2006-01-04 ～ 2026-12-16，对齐后 n = 5089 个日收益率 |
| 数据源 | 新浪财经公开行情（akshare `index_zh_daily_sina`） |
| 随机种子 | 42（numpy `default_rng`） |
| bootstrap | 成对重采样 B = 10000，2.5%–97.5% 分位数为 95% CI |
| 蒙特卡洛 | 二元正态 N = 200000，验证组合方差公式 |
| 年化 | 收益 ×252，波动 ×√252 |

## 文件清单

| 文件 | 作用 |
|---|---|
| `fetch_data.py` | 抓取两指数日线并清洗对齐 → `data/prices.csv`、`data/returns.csv` |
| `analysis.py` | 点估计 + bootstrap CI + 蒙特卡洛验证 + 反事实 → `results/results.json`、`frontier.csv`、`rolling_corr.csv` |
| `make_figures.py` | 均值—方差前沿图、滚动相关图 → `figures/` |
| `make_ppt.py` | 生成展示 PPT（11 页，含讲稿备注） |
| `report.md` + `preamble.tex` | 报告源文件与 LaTeX 排版设置 |
| `data/` | 行情快照（离线可复现） |
| `results/` | 全部数值结果 |
| `figures/` | 报告用图 |
