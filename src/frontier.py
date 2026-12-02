# Phase 2 steps 3-4 and Phase 3 step 3: random portfolios, the Markowitz efficient frontier, and key portfolios.
# Run from the repo root:  python -m src.frontier
# Runs twice: once on the 8 stocks (from prices) and once on the 32 strategies (from returns).

# Imports
import os

import matplotlib
matplotlib.use("Agg")  # save the chart to a file without opening a window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from src.engine import TRADING_DAYS, WARMUP_ROWS, align_rate, load_risk_free_rate

# Settings
PRICE_PATH = "data/combined_adj_close.csv"
STRATEGY_RETURNS_PATH = "data/strategy_returns.csv"
OUTPUT_DIR = "results"
NUM_PORTFOLIOS = 5000
NUM_FRONTIER_POINTS = 50
SEED = 42


def load_stats(path=PRICE_PATH, is_returns=False):
    """Annualized expected return (per asset), covariance matrix and the trading dates used.

    The file holds daily prices by default, or daily returns if is_returns=True.
    Prices skip the warm-up period so they cover the same dates as the strategy returns,
    which already have it removed.
    """
    table = pd.read_csv(path, index_col=0, parse_dates=True).dropna()
    daily = table if is_returns else table.iloc[WARMUP_ROWS:].pct_change().dropna()
    return daily.mean() * TRADING_DAYS, daily.cov() * TRADING_DAYS, daily.index


def average_risk_free_rate(dates):
    """Average FRED 3-month T-bill rate (annual, decimal) over the sample period."""
    return align_rate(load_risk_free_rate(), dates).mean()


def portfolio_stats(weights, mu, cov):
    """Return (annual return, annual volatility) for a vector of weights."""
    ret = weights @ mu
    vol = np.sqrt(weights @ cov @ weights)
    return ret, vol


def random_portfolios(mu, cov, n=NUM_PORTFOLIOS, seed=SEED, *, return_weights=False):
    """Return simulated annual returns, volatilities and, optionally, the sampled weights."""
    rng = np.random.default_rng(seed)
    weights = rng.dirichlet(np.ones(len(mu)), size=n)  # each row sums to 1
    rets = weights @ mu.values
    vols = np.sqrt(np.einsum("ij,jk,ik->i", weights, cov.values, weights))
    if return_weights:
        return rets, vols, weights
    return rets, vols


def minimize_volatility(mu, cov, target_return=None):
    """Lowest-volatility long-only portfolio, optionally forced to hit a target return."""
    n = len(mu)
    constraints = [{"type": "eq", "fun": lambda w: w.sum() - 1}]
    if target_return is not None:
        constraints.append({"type": "eq", "fun": lambda w: w @ mu.values - target_return})
    result = minimize(
        lambda w: np.sqrt(w @ cov.values @ w),
        x0=np.ones(n) / n,
        bounds=[(0, 1)] * n,
        constraints=constraints,
        method="SLSQP",
    )
    return result.x


def maximize_sharpe(mu, cov, rf):
    """Long-only portfolio with the best (return - rf) / volatility."""
    n = len(mu)
    result = minimize(
        lambda w: -(w @ mu.values - rf) / np.sqrt(w @ cov.values @ w),  # minimize the negative = maximize
        x0=np.ones(n) / n,
        bounds=[(0, 1)] * n,
        constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}],
        method="SLSQP",
    )
    return result.x


def key_portfolios(mu, cov, rf, benchmark):
    """Weights, return, volatility and Sharpe for the four portfolios we compare.

    benchmark is the single asset held alone (QQQ for stocks, the best-Sharpe strategy for strategies).
    """
    n = len(mu)
    single = np.zeros(n)
    single[list(mu.index).index(benchmark)] = 1
    weights = {
        f"{benchmark} alone": single,
        "Equal-weight": np.ones(n) / n,
        "Min-variance": minimize_volatility(mu, cov),
        "Max-Sharpe": maximize_sharpe(mu, cov, rf),
    }
    rows = {}
    for name, w in weights.items():
        ret, vol = portfolio_stats(w, mu.values, cov.values)
        rows[name] = {"Return": ret, "Volatility": vol, "Sharpe": (ret - rf) / vol,
                      **{f"w_{t}": x for t, x in zip(mu.index, w)}}
    return pd.DataFrame(rows).T


