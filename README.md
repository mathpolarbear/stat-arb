**Simple Statistical Arbitrage Backtester**

This repository contains an eventdriven statistical arbitrage backtesting engine built by hand in Python.

**Features**
- Z-score based signal generation
- Next market open execution
- Capital based position sizing
- Transaction cost modeling
- Realized and unrealized P&L tracking
- Maximum drawdown and performance analytics
- Visuals

**Methodology**

The strategy calculates the price spread between two securities and standardizes it using the training period's mean and standard deviation.

Positions are open when the z-score falls outside of a configurable threshold and close when crossing zero.

**Testing Settings**
 - Training: 2024
 - Testing: 2025
 - Starting capital $100,000
 - Transaction costs: 1 bps per leg

**Results**
| Metric | IVV/SPY | GOOG/GOOGL |
|---|---:|---:|
| Entry threshold | 2.00 | 1.25 |
| Net P&L | -$133.74 | +$668.78 |
| Net return | -0.134% | +0.669% |
| Completed trades | 4 | 6 |
| Net win rate | 25% | 100% |
| Max drawdown | 0.198% | 0.454% |

**Visualizations**

Portfolio Equity
![Equity Curve](equity_curve.png)

Z-Score and Trading Signals
![Z-Score Plot](zscore_plot.png)

**Limitations**

- Fixed spread mean and standard deviation
- No formal cointegration testing (not yet at least!)
- Equal-share rather than optimized hedge ratios
- Simplified costs and adjusted historical prices
- Small trade and retrospective sample

Being historically profitable does not mean there is a persistent edge.

**Installation and Reproduction**

Developed using Python 3.11.9
```bash
git clone https://github.com/mathpolarbear/stat-arb.git
cd stat-arb
python3 -m pip install -r requirements.txt
python3 backtest.py
```

The included dataset and default configuration reproduce the
GOOG/GOOGL experiment.

**Author**

Colin - UC Berkeley

Project 1/54

