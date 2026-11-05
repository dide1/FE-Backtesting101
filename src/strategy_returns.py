# Phase 3, step 1: build one table of daily returns, one column per ticker/strategy pair.
# Run from the repo root:  python -m src.strategy_returns

# Imports
import pandas as pd

from src.results import TICKERS, find_strategies, run_all

# Settings
OUTPUT_PATH = "data/strategy_returns.csv"
WARMUP_ROWS = 252  # momentum needs 252 days of history before it can trade


def build_strategy_returns(tickers, strategies):
    """Daily returns for every ticker/strategy pair, columns named like AAPL_momentum."""
    _, curves = run_all(tickers, strategies)
    returns = pd.DataFrame({f"{ticker}_{strategy}": equity.pct_change()
                            for (ticker, strategy), equity in curves.items()})
    # Drop the empty first row, then the warm-up period where slow strategies are still all cash
    return returns.dropna().iloc[WARMUP_ROWS:]


if __name__ == "__main__":
    returns = build_strategy_returns(TICKERS, find_strategies())
    returns.to_csv(OUTPUT_PATH)

    print(f"\nSaved {OUTPUT_PATH}: {returns.shape[0]} days x {returns.shape[1]} columns")
    print(f"{returns.index[0].date()} to {returns.index[-1].date()}")
