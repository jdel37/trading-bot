# backtest/metrics.py
import numpy as np
import pandas as pd

def compute_metrics(equity_series):
    eq = equity_series.dropna()
    if len(eq) < 2:
        return {}
    returns = eq.pct_change().fillna(0)
    cagr = (eq.iloc[-1] / eq.iloc[0]) ** (252.0 / len(eq)) - 1  # rough
    sharpe = returns.mean() / (returns.std() + 1e-9) * (252 ** 0.5)
    drawdown = (eq.cummax() - eq).max()
    max_dd_pct = drawdown / eq.cummax().max()
    return {
        'cagr_est': cagr,
        'sharpe_est': sharpe,
        'max_drawdown': float(max_dd_pct)
    }
