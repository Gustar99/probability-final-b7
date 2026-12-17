# -*- coding: utf-8 -*-
"""获取沪深300与上证国债指数日线数据（akshare 新浪接口），
对齐交易日后计算日简单收益率，保存 CSV 保证可复现。

数据源：新浪财经（经 akshare index_zh_daily_sina）
资产1：沪深300指数   sh000300（股票，风险资产）
资产2：上证国债指数  sh000012（债券，低风险资产）
窗口：2006-01-01 ~ 2026-12-16（约 21 年日频，两指数共同历史的最长窗口）
"""
import os
import pandas as pd
import akshare as ak

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
os.makedirs(DATA, exist_ok=True)

START, END = "2006-01-01", "2026-12-16"

def fetch(symbol: str, name: str) -> pd.Series:
    df = ak.index_zh_daily_sina(symbol=symbol)
    df = df[["date", "close"]].rename(columns={"date": "date", "close": name})
    df["date"] = pd.to_datetime(df["date"])
    s = df.set_index("date")[name].astype(float)
    s = s.loc[(s.index >= START) & (s.index <= END)]
    print(f"[OK] {name} ({symbol}): {len(s)} 行, {s.index.min().date()} ~ {s.index.max().date()}")
    return s

stock = fetch("sh000300", "stock")
bond = fetch("sh000012", "bond")

merged = pd.concat([stock, bond], axis=1, join="inner").dropna()
print(f"\n对齐后样本：{len(merged)} 个交易日，{merged.index.min().date()} ~ {merged.index.max().date()}")

# 日简单收益率 r_t = P_t / P_{t-1} - 1
rets = merged.pct_change().dropna()
print(f"收益率样本：{len(rets)} 天")

merged.to_csv(os.path.join(DATA, "prices.csv"), encoding="utf-8-sig")
rets.to_csv(os.path.join(DATA, "returns.csv"), encoding="utf-8-sig")
print("已保存 data/prices.csv, data/returns.csv")
