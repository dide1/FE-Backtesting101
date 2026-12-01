"""Fit Phase 3 weights on earlier returns and evaluate them on a later holdout."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.engine import TRADING_DAYS, align_rate, load_risk_free_rate
from src.frontier import (STRATEGY_RETURNS_PATH, key_portfolios, maximize_sharpe,
                          random_portfolios)
from src.phase2 import load_prices

import matplotlib.pyplot as plt


def sampled_max_sharpe(mu, cov, rf):
    """Return the weights with the highest Sharpe among the seeded random draws."""
    returns, volatility, weights = random_portfolios(mu, cov, return_weights=True)
    sharpe = (returns - rf) / np.where(volatility > 0, volatility, np.nan)
    return weights[np.nanargmax(sharpe)]


def fit_weights(strategies, assets, rf):
    """Fit long-only portfolios and select the single-strategy benchmark."""
    mu = strategies.mean() * TRADING_DAYS
    cov = strategies.cov() * TRADING_DAYS
    volatility = np.sqrt(np.diag(cov))
    benchmark = ((mu - rf) / np.where(volatility > 0, volatility, np.nan)).idxmax()
    weights = key_portfolios(mu, cov, rf, benchmark).filter(regex=r"^w_").T
    weights.index = strategies.columns
    weights = weights.rename(columns={
        "Equal-weight": "Strategy equal-weight",
        "Min-variance": "Strategy min-variance",
        "Max-Sharpe": "Strategy max-Sharpe",
    })
    weights["Strategy sampled max-Sharpe"] = sampled_max_sharpe(mu, cov, rf)

    asset_mu = assets.mean() * TRADING_DAYS
    asset_cov = assets.cov() * TRADING_DAYS
    asset_weights = pd.DataFrame({
        "Raw-asset max-Sharpe": maximize_sharpe(asset_mu, asset_cov, rf),
        "Raw-asset sampled max-Sharpe": sampled_max_sharpe(asset_mu, asset_cov, rf),
        "QQQ alone": (assets.columns == "QQQ").astype(float),
    }, index=assets.columns)
    weights = pd.concat([weights, asset_weights]).fillna(0)
    if (weights < 0).any().any() or not np.allclose(weights.sum(), 1):
        raise ValueError("Expected nonnegative portfolio weights summing to one.")
    return weights


def evaluate_period(returns, weights, rf, start_value_date=None):
    # A fixed target allocation implies rebalancing back to these weights each day.
    daily = returns @ weights
    equity = (1 + daily).cumprod()
    peak = equity.cummax().clip(lower=1)
    drawdown = equity / peak - 1
    annual_return = daily.mean() * TRADING_DAYS
    volatility = daily.std() * np.sqrt(TRADING_DAYS)
    summary = pd.DataFrame({
        "Start": daily.index[0].date(),
        "End": daily.index[-1].date(),
        "Trading days": len(daily),
        "Risk-free rate": rf,
        "Total return": equity.iloc[-1] - 1,
        "CAGR": equity.iloc[-1] ** (TRADING_DAYS / len(daily)) - 1,
        "Annualized mean return": annual_return,
        "Annualized volatility": volatility,
        "Sharpe": (annual_return - rf) / volatility.where(volatility > 0),
        "Max drawdown": drawdown.min(),
    })
    if start_value_date is not None:
        equity.loc[start_value_date] = 1.0
        equity = equity.sort_index()
    return summary, equity


def run(test_start, output_dir):
    strategies = pd.read_csv(STRATEGY_RETURNS_PATH, index_col=0, parse_dates=True)
    assets = load_prices().sort_index().pct_change(fill_method=None)
    returns = pd.concat([strategies, assets], axis=1, join="inner").dropna().sort_index()
    if not returns.index.is_unique:
        raise ValueError("Expected one return row per trading date.")
    train = returns.loc[returns.index < test_start]
    test = returns.loc[returns.index >= test_start]
    if min(len(train), len(test)) < 2:
        raise ValueError("The split must leave at least two trading days in each period.")

    rates = load_risk_free_rate().sort_index().dropna()
    if rates.empty or rates.index[0] > train.index[0]:
        raise ValueError("A risk-free rate must be available at the start of training.")
    train_rf = align_rate(rates.loc[:train.index[-1]], train.index).mean()
    weights = fit_weights(train[strategies.columns], train[assets.columns], train_rf)
    test_rf = align_rate(rates.loc[:test.index[-1]], test.index).mean()
    train_summary, _ = evaluate_period(train, weights, train_rf)
    test_summary, equity = evaluate_period(test, weights, test_rf, train.index[-1])
    summary = pd.concat({"Fit": train_summary, "Holdout": test_summary},
                        names=["Period", "Portfolio"])

    output_dir.mkdir(parents=True, exist_ok=True)
    summary.to_csv(output_dir / "metrics.csv")
    weights.rename_axis("Asset or strategy").to_csv(output_dir / "weights.csv")
    equity.rename_axis("Date").to_csv(output_dir / "holdout_equity.csv")
    ax = equity.plot(figsize=(11, 6), title="Phase 3 out-of-sample portfolio growth")
    ax.set_ylabel("Value of $1")
    ax.grid(alpha=0.25)
    ax.figure.savefig(output_dir / "holdout_equity.png", dpi=150, bbox_inches="tight")
    plt.close(ax.figure)

    print(summary.to_string(float_format="{:.4f}".format))
    print(f"\nSaved weights, metrics and holdout equity to {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-start", type=pd.Timestamp, default="2021-10-06",
                        help="First date eligible for the holdout (default: %(default)s)")
    parser.add_argument("--output-dir", type=Path, default=Path("results/out_of_sample"))
    args = parser.parse_args()
    run(args.test_start, args.output_dir)
