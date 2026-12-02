# Phase 2 step 2 and Phase 3 step 2: correlation heatmaps.
# Run from the repo root:  python -m src.heatmap
# Makes one heatmap for the 8 stocks (built from prices) and one for the 32 strategies (built from returns).

# Imports
import os

import matplotlib
matplotlib.use("Agg")  # save charts to files without opening a window
import matplotlib.pyplot as plt
import pandas as pd

from src.engine import WARMUP_ROWS

# Settings
PRICE_PATH = "data/combined_adj_close.csv"
STRATEGY_RETURNS_PATH = "data/strategy_returns.csv"
OUTPUT_DIR = "results"


def correlation_from_prices(path):
    """Correlation of daily returns, starting from a table of prices (warm-up period skipped)."""
    prices = pd.read_csv(path, index_col=0, parse_dates=True).sort_index().dropna().iloc[WARMUP_ROWS:]
    returns = prices.pct_change(fill_method=None).dropna(how="any")
    return returns.corr()


def correlation_from_returns(path):
    """Correlation of daily returns, starting from a table that is already returns."""
    return pd.read_csv(path, index_col=0, parse_dates=True).sort_index().corr()


def save_heatmap(correlation, title, csv_name, png_name, figsize, annotate=True):
    """Save the correlation matrix and the heatmap chart into results/."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    correlation.to_csv(os.path.join(OUTPUT_DIR, csv_name))

    fig, ax = plt.subplots(figsize=figsize)
    heatmap = ax.imshow(correlation, cmap="coolwarm", vmin=-1, vmax=1)

    # Label the axes with names
    labels = correlation.columns
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45 if annotate else 90, ha="right" if annotate else "center")
    ax.set_yticklabels(labels)
    if not annotate:
        ax.tick_params(labelsize=8)

    # Display the correlation value in each cell (skipped for the big strategy grid)
    if annotate:
        for row in range(len(labels)):
            for col in range(len(labels)):
                value = correlation.iloc[row, col]
                ax.text(col, row, f"{value:.2f}", ha="center", va="center",
                        color="white" if abs(value) > 0.6 else "black")

    fig.colorbar(heatmap, ax=ax, label="Correlation", shrink=0.8)
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, png_name), dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    save_heatmap(correlation_from_prices(PRICE_PATH), "Stock Daily Return Correlation Heatmap",
                 "asset_correlations.csv", "asset_correlation_heatmap.png", figsize=(10, 8))
    save_heatmap(correlation_from_returns(STRATEGY_RETURNS_PATH), "Strategy Daily Return Correlation Heatmap",
                 "strategy_correlations.csv", "strategy_correlation_heatmap.png", figsize=(14, 12), annotate=False)
    print(f"Saved heatmaps and correlation tables in {OUTPUT_DIR}/")
