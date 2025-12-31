# Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Launch Dashboard

```bash
streamlit run app.py
```

Your browser will automatically open to `http://localhost:8501`

---

## 📖 Dashboard Walkthrough

### Section 1: Market Data & Model Validation

1. **Enter a ticker symbol** in the sidebar (e.g., `SPY`, `AAPL`, `MSFT`)

2. **Click "Fetch Market Data"** to load:
   - Current spot price
   - Risk-free rate
   - Historical volatility
   - Available expiry dates

3. **Select an expiry date** and click "Load Options Chain"

4. **Explore the results:**
   - Summary statistics (Mean Error, RMSE, R²)
   - Volatility smile chart (shows market skew)
   - Pricing error distribution
   - Mispricing scanner

**What to look for:**
- Volatility smile shape: OTM puts typically have higher IV (demand for protection)
- Pricing errors by moneyness: BS is most accurate for ATM options
- Mispriced options: Large deviations from theoretical value

---

### Section 2: Strategy Builder & Analyzer

1. **Choose a strategy** from the dropdown:
   - Bull Call Spread (bullish, limited risk/reward)
   - Long Straddle (volatility play, expects big move)
   - Iron Condor (range-bound, high probability)
   - etc.

2. **Set parameters:**
   - Volatility (use historical vol as starting point)
   - Days to expiry
   - Strike prices
   - Option prices

3. **Click "Create Strategy"** to analyze:
   - Initial cost and max profit/loss
   - Breakeven points
   - Probability of profit
   - Portfolio Greeks

4. **Study the P&L diagram:**
   - X-axis: Spot price at expiration
   - Y-axis: Profit/Loss
   - Green dotted lines: Breakevens
   - Red dotted line: Current spot

**Strategy Selection Tips:**
- **Bullish:** Bull Call Spread (defined risk)
- **Bearish:** Bear Put Spread (defined risk)
- **High volatility expected:** Long Straddle
- **Low volatility expected:** Iron Condor (sell premium)
- **Neutral:** Butterfly Spread

---

### Section 3: Risk Analytics & Stress Testing

#### Tab 1: Monte Carlo VaR

1. **Click "Run Monte Carlo Simulation"**
   - Simulates 10,000 price paths
   - Calculates P&L distribution

2. **Review risk metrics:**
   - **95% VaR:** "95% confident loss won't exceed this amount"
   - **95% CVaR:** "Average loss in worst 5% scenarios"
   - **Prob of Profit:** Likelihood of positive return

3. **Interpret the distribution:**
   - Shape: Normal, skewed, or fat-tailed?
   - Peak: Most likely outcome
   - Tails: Extreme scenarios

#### Tab 2: Sensitivity Analysis

1. **Click "Generate P&L Surface"**
   - Creates 3D plot of P&L vs (Spot, Volatility)
   - Shows how strategy performs under different conditions

2. **Review Time Decay Analysis:**
   - See how P&L changes over time (Theta effect)
   - Useful for strategies that benefit from time decay (e.g., Iron Condor)

#### Tab 3: Stress Testing

- **Pre-defined scenarios:**
  - Market crash (-20%)
  - Market rally (+20%)
  - Vol spike (+100%)
  - Vol crush (-50%)
  - Time decay (7 days, 30 days)

- **Tornado chart:** Shows which factor has biggest impact

**Risk Management Insights:**
- If VaR is too high → reduce position size or hedge
- If sensitive to vol → consider strategies with lower Vega
- If negative Theta → position will lose value over time

---

## 💡 Example Analysis: SPY Bull Call Spread

### Setup
```
Ticker: SPY
Current Price: $475
Volatility: 18%
Days to Expiry: 30

Strategy: Bull Call Spread
Buy 475 Call @ $8
Sell 485 Call @ $4
Net Cost: $4 (debit)
```

### Analysis Results

**Metrics:**
- Max Profit: $6 (150% return)
- Max Loss: $4 (100% loss)
- Breakeven: $479
- Prob of Profit: 55%

**Greeks:**
- Delta: 0.42 (42% stock exposure)
- Theta: -0.03 ($3/day time decay)
- Vega: 0.12 (moderate vol sensitivity)

**Monte Carlo VaR:**
- 95% VaR: $3.50
- 95% CVaR: $3.90
- Mean P&L: $0.80

