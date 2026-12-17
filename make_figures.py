# -*- coding: utf-8 -*-
"""生成报告两张图（数据全部来自 results/，与 analysis.py 输出一致）。

fig1: 均值-方差有效前沿（主图）
fig2: 滚动相关系数（252 日窗口）
静态 PNG 嵌入 PDF 报告，考虑黑白打印：线型+标记形状为主编码，颜色为辅。
色盲安全配色：蓝 #1f77b4 系 vs 橙 #e07b39；中性灰用于前沿曲线与反事实。
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial Unicode MS"],
    "axes.unicode_minus": False,
    "font.size": 9.5,
    "axes.linewidth": 0.7,
    "xtick.direction": "out", "ytick.direction": "out",
})

# 颜色：股票蓝、债券橙、前沿深灰、反事实中灰（色盲安全，蓝橙区分度高）
C_STOCK, C_BOND, C_FRONT, C_CF = "#1f6fb4", "#e07b39", "#3d3d3d", "#8a8a8a"
C_ANNOT = "#5a5a5a"

res = json.load(open(os.path.join(OUT, "results.json"), encoding="utf-8"))
frontier = pd.read_csv(os.path.join(OUT, "frontier.csv"), comment="#")
roll = pd.read_csv(os.path.join(OUT, "rolling_corr.csv"), index_col=0, parse_dates=True)

rs = res["annualized_point_estimates"]
rho = res["daily_point_estimates"]["rho"]
w7 = res["counterfactual"]["target_ret_7pct"]
cf = res["counterfactual"]["5050"]
mv = res["minvar"]

# ================= fig1 均值-方差前沿 =================
fig, ax = plt.subplots(figsize=(6.6, 4.6), dpi=200)

ax.plot(frontier["ann_vol_pct"], frontier["ann_ret_pct"],
        color=C_FRONT, lw=1.7, zorder=2, label="有效前沿（$w\\in[0,1]$）")

# 两资产端点
ax.scatter(rs["vol_stock_pct"], rs["ret_stock_pct"], s=64, marker="o",
           facecolor=C_STOCK, edgecolor="white", lw=1.2, zorder=5)
ax.scatter(rs["vol_bond_pct"], rs["ret_bond_pct"], s=64, marker="s",
           facecolor=C_BOND, edgecolor="white", lw=1.2, zorder=5)

# 50/50 组合
sd_5050, ret_5050 = cf["ann_vol_pct_actual"], res["comparison_portfolios"][1]["ann_ret_pct"]
ax.scatter(sd_5050, ret_5050, s=56, marker="D", facecolor="#f2f2f2",
           edgecolor=C_FRONT, lw=1.4, zorder=5)

# 反事实：同类高相关资产（σ1=σ2=σ_s, ρ=0.9）各 50%
sd_cf = cf["ann_vol_pct_high_rho_pair"]
ax.scatter(sd_cf, rs["ret_stock_pct"], s=56, marker="^",
           facecolor="none", edgecolor=C_CF, lw=1.4, zorder=5)

# 分散化箭头：全股 → 50/50
ax.annotate("", xy=(sd_5050, ret_5050), xytext=(rs["vol_stock_pct"] - 1.0, rs["ret_stock_pct"] - 0.6),
            arrowprops=dict(arrowstyle="-|>", color=C_ANNOT, lw=1.1,
                            linestyle=(0, (4, 3)), shrinkA=6, shrinkB=6), zorder=4)

# 直接标签（ha="right" 向左侧延伸，避免越出右边界）
ax.annotate("全仓股票（沪深300）", xy=(rs["vol_stock_pct"], rs["ret_stock_pct"]),
            xytext=(-4, 6), textcoords="offset points", color=C_STOCK,
            fontsize=9, ha="right", va="bottom")
ax.annotate("全仓债券（上证国债）", xy=(rs["vol_bond_pct"], rs["ret_bond_pct"]),
            xytext=(4, -12), textcoords="offset points", color=C_BOND,
            fontsize=9, ha="left", va="bottom")
ax.annotate(f"50/50 股债组合\n({sd_5050:.1f}%, {ret_5050:.2f}%)", xy=(sd_5050, ret_5050),
            xytext=(-4, 8), textcoords="offset points", color=C_FRONT,
            fontsize=9, ha="right", va="bottom")
ax.annotate(f"若换同类高相关资产各 50%\n($\\rho$=0.9, {sd_cf:.1f}%, {rs['ret_stock_pct']:.2f}%)",
            xy=(sd_cf, rs["ret_stock_pct"]),
            xytext=(-4, -12), textcoords="offset points", color=C_CF,
            fontsize=9, ha="right", va="top")
vol_red = w7["vol_reduction_pct"]
ret_red = (1 - ret_5050 / rs["ret_stock_pct"]) * 100
ax.annotate(f"波动 −{vol_red:.1f}%，收益 −{ret_red:.1f}%", xy=(16.2, 9.3),
            color=C_ANNOT, fontsize=9, rotation=-28)

ax.set_xlabel("年化波动率 σ$_p$ (%)")
ax.set_ylabel("年化收益率 μ$_p$ (%)")
ax.set_xlim(0, 27); ax.set_ylim(2.5, 12)
ax.grid(True, lw=0.4, color="#d9d9d9", zorder=0)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.tick_params(length=3)

fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig_frontier.png"), dpi=200)
plt.close(fig)

# ================= fig2 滚动相关系数 =================
fig, ax = plt.subplots(figsize=(6.6, 2.9), dpi=200)

ax.plot(roll.index, roll["rolling_rho"], color=C_STOCK, lw=1.0, label="252 日滚动相关系数")
ax.axhline(0, color="#b5b5b5", lw=0.8, ls=(0, (3, 3)), zorder=3)
ax.axhline(rho, color=C_BOND, lw=1.1, ls=(0, (5, 3)), zorder=3,
           label=f"全样本 $\\hat{{\\rho}}$ = {rho:.3f}")

# 事件标注：锚定曲线上的实际值，交替上下偏移避免互相挤压
for i, (d, lab) in enumerate([("2008-10-01", "2008 金融危机"), ("2015-08-01", "2015 股灾"),
                              ("2020-02-01", "2020 疫情")]):
    t = roll.index.asof(pd.Timestamp(d))
    v = float(roll.loc[t, "rolling_rho"])
    off = (0, 6) if i % 2 == 0 else (0, -14)
    ax.annotate(lab, xy=(t, v), xytext=off, textcoords="offset points",
                fontsize=8, color="#5a5a5a", ha="center")

ax.set_xlabel("年份")
ax.set_ylabel("相关系数 $\\rho$（252 日窗口）")
ax.set_ylim(-0.55, 0.35)
ax.grid(True, lw=0.4, color="#d9d9d9", zorder=0)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.tick_params(length=3)
ax.legend(frameon=False, fontsize=8.5, loc="lower left")

fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig_rolling_corr.png"), dpi=200)
plt.close(fig)

print("已生成 figures/fig_frontier.png, figures/fig_rolling_corr.png")
