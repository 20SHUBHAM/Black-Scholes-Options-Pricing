"""Streamlit dashboard for Black-Scholes Model Validator."""

import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# Import our modules
from src.models.black_scholes import EuropeanCall, EuropeanPut, verify_put_call_parity
from src.models.strategies import (
    create_bull_call_spread, create_bear_put_spread,
    create_long_straddle, create_iron_condor, create_butterfly_spread,
    OptionsStrategy, OptionLeg
)
from src.market.data_fetcher import MarketDataFetcher
from src.market.implied_vol import calculate_iv_for_chain
from src.analysis.model_comparison import ModelComparison
from src.analysis.monte_carlo import MonteCarloSimulator
from src.analysis.risk_metrics import RiskMetricsCalculator
from src.analysis.sensitivity import SensitivityAnalyzer
import config

# Page config
st.set_page_config(
    page_title="Black-Scholes Model Validator",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .section-header {
        font-size: 1.8rem;
        font-weight: 600;
        color: #2c3e50;
        margin-top: 2rem;
        margin-bottom: 1rem;
        border-bottom: 2px solid #1f77b4;
        padding-bottom: 0.5rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown('<p class="main-header">📈 Black-Scholes Model Validator & Strategy Analyzer</p>', 
            unsafe_allow_html=True)
st.markdown("*Compare theoretical prices with real market data, analyze strategies, and perform risk analysis*")

# Sidebar
with st.sidebar:
    st.image("https://via.placeholder.com/300x100/1f77b4/ffffff?text=BS+Validator", use_container_width=True)
    
    st.markdown("### 🎯 Navigation")
    section = st.radio(
        "Select Analysis Section:",
        ["📊 Market Data & Model Validation",
         "🎲 Strategy Builder & Analyzer", 
         "⚡ Risk Analytics & Stress Testing"],
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    st.markdown("### ⚙️ Settings")
    
    ticker = st.text_input("Ticker Symbol", value="SPY", help="Enter stock ticker (e.g., SPY, AAPL)")
    
    # Fetch data button
    if st.button("🔄 Fetch Market Data", type="primary", use_container_width=True):
        with st.spinner("Fetching market data..."):
            try:
                st.session_state.fetcher = MarketDataFetcher(ticker)
                st.session_state.spot_price = st.session_state.fetcher.get_current_price()
                st.session_state.risk_free_rate = st.session_state.fetcher.get_risk_free_rate()
                st.session_state.dividend_yield = st.session_state.fetcher.get_dividend_yield()
                st.session_state.expiry_dates = st.session_state.fetcher.get_all_expiry_dates()
                st.session_state.historical_vol = st.session_state.fetcher.calculate_historical_volatility()
                st.success(f"✅ Data fetched for {ticker}")
            except Exception as e:
                st.error(f"Error fetching data: {str(e)}")
    
    # Display current data
    if 'spot_price' in st.session_state:
        st.markdown("#### Current Market Data")
        st.metric("Spot Price", f"${st.session_state.spot_price:.2f}")
        st.metric("Risk-Free Rate", f"{st.session_state.risk_free_rate * 100:.2f}%")
        st.metric("Historical Vol", f"{st.session_state.historical_vol * 100:.1f}%")


# Main content based on section
if section == "📊 Market Data & Model Validation":
    st.markdown('<p class="section-header">📊 Section 1: Market Data & Model Validation</p>', 
                unsafe_allow_html=True)
    
    if 'spot_price' not in st.session_state:
        st.warning("⚠️ Please fetch market data using the sidebar first.")
    else:
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown("#### Select Options Chain")
            if 'expiry_dates' in st.session_state:
                selected_expiry = st.selectbox(
                    "Expiry Date",
                    st.session_state.expiry_dates,
                    index=0
                )
                
                if st.button("Load Options Chain"):
                    with st.spinner("Loading options chain..."):
                        try:
                            # Fetch options chain
                            options_df = st.session_state.fetcher.get_options_chain(selected_expiry)
                            
                            # Filter for liquid options
                            liquid_options = st.session_state.fetcher.filter_liquid_options(
                                options_df, min_volume=5, max_spread_pct=0.15
                            )
                            
                            # Calculate implied volatility
                            options_with_iv = calculate_iv_for_chain(
                                liquid_options,
                                st.session_state.spot_price,
                                st.session_state.risk_free_rate,
                                st.session_state.dividend_yield
                            )
                            
                            st.session_state.options_df = options_with_iv
                            
                            # Create model comparison
                            st.session_state.model_comp = ModelComparison(
                                options_with_iv,
                                st.session_state.spot_price,
                                st.session_state.risk_free_rate,
                                st.session_state.dividend_yield
                            )
                            
                            st.success(f"✅ Loaded {len(options_with_iv)} options")
                        except Exception as e:
                            st.error(f"Error loading options: {str(e)}")
        
        with col2:
            if 'model_comp' in st.session_state:
                st.markdown("#### Summary Statistics")
                stats = st.session_state.model_comp.get_summary_statistics()
                
                if stats:
                    col_a, col_b, col_c = st.columns(3)
                    col_a.metric("Mean Error", f"{stats['mean_error_pct']:.2f}%")
                    col_b.metric("RMSE", f"{stats['rmse_pct']:.2f}%")
                    col_c.metric("R²", f"{st.session_state.model_comp.calculate_r_squared():.4f}")
                    
                    col_d, col_e, col_f = st.columns(3)
                    col_d.metric("MAE", f"{stats['mae_pct']:.2f}%")
                    col_e.metric("Std Error", f"{stats['std_error_pct']:.2f}%")
                    col_f.metric("N Options", f"{stats['n_options']}")
        
        # Volatility Smile
        if 'model_comp' in st.session_state:
            st.markdown("#### Volatility Smile Analysis")
            
            smile_data = st.session_state.model_comp.get_volatility_smile_data()
            
            if len(smile_data) > 0:
                fig = go.Figure()
                
                calls = smile_data[smile_data['type'] == 'call']
                puts = smile_data[smile_data['type'] == 'put']
                
                fig.add_trace(go.Scatter(
                    x=calls['moneyness'], y=calls['implied_vol'] * 100,
                    mode='markers+lines', name='Calls',
                    marker=dict(size=8, color=config.COLOR_CALL)
                ))
                
                fig.add_trace(go.Scatter(
                    x=puts['moneyness'], y=puts['implied_vol'] * 100,
                    mode='markers+lines', name='Puts',
                    marker=dict(size=8, color=config.COLOR_PUT)
                ))
                
                fig.update_layout(
                    title="Implied Volatility Smile",
                    xaxis_title="Moneyness (Strike / Spot)",
                    yaxis_title="Implied Volatility (%)",
                    template=config.PLOTLY_TEMPLATE,
                    hovermode='closest'
                )
                
                st.plotly_chart(fig, use_container_width=True)
            
            # Pricing Error Distribution
            st.markdown("#### Pricing Error Distribution")
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                clean_errors = st.session_state.model_comp.options_df['price_error_pct'].dropna()
                
                fig = go.Figure()
                fig.add_trace(go.Histogram(
                    x=clean_errors,
                    nbinsx=30,
                    name='Error Distribution',
                    marker_color=config.COLOR_CALL
                ))
                
                fig.add_vline(x=0, line_dash="dash", line_color="red", 
                            annotation_text="Perfect Model")
                
                fig.update_layout(
                    title="BS Pricing Error Distribution",
                    xaxis_title="Error (%)",
                    yaxis_title="Frequency",
                    template=config.PLOTLY_TEMPLATE
                )
                
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("**Error by Moneyness**")
                stats_by_moneyness = st.session_state.model_comp.get_statistics_by_moneyness()
                st.dataframe(stats_by_moneyness.style.format("{:.2f}"), use_container_width=True)
                
                st.markdown("**Error by Type**")
                stats_by_type = st.session_state.model_comp.get_statistics_by_type()
                st.dataframe(stats_by_type.style.format("{:.2f}"), use_container_width=True)
            
            # Mispricing Detection
            st.markdown("#### 🔍 Mispricing Scanner")
            
            threshold = st.slider("Mispricing Threshold (%)", 3.0, 15.0, 5.0, 0.5)
            mispriced = st.session_state.model_comp.detect_mispricing(threshold_pct=threshold)
            
            if len(mispriced) > 0:
                st.markdown(f"**Found {len(mispriced)} potentially mispriced options:**")
                st.dataframe(
                    mispriced.style.format({
                        'mid_price': '${:.2f}',
                        'bs_price': '${:.2f}',
                        'price_error_pct': '{:.2f}%',
                        'implied_vol': '{:.2%}'
                    }),
                    use_container_width=True
                )
            else:
                st.info(f"No significant mispricing detected (threshold: {threshold}%)")


elif section == "🎲 Strategy Builder & Analyzer":
    st.markdown('<p class="section-header">🎲 Section 2: Strategy Builder & Analyzer</p>', 
                unsafe_allow_html=True)
    
    if 'spot_price' not in st.session_state:
        st.warning("⚠️ Please fetch market data using the sidebar first.")
    else:
        # Strategy selection
        strategy_type = st.selectbox(
            "Select Strategy",
            ["Bull Call Spread", "Bear Put Spread", "Long Straddle", "Iron Condor", "Butterfly Spread"]
        )
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown("#### Strategy Parameters")
            
            volatility = st.slider("Volatility (%)", 10.0, 100.0, 
                                  st.session_state.get('historical_vol', 0.30) * 100, 1.0) / 100
            time_to_maturity = st.slider("Days to Expiry", 1, 365, 30) / 365
            
            # Strategy-specific inputs
            if strategy_type == "Bull Call Spread":
                long_strike = st.number_input("Long Call Strike", value=st.session_state.spot_price * 0.98)
                short_strike = st.number_input("Short Call Strike", value=st.session_state.spot_price * 1.02)
                long_price = st.number_input("Long Call Price", value=5.0)
                short_price = st.number_input("Short Call Price", value=3.0)
                
                if st.button("Create Strategy"):
                    strategy = create_bull_call_spread(
                        long_strike, short_strike, long_price, short_price,
                        st.session_state.spot_price, time_to_maturity,
                        st.session_state.risk_free_rate, volatility,
                        st.session_state.dividend_yield
                    )
                    st.session_state.strategy = strategy
            
            elif strategy_type == "Long Straddle":
                strike = st.number_input("Strike (ATM)", value=st.session_state.spot_price)
                call_price = st.number_input("Call Price", value=5.0)
                put_price = st.number_input("Put Price", value=5.0)
                
                if st.button("Create Strategy"):
                    strategy = create_long_straddle(
                        strike, call_price, put_price,
                        st.session_state.spot_price, time_to_maturity,
                        st.session_state.risk_free_rate, volatility,
                        st.session_state.dividend_yield
                    )
                    st.session_state.strategy = strategy
        
        with col2:
            if 'strategy' in st.session_state:
                st.markdown("#### Strategy Metrics")
                
                strategy = st.session_state.strategy
                
                col_a, col_b, col_c = st.columns(3)
                col_a.metric("Initial Cost", f"${strategy.get_initial_cost():.2f}")
                
                max_profit = strategy.get_max_profit()
                col_b.metric("Max Profit", f"${max_profit:.2f}" if max_profit != np.inf else "Unlimited")
                
                max_loss = strategy.get_max_loss()
                col_c.metric("Max Loss", f"${max_loss:.2f}" if max_loss != np.inf else "Unlimited")
                
                breakevens = strategy.get_breakeven_points()
                if breakevens:
                    st.write(f"**Breakeven Points:** {', '.join([f'${be:.2f}' for be in breakevens])}")
                
                prob_profit = strategy.get_probability_of_profit()
                st.progress(prob_profit, text=f"Probability of Profit: {prob_profit * 100:.1f}%")
                
                # Greeks
                st.markdown("#### Portfolio Greeks")
                greeks = strategy.get_portfolio_greeks()
                
                greeks_df = pd.DataFrame([greeks]).T
                greeks_df.columns = ['Value']
                st.dataframe(greeks_df.style.format("{:.4f}"), use_container_width=True)
        
        # P&L Diagram
        if 'strategy' in st.session_state:
            st.markdown("#### P&L Diagram")
            
            strategy = st.session_state.strategy
            spot_range = np.linspace(
                st.session_state.spot_price * 0.7,
                st.session_state.spot_price * 1.3,
                200
            )
            
            pnl = strategy.calculate_pnl_at_expiry(spot_range)
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=spot_range, y=pnl,
                mode='lines', name='P&L',
                line=dict(color=config.COLOR_CALL, width=3)
            ))
            
            fig.add_hline(y=0, line_dash="dash", line_color="gray")
            fig.add_vline(x=st.session_state.spot_price, line_dash="dot", 
                         line_color="red", annotation_text="Current Spot")
            
            # Mark breakevens
            for be in strategy.get_breakeven_points():
                fig.add_vline(x=be, line_dash="dot", line_color="green")
            
            fig.update_layout(
                title=f"{strategy.name} - P&L at Expiration",
                xaxis_title="Spot Price ($)",
                yaxis_title="Profit/Loss ($)",
                template=config.PLOTLY_TEMPLATE,
                hovermode='x'
            )
            
            st.plotly_chart(fig, use_container_width=True)


elif section == "⚡ Risk Analytics & Stress Testing":
    st.markdown('<p class="section-header">⚡ Section 3: Risk Analytics & Stress Testing</p>', 
                unsafe_allow_html=True)
    
    if 'strategy' not in st.session_state:
        st.warning("⚠️ Please create a strategy in Section 2 first.")
    else:
        strategy = st.session_state.strategy
        
        tab1, tab2, tab3 = st.tabs(["📉 Monte Carlo VaR", "📊 Sensitivity Analysis", "💥 Stress Testing"])
        
        with tab1:
            st.markdown("#### Monte Carlo Value-at-Risk Analysis")
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                if st.button("Run Monte Carlo Simulation"):
                    with st.spinner("Running 10,000 simulations..."):
                        mc_sim = MonteCarloSimulator(
                            st.session_state.spot_price,
                            st.session_state.get('historical_vol', 0.3),
                            st.session_state.risk_free_rate,
                            st.session_state.dividend_yield
                        )
                        
                        pnl_dist = mc_sim.simulate_strategy_pnl(strategy, strategy.T)
                        stats = mc_sim.get_distribution_statistics(pnl_dist)
                        
                        st.session_state.mc_pnl = pnl_dist
                        st.session_state.mc_stats = stats
                
                if 'mc_pnl' in st.session_state:
                    fig = go.Figure()
                    fig.add_trace(go.Histogram(
                        x=st.session_state.mc_pnl,
                        nbinsx=50,
                        name='P&L Distribution',
                        marker_color=config.COLOR_CALL
                    ))
                    
                    # Mark VaR
                    var_95 = st.session_state.mc_stats['var_95']
                    fig.add_vline(x=-var_95, line_dash="dash", line_color="red",
                                 annotation_text=f"95% VaR: ${var_95:.2f}")
                    
                    fig.update_layout(
                        title="Monte Carlo P&L Distribution",
                        xaxis_title="P&L ($)",
                        yaxis_title="Frequency",
                        template=config.PLOTLY_TEMPLATE
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                if 'mc_stats' in st.session_state:
                    st.markdown("**Risk Metrics**")
                    stats = st.session_state.mc_stats
                    
                    st.metric("95% VaR", f"${stats['var_95']:.2f}")
                    st.metric("95% CVaR", f"${stats['cvar_95']:.2f}")
                    st.metric("Mean P&L", f"${stats['mean']:.2f}")
                    st.metric("Std Dev", f"${stats['std']:.2f}")
                    st.metric("Prob of Profit", f"{stats['prob_profit'] * 100:.1f}%")
                    
                    st.markdown("**Percentiles**")
                    st.write(f"5th: ${stats['percentile_5']:.2f}")
                    st.write(f"25th: ${stats['percentile_25']:.2f}")
                    st.write(f"75th: ${stats['percentile_75']:.2f}")
                    st.write(f"95th: ${stats['percentile_95']:.2f}")
        
        with tab2:
            st.markdown("#### Sensitivity Analysis")
            
            analyzer = SensitivityAnalyzer(strategy)
            
            # Spot vs Vol surface
            if st.button("Generate P&L Surface"):
                with st.spinner("Calculating P&L surface..."):
                    spot_grid, vol_grid, pnl_surface = analyzer.create_pnl_surface(
                        (st.session_state.spot_price * 0.8, st.session_state.spot_price * 1.2),
                        (st.session_state.get('historical_vol', 0.3) * 0.5, 
                         st.session_state.get('historical_vol', 0.3) * 1.5)
                    )
                    
                    fig = go.Figure(data=[go.Surface(
                        x=spot_grid, y=vol_grid * 100, z=pnl_surface,
                        colorscale='RdYlGn', colorbar=dict(title="P&L ($)")
                    )])
                    
                    fig.update_layout(
                        title="P&L Surface (Spot vs Volatility)",
                        scene=dict(
                            xaxis_title="Spot Price ($)",
                            yaxis_title="Volatility (%)",
                            zaxis_title="P&L ($)"
                        ),
                        template=config.PLOTLY_TEMPLATE
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
            
            # Time decay
            st.markdown("#### Time Decay Analysis")
            days = np.array([0, 1, 7, 14, 21, 30])
            pnl_over_time = analyzer.time_decay_analysis(days)
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=days, y=pnl_over_time,
                mode='lines+markers',
                marker=dict(size=10),
                line=dict(width=3)
            ))
            
            fig.update_layout(
                title="Strategy P&L Over Time (Theta Decay)",
                xaxis_title="Days from Now",
                yaxis_title="P&L ($)",
                template=config.PLOTLY_TEMPLATE
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        with tab3:
            st.markdown("#### Stress Testing")
            
            scenarios = {
                'Base Case': {'spot_change': 0, 'vol_change': 0, 'days_passed': 0},
                'Market Crash (-20%)': {'spot_change': -0.20, 'vol_change': 0.50, 'days_passed': 0},
                'Market Rally (+20%)': {'spot_change': 0.20, 'vol_change': -0.30, 'days_passed': 0},
                'Vol Spike (+100%)': {'spot_change': 0, 'vol_change': 1.0, 'days_passed': 0},
                'Vol Crush (-50%)': {'spot_change': 0, 'vol_change': -0.50, 'days_passed': 0},
                '1 Week Time Decay': {'spot_change': 0, 'vol_change': 0, 'days_passed': 7},
                '1 Month Time Decay': {'spot_change': 0, 'vol_change': 0, 'days_passed': 30}
            }
            
            analyzer = SensitivityAnalyzer(strategy)
            results_df = analyzer.scenario_analysis(scenarios)
            
            st.dataframe(
                results_df.style.format({
                    'Spot Price': '${:.2f}',
                    'Volatility': '{:.2%}',
                    'P&L': '${:.2f}',
                    'Delta': '{:.4f}',
                    'Gamma': '{:.4f}',
                    'Vega': '{:.4f}',
                    'Theta': '{:.4f}'
                }),
                use_container_width=True
            )
            
            # Tornado chart
            fig = go.Figure(go.Bar(
                x=results_df['P&L'],
                y=results_df['Scenario'],
                orientation='h',
                marker=dict(
                    color=results_df['P&L'],
                    colorscale='RdYlGn',
                    showscale=True
                )
            ))
            
            fig.update_layout(
                title="Scenario Analysis - P&L Impact",
                xaxis_title="P&L ($)",
                yaxis_title="Scenario",
                template=config.PLOTLY_TEMPLATE
            )
            
            st.plotly_chart(fig, use_container_width=True)


# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #7f8c8d;'>
    <p><strong>Black-Scholes Model Validator</strong> | Built for Quantitative Finance Analysis</p>
    <p>⚠️ For educational purposes only. Not financial advice.</p>
</div>
""", unsafe_allow_html=True)