**Interpretation:**
- Moderately bullish strategy
- Small time decay (low Theta)
- Performs well if SPY rises to $485+ by expiry
- Risk is well-defined (max $4 loss)
- 95% confident won't lose more than $3.50

---

## 🎯 Key Metrics Explained

### Model Validation Metrics

| Metric | What It Means | Good Value |
|--------|---------------|------------|
| **Mean Error** | Average deviation from market | Close to 0% |
| **RMSE** | Root mean square error | < 10% |
| **R²** | How well BS explains market prices | > 0.90 |
| **MAE** | Average absolute error | < 8% |

### Greeks

| Greek | Measures | Example |
|-------|----------|---------|
| **Delta** | Price change per $1 stock move | Delta = 0.50 → $0.50 gain if stock +$1 |
| **Gamma** | Delta change per $1 stock move | Gamma = 0.05 → Delta increases by 0.05 |
| **Vega** | Price change per 1% vol increase | Vega = 0.20 → $20 gain if vol +1% |
| **Theta** | Price change per day | Theta = -0.10 → -$10 per day |
| **Rho** | Price change per 1% rate increase | Rho = 0.15 → $15 gain if rates +1% |

### Risk Metrics

| Metric | What It Means | Interpretation |
|--------|---------------|----------------|
| **VaR (95%)** | Loss threshold (95% confidence) | "95% sure loss won't exceed this" |
| **CVaR (95%)** | Average loss in worst 5% | "If things go bad, expect this loss" |
| **Sharpe Ratio** | Return per unit of risk | > 1.0 is good, > 2.0 is excellent |
| **Max Drawdown** | Largest peak-to-trough decline | Lower is better |

---

## 🐛 Troubleshooting

### "Could not fetch price for TICKER"
- Check internet connection
- Verify ticker symbol is correct
- Try a major index like SPY or QQQ

### "No options available for TICKER"
- Not all stocks have liquid options
- Use major stocks/ETFs: SPY, QQQ, AAPL, MSFT, TSLA

### "Could not calculate implied volatility"
- Option might be illiquid (wide bid-ask spread)
- Price might be below intrinsic value
- Try filtering with higher volume threshold

### Dashboard is slow
- Loading options chains can take 10-30 seconds
- Monte Carlo simulations take 5-10 seconds
- First load is always slower (data fetching)

---

## 📊 Best Practices

### For Model Validation
1. Use **liquid options** (volume > 100, tight spreads)
2. Focus on **near-term expiries** (30-90 days)
3. Compare **calls vs puts** separately
4. Look for **systematic biases** (e.g., OTM put underpricing)

### For Strategy Analysis
1. **Start simple:** Single spreads before complex strategies
2. **Check Greeks:** Understand your exposures
3. **Stress test:** See how strategy performs in extreme scenarios
4. **Compare alternatives:** Bull call spread vs just buying calls

### For Risk Management
1. **Always know max loss** before entering a position
2. **Size positions** based on VaR (don't risk more than X% of capital)
3. **Hedge tail risk** if CVaR is too high
4. **Monitor Theta:** Time decay works for or against you

---

## 🎓 Learning Path

### Beginner
1. Price single options (calls/puts)
2. Understand Greeks (Delta, Gamma)
3. Try simple strategies (Bull Call Spread)

### Intermediate
4. Analyze volatility smile
5. Implement Iron Condor
6. Calculate VaR for strategies

### Advanced
7. Perform statistical analysis with confidence intervals
8. Build custom strategies
9. Optimize strategies using Sharpe ratio
10. Backtest with historical data

---

## 🚀 Next Steps

1. **Experiment with different tickers** (SPY, QQQ, AAPL, TSLA)
2. **Try all strategy types** to understand their characteristics
3. **Compare theoretical vs market prices** for different expiries
4. **Stress test your favorite strategy** under various scenarios
5. **Document your findings** for interview talking points

---

## 📚 Further Reading

- **Options Theory:** Hull's "Options, Futures, and Other Derivatives"
- **Greeks:** Google "Option Greeks visualization"
- **Volatility Smile:** Research implied vs historical volatility
- **Risk Management:** VaR and CVaR methodologies

---

**Questions or Issues?** Check the main README.md or create an issue on GitHub.

**Happy Trading!** 📈

