# -*- coding: utf-8 -*-
"""两资产组合分析核心脚本（B7：鸡蛋别放一个篮子）

全部数值结果写入 results/results.json，报告中的数字一律取自该文件，保证可复现。

方法清单（对应课程章节）：
  §5.1 期望、方差与协方差：样本均值/标准差/相关系数作为参数估计
  §4   随机向量：组合收益 R_p(w) = w R_s + (1-w) R_b 的期望与方差公式
  最小方差组合：对 Var(R_p(w)) 关于 w 求导取零点的解析解
  Bootstrap（成对重采样，B=10000）：给出所有估计量的 95% 置信区间
  蒙特卡洛（二元正态，N=200000）：验证组合方差公式
  滚动相关系数（252 日窗口）：检验 ρ 的时变性
"""
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "results")
os.makedirs(OUT, exist_ok=True)

SEED = 42
B = 10000          # bootstrap 重采样次数
N_MC = 200_000     # 蒙特卡洛样本量
TRADING_DAYS = 252

rng = np.random.default_rng(SEED)

# ---------------- 数据 ----------------
rets = pd.read_csv(os.path.join(DATA, "returns.csv"), index_col=0, parse_dates=True)
rs = rets["stock"].to_numpy()   # 股票（沪深300）日收益率
rb = rets["bond"].to_numpy()    # 债券（上证国债）日收益率
n = len(rs)
assert n == len(rb)

# ---------------- 点估计 ----------------
def est_stats(x, y):
    """样本均值、样本标准差（ddof=1）、样本相关系数。"""
    return (x.mean(), y.mean(),
            x.std(ddof=1), y.std(ddof=1),
            np.corrcoef(x, y)[0, 1])

mu_s, mu_b, sd_s, sd_b, rho = est_stats(rs, rb)

def minvar_w(s1, s2, r):
    """最小方差组合中资产1（股票）的权重：w* = (σ2² - ρσ1σ2) / (σ1² + σ2² - 2ρσ1σ2)。"""
    return (s2**2 - r * s1 * s2) / (s1**2 + s2**2 - 2 * r * s1 * s2)

def port_stats(w, mu1, mu2, s1, s2, r):
    """组合期望与波动（年化）。"""
    mu_p = w * mu1 + (1 - w) * mu2
    var_p = w**2 * s1**2 + (1 - w)**2 * s2**2 + 2 * w * (1 - w) * r * s1 * s2
    return mu_p * TRADING_DAYS, np.sqrt(var_p) * np.sqrt(TRADING_DAYS)

w_star = minvar_w(sd_s, sd_b, rho)

# ---------------- Bootstrap 95% CI（成对重采样） ----------------
idx = rng.integers(0, n, size=(B, n), dtype=np.int32)
x_b = rs[idx]; y_b = rb[idx]
m1 = x_b.mean(axis=1); m2 = y_b.mean(axis=1)
s1 = x_b.std(axis=1, ddof=1); s2 = y_b.std(axis=1, ddof=1)
r_b = ((x_b - m1[:, None]) * (y_b - m2[:, None])).sum(axis=1) / ((n - 1) * s1 * s2)
w_b = minvar_w(s1, s2, r_b)

# 最小方差组合的期望收益与波动（bootstrap 版，联合 95% 区间）
mv_mu_b = port_stats(w_b, m1, m2, s1, s2, r_b)[0]
mv_sd_b = port_stats(w_b, m1, m2, s1, s2, r_b)[1]

def ci(v):
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]

# ---------------- 蒙特卡洛验证组合方差公式 ----------------
# 二元正态 N((μs,μb), Σ̂)，N_MC 个"交易日"，验证 w=0.7 组合的样本方差 vs 公式方差
cov_hat = np.cov(rs, rb, ddof=1)
sample_mc = rng.multivariate_normal([mu_s, mu_b], cov_hat, size=N_MC)
w_mc = 0.7
port_mc = w_mc * sample_mc[:, 0] + (1 - w_mc) * sample_mc[:, 1]
var_emp = port_mc.var(ddof=1)
var_formula = w_mc**2 * sd_s**2 + (1 - w_mc)**2 * sd_b**2 + 2 * w_mc * (1 - w_mc) * rho * sd_s * sd_b
rel_err = abs(var_emp - var_formula) / var_formula

# ---------------- 滚动相关系数（252 日窗口） ----------------
roll = pd.Series(rs, index=rets.index).rolling(252).corr(pd.Series(rb, index=rets.index))
roll_valid = roll.dropna()

# ---------------- 子区间稳健性：近 10 年（2016-2026） ----------------
sub = rets.loc["2016-01-01":"2026-12-16"]
sub_mu_s, sub_mu_b, sub_sd_s, sub_sd_b, sub_rho = est_stats(
    sub["stock"].to_numpy(), sub["bond"].to_numpy())

