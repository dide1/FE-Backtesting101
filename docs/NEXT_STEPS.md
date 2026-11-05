# Next Steps: Phase 2 Step 4 through Phase 3 Step 3

This guide covers what to build next and explains every finance term as it comes up.
Nothing here needs new theory beyond what Phase 2 already used. Phase 3 is Phase 2 again
with different inputs.

## Where we are

| Phase | Status |
|---|---|
| Phase 1: four strategies on eight tickers, results table, equity curves | Done |
| Phase 2 steps 1-3: per-stock stats, correlation heatmap, random portfolios + frontier | Done |
| Phase 2 step 4: label the key portfolios on the frontier | **Next** |
| Phase 3: diversify across strategies instead of stocks | Not started |

One small cleanup before anything else: `src/heatmap.py` reads the data from `../data/...`,
so it only works when run from inside `src/`. Every other script runs from the repo root as
`python -m src.<name>`. Change the path to `data/...`, save the chart with `savefig`, and drop
the `plt.show()` call so it behaves like `frontier.py`.

## The terms, in plain language

Every one of these is a number we have already computed, so each is explained with our own results.

- **Return.** How much the money grew. $100 becoming $112 is a 12% return. **Annualized return**
  converts a multi-year result into "the equivalent per year" so runs of different lengths can be compared.
- **Volatility.** How bumpy the ride was: the standard deviation of daily returns, scaled to a yearly
  number. TSLA is about 60% a year, MCD about 21%. In finance "volatility" and "risk" mean the same thing.
- **Risk-free rate.** What you earn parking cash in a US Treasury bill, about the safest place money can
  go. Our code pulls it from FRED (series DGS3MO). Any strategy has to beat this to be worth the trouble.
- **Sharpe ratio.** Return above the risk-free rate, divided by volatility: reward per unit of bumpiness.
  Above 1 is very good, around 0.5 is okay, below 0 means T-bills would have been better. This is the
  most important number in the project because it puts a wild stock (TSLA) and a calm one (MCD) on equal footing.
- **Max drawdown.** The worst peak-to-bottom fall along the way. XOM buy-and-hold hit -61%: at the worst
  moment you had lost 61% from the previous high. It measures pain, not just the final result.
- **Win rate.** Share of in-market days that ended up. Almost everything is near 52%, which is normal.
  Day to day, stocks are close to a coin flip.
- **Correlation.** A number from -1 to +1 saying how much two things move together. +1 is lockstep,
  0 is no relationship, -1 is opposite. QQQ and AAPL are 0.77 (Apple is a big piece of QQQ).
  XOM and AMZN are 0.14 (an oil company and an online retailer have little in common).
- **Diversification.** The core idea of Phases 2 and 3. Hold two things that do not move together and
  when one drops the other often does not, so the combined ride is smoother. Risk falls more than
  return does. Low correlation is what makes it work, so the heatmap is the map of where the benefit lives.
- **Portfolio weights.** The fraction of money in each asset. Weights sum to 1 and in our code cannot
  be negative (no short selling). Eight assets at 12.5% each is the **equal-weight portfolio**.
- **Efficient frontier.** Each dot in the scatter is one random set of weights. The red line is the best
  you can do: for every level of risk, the highest return any mix of weights achieves. Any dot below the
  line is wasting risk.
- **Minimum-variance portfolio.** The leftmost point on the frontier, the lowest-risk mix possible.
  Variance is volatility squared, so this is also the minimum-volatility portfolio.
- **Maximum-Sharpe portfolio**, also called the **tangency portfolio.** The frontier point with the best
  reward per unit of risk. Draw a straight line from the risk-free rate on the y-axis so it just touches
  the frontier: it touches at this point, hence "tangency."

A finding already sitting in the Phase 1 table: buy-and-hold has the highest Sharpe for seven of the
eight tickers. Only AMZN momentum beats it. Simple trading rules usually do not beat just holding the
stock, especially after trading costs. That belongs in the report.

## Phase 2 step 4: label the key portfolios

**Goal.** Put four specific portfolios on the frontier chart as big labeled markers, with a table of
their weights and stats, so we can see whether optimizing actually beats doing something simple.

**Owner.** One person. Extends `src/frontier.py`.

**The four portfolios.**

| Portfolio | What it represents | How to get it |
|---|---|---|
| QQQ alone | Do nothing clever, buy the index | Weight 1 on QQQ, 0 on everything else |
| Equal-weight | Do something simple, split money evenly | Every weight = 1/8 |
| Min-variance | Optimize for the smoothest ride | `minimize_volatility` with no target return (already written) |
| Max-Sharpe | Optimize for best reward per unit of risk | New function, see below |

**Why QQQ alone counts as a portfolio.** It is the benchmark. The whole point of Phase 2 is to show
that mixing assets beats holding one thing, and we need a "one thing" to compare against. QQQ already
holds the 100 biggest Nasdaq companies, so it is what a normal person buys when they want "the market."
Treating it as weights (1, 0, 0, ...) puts it on the same chart, in the same units, as the other three.
It has the second-best Sharpe of all eight assets on its own, so it is a tough benchmark on purpose.
Beating a weak benchmark proves nothing.

**Steps.**

1. Write a `maximize_sharpe` function modeled on `minimize_volatility`. Same bounds and same
   "weights sum to 1" constraint, but the thing being minimized is the negative Sharpe:
   `-(return - rf) / volatility`. The optimizer only knows how to minimize, so minimizing the negative
   is how you maximize.
2. For `rf`, use the average of the FRED DGS3MO series over our sample period. One number keeps it simple.
3. Compute annual return, annual volatility and Sharpe for all four portfolios using `portfolio_stats`.
4. Plot the four as large labeled markers (different shape or color from the random cloud) on the
   existing chart.