def efficient_frontier(mu, cov, n_points=NUM_FRONTIER_POINTS):
    """Trace the frontier: for each target return, find the least risky portfolio."""
    min_var_return = minimize_volatility(mu, cov) @ mu.values
    targets = np.linspace(min_var_return, mu.max(), n_points)
    vols = [portfolio_stats(minimize_volatility(mu, cov, t), mu.values, cov.values)[1] for t in targets]
    return targets, np.array(vols)


def plot(rand_rets, rand_vols, front_rets, front_vols, mu, cov, key, title, path, label_assets=True):
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(rand_vols, rand_rets, s=6, alpha=0.4, color="#2a78d6", label=f"{len(rand_rets):,} random portfolios")
    ax.plot(front_vols, front_rets, color="#e34948", linewidth=2.5, label="Efficient frontier")

    # Each single stock on its own, for reference
    asset_vols = np.sqrt(np.diag(cov.values))
    ax.scatter(asset_vols, mu.values, color="black", s=30, zorder=3)
    if label_assets:  # too crowded with 32 strategies
        for name, x, y in zip(mu.index, asset_vols, mu.values):
            ax.annotate(name, (x, y), textcoords="offset points", xytext=(5, 4), fontsize=9)

    styles = {"Min-variance": ("o", "#1baf7a"), "Max-Sharpe": ("*", "#eda100"),
              "Equal-weight": ("s", "#6250d6")}
    for name, row in key.iterrows():
        marker, color = styles.get(name, ("D", "#eb6834"))  # benchmark gets a diamond
        ax.scatter(row["Volatility"], row["Return"], marker=marker, color=color, s=220 if marker == "*" else 110,
                   edgecolor="black", zorder=4, label=name)

    ax.set_xlabel("Annualized volatility (risk)")
    ax.set_ylabel("Annualized return")
    ax.set_title(title)
    ax.legend()
    ax.grid(alpha=0.3)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def run(path, is_returns, plot_path, key_path, title, benchmark=None, label_assets=True):
    """Full pipeline on one set of assets: cloud, frontier, key portfolios, chart and table."""
    mu, cov, dates = load_stats(path, is_returns)
    rf = average_risk_free_rate(dates)
    if benchmark is None:  # best single asset by Sharpe ratio
        benchmark = ((mu - rf) / np.sqrt(np.diag(cov.values))).idxmax()

    rand_rets, rand_vols = random_portfolios(mu, cov)
    front_rets, front_vols = efficient_frontier(mu, cov)
    key = key_portfolios(mu, cov, rf, benchmark)
    plot(rand_rets, rand_vols, front_rets, front_vols, mu, cov, key, title, plot_path, label_assets)
    key.to_csv(key_path)

    print(f"Saved {plot_path} and {key_path} (risk-free rate {rf:.2%})")
    weights = key.filter(like="w_").T
    weights.index = [i[2:] for i in weights.index]
    print(key[["Return", "Volatility", "Sharpe"]])
    print("Largest weights:")
    for name in ("Min-variance", "Max-Sharpe"):
        top = weights[name][weights[name] > 0.01].sort_values(ascending=False)
        print(f"  {name}: " + ", ".join(f"{t} {w:.1%}" for t, w in top.items()))
    print()


if __name__ == "__main__":
    pd.set_option("display.float_format", "{:.3f}".format)
    pd.set_option("display.width", 200)

    run(PRICE_PATH, False, os.path.join(OUTPUT_DIR, "efficient_frontier.png"),
        os.path.join(OUTPUT_DIR, "key_portfolios.csv"),
        "Random portfolios and the Markowitz efficient frontier", benchmark="QQQ")
    run(STRATEGY_RETURNS_PATH, True, os.path.join(OUTPUT_DIR, "strategy_efficient_frontier.png"),
        os.path.join(OUTPUT_DIR, "strategy_key_portfolios.csv"),
        "Strategy portfolios and the efficient frontier", label_assets=False)