# ---------------- 反事实对比（题目核心：相关性低能降多少风险） ----------------
# (a) 目标年化收益 7%：纯股 vs 股债组合（日频解 w = (0.07/252 - μb)/(μs - μb)）
w_t7 = (0.07 / TRADING_DAYS - mu_b) / (mu_s - mu_b)
_, sd_t7 = port_stats(w_t7, mu_s, mu_b, sd_s, sd_b, rho)
sd_stock_only = sd_s * np.sqrt(TRADING_DAYS)
# (b) 50/50 组合：实际 ρ vs 假设 ρ=0 vs 高相关同类资产对（σ1=σ2=σ_s，ρ=0.9）
_, sd_5050 = port_stats(0.5, mu_s, mu_b, sd_s, sd_b, rho)
_, sd_5050_rho0 = port_stats(0.5, mu_s, mu_b, sd_s, sd_b, 0.0)
sd_pair_high_rho = np.sqrt(0.25 * sd_s**2 + 0.25 * sd_s**2 + 2 * 0.25 * 0.9 * sd_s * sd_s) * np.sqrt(TRADING_DAYS)
# (c) 有效前沿数据（w ∈ [0,1]，供绘图）
ws_grid = np.linspace(0, 1, 501)
frontier = np.array([port_stats(w, mu_s, mu_b, sd_s, sd_b, rho) for w in ws_grid])

# ---------------- 对比组合（点估计） ----------------
def combo_row(w, label):
    mu_p, sd_p = port_stats(w, mu_s, mu_b, sd_s, sd_b, rho)
    return {"label": label, "w_stock": round(w, 4),
            "ann_ret_pct": round(mu_p * 100, 3), "ann_vol_pct": round(sd_p * 100, 3)}

mv_mu, mv_sd = port_stats(w_star, mu_s, mu_b, sd_s, sd_b, rho)

results = {
    "meta": {
        "assets": {"stock": "沪深300 (sh000300)", "bond": "上证国债指数 (sh000012)"},
        "source": "新浪财经 via akshare index_zh_daily_sina",
        "window": [str(rets.index.min().date()), str(rets.index.max().date())],
        "n_days": int(n),
        "annualization": TRADING_DAYS,
        "seed": SEED, "B_bootstrap": B, "N_mc": N_MC,
    },
    "daily_point_estimates": {
        "mu_stock": float(mu_s), "mu_bond": float(mu_b),
        "sd_stock": float(sd_s), "sd_bond": float(sd_b),
        "rho": float(rho),
    },
    "annualized_point_estimates": {
        "ret_stock_pct": round(mu_s * TRADING_DAYS * 100, 3),
        "ret_bond_pct": round(mu_b * TRADING_DAYS * 100, 3),
        "vol_stock_pct": round(sd_s * np.sqrt(TRADING_DAYS) * 100, 3),
        "vol_bond_pct": round(sd_b * np.sqrt(TRADING_DAYS) * 100, 3),
    },
    "minvar": {
        "w_star": float(w_star),
        "ann_ret_pct": round(mv_mu * 100, 3),
        "ann_vol_pct": round(mv_sd * 100, 3),
    },
    "bootstrap_ci_95": {
        "rho": ci(r_b),
        "ret_stock_pct": ci(m1 * TRADING_DAYS * 100),
        "ret_bond_pct": ci(m2 * TRADING_DAYS * 100),
        "vol_stock_pct": ci(s1 * np.sqrt(TRADING_DAYS) * 100),
        "vol_bond_pct": ci(s2 * np.sqrt(TRADING_DAYS) * 100),
        "w_star": ci(w_b),
        "minvar_ann_ret_pct": ci(mv_mu_b * 100),
        "minvar_ann_vol_pct": ci(mv_sd_b * 100),
    },
    "mc_check": {
        "w": w_mc, "N": N_MC,
        "var_empirical": float(var_emp), "var_formula": float(var_formula),
        "rel_err": float(rel_err),
    },
    "rolling_corr": {
        "window_days": 252,
        "min": float(roll_valid.min()), "max": float(roll_valid.max()),
        "q05": float(roll_valid.quantile(0.05)), "q95": float(roll_valid.quantile(0.95)),
        "last": float(roll_valid.iloc[-1]),
        "n_valid": int(len(roll_valid)),
    },
    "subperiod_2016_2026": {
        "window": ["2016-01-01", "2026-12-16"],
        "n_days": int(len(sub)),
        "rho": round(float(sub_rho), 4),
        "ann_ret_stock_pct": round(sub_mu_s * TRADING_DAYS * 100, 3),
        "ann_ret_bond_pct": round(sub_mu_b * TRADING_DAYS * 100, 3),
        "ann_vol_stock_pct": round(sub_sd_s * np.sqrt(TRADING_DAYS) * 100, 3),
        "ann_vol_bond_pct": round(sub_sd_b * np.sqrt(TRADING_DAYS) * 100, 3),
    },
    "comparison_portfolios": [
        combo_row(1.0, "全仓股票"),
        combo_row(0.5, "50/50 等权"),
        combo_row(w_star, "最小方差组合"),
        combo_row(0.0, "全仓债券"),
    ],
    "counterfactual": {
        "target_ret_7pct": {
            "w_stock": round(float(w_t7), 4),
            "ann_vol_pct": round(sd_t7 * 100, 3),
            "stock_only_vol_pct": round(sd_stock_only * 100, 3),
            "vol_reduction_pct": round((1 - sd_t7 / sd_stock_only) * 100, 2),
        },
        "5050": {
            "ann_vol_pct_actual": round(sd_5050 * 100, 3),
            "ann_vol_pct_rho0": round(sd_5050_rho0 * 100, 3),
            "ann_vol_pct_high_rho_pair": round(sd_pair_high_rho * 100, 3),
        },
    },
    "diversification_benefit": {
        # 最小方差组合相对全股：波动降幅与收益降幅
        "vol_reduction_pct": round((1 - mv_sd / (sd_s * np.sqrt(TRADING_DAYS))) * 100, 2),
        "ret_reduction_pct": round((1 - mv_mu / (mu_s * TRADING_DAYS)) * 100, 2),
    },
}