5. Print a table of the four portfolios' weights and stats and save it as `results/key_portfolios.csv`.

**What to write about.** Which stocks does the max-Sharpe portfolio load up on, and which does it throw
out entirely? Check against `asset_stats.csv` and the correlation heatmap to explain why. Also: does
equal-weight land close to the optimized portfolios? It often does, and that is a legitimate finding.

## Phase 3: the big idea

One sentence: **pretend each trading strategy is a stock, then do Phase 2 all over again.**

In Phase 2 we asked "if I split money across eight stocks, is the ride smoother than holding one?"
Phase 3 asks the same question, but the things we split money across are our 32 strategy runs
(4 strategies x 8 tickers). Each is a different way of trading. If some zig when others zag, mixing
them smooths the ride, exactly like mixing stocks did.

Phase 2 needed one input: a table of daily prices, one column per stock. Phase 3 needs the same kind
of table with one column per strategy. Steps 1-3 are building that table and rerunning the Phase 2
scripts on it.

| Phase 2 | Phase 3 |
|---|---|
| Things being mixed: 8 stocks | Things being mixed: 32 strategy runs |
| Input: prices table | Input: equity curves table |
| Heatmap of stock correlations | Heatmap of strategy correlations |
| Frontier of stocks | Frontier of strategies |

## Phase 3 step 1: build the strategy return table

**Goal.** One CSV, one row per date, 32 columns of daily returns, named like `AAPL_momentum`.
Save it as `data/strategy_returns.csv`.

**Owner.** One person. New script, e.g. `src/strategy_returns.py`.

**Why this works.** When Phase 1 ran, each strategy produced an equity curve: "how much is my $100
worth today" for every day. Those are the lines in the equity curve charts. An equity curve is just
like a stock price. A price says "a share is worth $150 today." An equity curve says "my strategy is
worth $150 today." Same kind of number, so it gets the same treatment.

**Steps.**

1. In `src/results.py`, `run_all` already returns every equity curve in a dictionary keyed by
   `(ticker, strategy)`. Import and call it. No backtests need to be rewritten.
2. Convert each curve to daily percentage changes with `pct_change`, the same thing the heatmap script
   already does to stock prices.
3. Glue the 32 series side by side into one DataFrame. Name each column `TICKER_strategy`.
4. Chop off the first 252 rows. The crossover rule waits 200 days before trading and momentum waits
   252, so those columns are all zeros at the start. Left in, the zeros would make those strategies
   look falsely calm. After the chop every column has "started trading" by row one.
5. Save to `data/strategy_returns.csv`.

## Phase 3 step 2: strategy correlation heatmap

**Goal.** The same heatmap as Phase 2, but 32 x 32, from the new table.

**Owner.** One person. Reuses `src/heatmap.py`.

**Steps.**

1. Make the heatmap script take the input path and output filename as settings at the top, so one
   script produces both the stock heatmap and the strategy heatmap.
2. The input is already returns, so skip the `pct_change` step for this file.
3. A 32 x 32 grid is dense: drop the in-cell numbers or shrink the font.
4. Save as `results/strategy_correlation_heatmap.png` and `results/strategy_correlations.csv`.

**What to expect and what it means.**

- The four strategies on the same stock will be highly correlated. They all hold that stock most of
  the time, so of course they move together.
- Momentum and crossover will look alike across stocks. Both are "buy when it has been going up" rules.
- RSI mean reversion will be the odd one out. It sits in cash most days, so it does not move when the
  stock moves. Low correlation with everything.

**The comparison that matters.** Put the stock heatmap and the strategy heatmap side by side. If the
strategy one is bluer (lower correlations), there is more diversification to be had from mixing
strategies. If it is about the same or redder, there is not. That is direct evidence for the central
question of the project.

## Phase 3 step 3: strategy frontier

**Goal.** The same random-portfolio cloud and frontier as Phase 2, with the 32 strategies as the
assets, plus the min-variance and max-Sharpe strategy mixes.

**Owner.** One person. Reuses `src/frontier.py`.

**Steps.**

1. `load_stats` currently starts from prices and calls `pct_change`. Add a way to start from a
   returns file directly (a flag or a second loader function) so the new table can be used as-is.
2. Run the random portfolios and frontier exactly as before. Nothing else changes; the code does not
   care whether a column is a stock or a strategy.
3. Run the Phase 2 step 4 code on it too, so we get min-variance and max-Sharpe mixes of strategies.
   The max-Sharpe one is the "diversified multi-strategy portfolio" that Phase 3 step 4 will compare
   against the best single strategy and the best stock portfolio.
4. Save as `results/strategy_efficient_frontier.png` and `results/strategy_key_portfolios.csv`.

**What to expect.** With 32 choices the optimizer will often dump nearly all the money into two or
three strategies and ignore the rest. That is normal. The optimizer is fitting to the past, and the
past does not repeat exactly. This is called **overfitting** and is worth a paragraph in the report.

## Things to watch across all of it

- **Uniform run commands.** Every script runs as `python -m src.<name>` from the repo root.
- **Two definitions of annualized return are in play.** `phase2.py` uses the compounded growth rate,
  `frontier.py` uses average daily return times 252. Both are fine but give slightly different numbers.
  Pick one for the report and say which.
- **Keep the fixed random seed** in `frontier.py`. It means everyone gets the same cloud.
- **Start the report outline now.** One section per phase. Each owner pastes in their chart and two or
  three sentences as they finish. Writing it all at the end is where these projects lose the most time.