with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

# 绘图数据导出
np.savetxt(os.path.join(OUT, "frontier.csv"),
           np.column_stack([ws_grid, frontier[:, 0] * 100, frontier[:, 1] * 100]),
           header="w_stock,ann_ret_pct,ann_vol_pct", delimiter=",", comments="")
roll.to_frame("rolling_rho").dropna().to_csv(os.path.join(OUT, "rolling_corr.csv"), encoding="utf-8-sig")

# ---------------- 控制台摘要 ----------------
print("=" * 62)
print("两资产组合分析结果（B7 鸡蛋别放一个篮子）")
print(f"样本：{n} 个交易日，{rets.index.min().date()} ~ {rets.index.max().date()}")
print("=" * 62)
print(f"日频点估计： μ_s={mu_s:.6f}  μ_b={mu_b:.6f}  "
      f"σ_s={sd_s:.6f}  σ_b={sd_b:.6f}  ρ={rho:.4f}")
print(f"年化收益： 股票 {mu_s*252*100:.3f}%  [95% CI {ci(m1*252*100)[0]:.2f}%, {ci(m1*252*100)[1]:.2f}%]")
print(f"            债券 {mu_b*252*100:.3f}%  [95% CI {ci(m2*252*100)[0]:.2f}%, {ci(m2*252*100)[1]:.2f}%]")
print(f"年化波动： 股票 {sd_s*np.sqrt(252)*100:.3f}%  债券 {sd_b*np.sqrt(252)*100:.3f}%")
print(f"相关系数： ρ={rho:.4f}  [95% CI {ci(r_b)[0]:.4f}, {ci(r_b)[1]:.4f}]")
print(f"最小方差组合： w*={w_star:.4f}（股票权重）  "
      f"年化收益 {mv_mu*100:.3f}%  年化波动 {mv_sd*100:.3f}%")
print(f"  w* 95% CI: [{ci(w_b)[0]:.3f}, {ci(w_b)[1]:.3f}]")
print(f"分散化收益：相对全股，波动降 {(1-mv_sd/(sd_s*np.sqrt(252)))*100:.2f}%，"
      f"收益降 {(1-mv_mu/(mu_s*252))*100:.2f}%")
print(f"蒙特卡洛验证（w={w_mc}, N={N_MC}）：经验方差={var_emp:.8f}  "
      f"公式方差={var_formula:.8f}  相对误差={rel_err:.2e}")
print(f"滚动相关（252日）：min={roll_valid.min():.3f} max={roll_valid.max():.3f} "
      f"最新={roll_valid.iloc[-1]:.3f}")
print(f"反事实：目标收益7% → w={w_t7:.3f}，组合波动 {sd_t7*100:.2f}% vs 纯股 {sd_stock_only*100:.2f}% "
      f"（降 {(1-sd_t7/sd_stock_only)*100:.1f}%）")
print(f"50/50 波动：实际ρ={sd_5050*100:.2f}% | ρ=0时={sd_5050_rho0*100:.2f}% | "
      f"同类高相关资产对={sd_pair_high_rho*100:.2f}%")
print(f"子区间 2016-2026：ρ={sub_rho:.4f}  股票年化 {sub_mu_s*252*100:.2f}% "
      f"(波动 {sub_sd_s*np.sqrt(252)*100:.2f}%)  债券年化 {sub_mu_b*252*100:.2f}% "
      f"(波动 {sub_sd_b*np.sqrt(252)*100:.2f}%)")
print(f"\n结果已写入 results/results.json")
