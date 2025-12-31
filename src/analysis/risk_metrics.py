"""Risk metrics calculation including Sharpe ratio and advanced metrics."""

import numpy as np
import pandas as pd
from typing import Optional, Tuple
from datetime import datetime, timedelta


class RiskMetricsCalculator:
    """Calculate various risk metrics for options strategies."""
    
    def __init__(self, risk_free_rate: float = 0.045):
        """
        Initialize risk metrics calculator.
        
        Parameters:
        -----------
        risk_free_rate : float
            Annual risk-free rate
        """
        self.risk_free_rate = risk_free_rate
    
    def calculate_sharpe_ratio(
        self,
        returns: np.ndarray,
        annualize: bool = True,
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate Sharpe ratio.
        
        Parameters:
        -----------
        returns : np.ndarray
            Array of returns
        annualize : bool
            Whether to annualize the ratio
        periods_per_year : int
            Number of periods per year (252 for daily, 12 for monthly)
        
        Returns:
        --------
        float : Sharpe ratio
        """
        if len(returns) < 2:
            return np.nan
        
        mean_return = np.mean(returns)
        std_return = np.std(returns, ddof=1)
        
        if std_return == 0:
            return np.nan
        
        sharpe = (mean_return - self.risk_free_rate / periods_per_year) / std_return
        
        if annualize:
            sharpe *= np.sqrt(periods_per_year)
        
        return sharpe
    
    def calculate_sortino_ratio(
        self,
        returns: np.ndarray,
        annualize: bool = True,
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate Sortino ratio (uses downside deviation).
        
        Parameters:
        -----------
        returns : np.ndarray
            Array of returns
        annualize : bool
            Whether to annualize the ratio
        periods_per_year : int
            Number of periods per year
        
        Returns:
        --------
        float : Sortino ratio
        """
        if len(returns) < 2:
            return np.nan
        
        mean_return = np.mean(returns)
        
        # Downside deviation (only negative returns)
        downside_returns = returns[returns < 0]
        if len(downside_returns) == 0:
            return np.inf  # No downside
        
        downside_std = np.std(downside_returns, ddof=1)
        
        if downside_std == 0:
            return np.nan
        
        sortino = (mean_return - self.risk_free_rate / periods_per_year) / downside_std
        
        if annualize:
            sortino *= np.sqrt(periods_per_year)
        
        return sortino
    
    def calculate_max_drawdown(
        self,
        cumulative_returns: np.ndarray
    ) -> Tuple[float, int, int]:
        """
        Calculate maximum drawdown.
        
        Parameters:
        -----------
        cumulative_returns : np.ndarray
            Cumulative returns over time
        
        Returns:
        --------
        tuple : (max_drawdown, peak_idx, trough_idx)
        """
        cumulative_wealth = 1 + cumulative_returns
        running_max = np.maximum.accumulate(cumulative_wealth)
        drawdown = (cumulative_wealth - running_max) / running_max
        
        max_dd = np.min(drawdown)
        trough_idx = np.argmin(drawdown)
        peak_idx = np.argmax(cumulative_wealth[:trough_idx + 1])
        
        return abs(max_dd), peak_idx, trough_idx
    
    def calculate_calmar_ratio(
        self,
        returns: np.ndarray,
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate Calmar ratio (annualized return / max drawdown).
        
        Parameters:
        -----------
        returns : np.ndarray
            Array of returns
        periods_per_year : int
            Number of periods per year
        
        Returns:
        --------
        float : Calmar ratio
        """
        if len(returns) < 2:
            return np.nan
        
        annualized_return = np.mean(returns) * periods_per_year
        
        cumulative_returns = np.cumsum(returns)
        max_dd, _, _ = self.calculate_max_drawdown(cumulative_returns)
        
        if max_dd == 0:
            return np.inf
        
        return annualized_return / max_dd
    
    def calculate_information_ratio(
        self,
        strategy_returns: np.ndarray,
        benchmark_returns: np.ndarray,
        annualize: bool = True,
        periods_per_year: int = 252
    ) -> float:
        """
        Calculate information ratio.
        
        Parameters:
        -----------
        strategy_returns : np.ndarray
            Strategy returns
        benchmark_returns : np.ndarray
            Benchmark returns
        annualize : bool
            Whether to annualize the ratio
        periods_per_year : int
            Number of periods per year
        
        Returns:
        --------
        float : Information ratio
        """
        if len(strategy_returns) != len(benchmark_returns):
            raise ValueError("Strategy and benchmark returns must have same length")
        
        excess_returns = strategy_returns - benchmark_returns
        
        if len(excess_returns) < 2:
            return np.nan
        
        mean_excess = np.mean(excess_returns)
        tracking_error = np.std(excess_returns, ddof=1)
        
        if tracking_error == 0:
            return np.nan
        
        ir = mean_excess / tracking_error
        
        if annualize:
            ir *= np.sqrt(periods_per_year)
        
        return ir
    
    def calculate_historical_strategy_returns(
        self,
        historical_prices: pd.DataFrame,
        strategy
    ) -> np.ndarray:
        """
        Calculate historical returns for a strategy (simplified).
        
        This is a simplified approach that assumes the strategy
        would have been held over the historical period.
        
        Parameters:
        -----------
        historical_prices : pd.DataFrame
            Historical price data with 'Close' column
        strategy : OptionsStrategy
            Strategy to analyze
        
        Returns:
        --------
        np.ndarray : Estimated historical returns
        """
        # Calculate underlying returns
        prices = historical_prices['Close'].values
        returns = np.diff(prices) / prices[:-1]
        
        # Get strategy greeks
        greeks = strategy.get_portfolio_greeks()
        delta = greeks['delta']
        gamma = greeks['gamma']
        theta = greeks['theta']
        
        # Approximate strategy returns using Greeks
        # This is a simplification; true replication requires repricing
        
        strategy_returns = []
        for i, ret in enumerate(returns):
            # Delta P&L
            delta_pnl = delta * prices[i] * ret
            
            # Gamma P&L (second-order)
            gamma_pnl = 0.5 * gamma * prices[i] * (ret ** 2) * prices[i]
            
            # Theta P&L (time decay, per day)
            theta_pnl = theta
            
            # Total P&L relative to initial cost
            initial_cost = strategy.get_initial_cost()
            if initial_cost != 0:
                total_return = (delta_pnl + gamma_pnl + theta_pnl) / abs(initial_cost)
            else:
                total_return = 0
            
            strategy_returns.append(total_return)
        
        return np.array(strategy_returns)
    
    def calculate_strategy_metrics(
        self,
        strategy,
        historical_prices: pd.DataFrame
    ) -> dict:
        """
        Calculate comprehensive risk metrics for a strategy.
        
        Parameters:
        -----------
        strategy : OptionsStrategy
            Strategy to analyze
        historical_prices : pd.DataFrame
            Historical price data
        
        Returns:
        --------
        dict : Dictionary of risk metrics
        """
        # Calculate strategy returns
        strategy_returns = self.calculate_historical_strategy_returns(
            historical_prices, strategy
        )
        
        if len(strategy_returns) < 2:
            return {}
        
        # Calculate metrics
        sharpe = self.calculate_sharpe_ratio(strategy_returns)
        sortino = self.calculate_sortino_ratio(strategy_returns)
        
        cumulative_returns = np.cumsum(strategy_returns)
        max_dd, peak_idx, trough_idx = self.calculate_max_drawdown(cumulative_returns)
        
        calmar = self.calculate_calmar_ratio(strategy_returns)
        
        # Additional metrics
        win_rate = np.mean(strategy_returns > 0)
        avg_win = np.mean(strategy_returns[strategy_returns > 0]) if np.any(strategy_returns > 0) else 0
        avg_loss = np.mean(strategy_returns[strategy_returns < 0]) if np.any(strategy_returns < 0) else 0
        
        profit_factor = abs(avg_win * win_rate / (avg_loss * (1 - win_rate))) \
                       if avg_loss != 0 and win_rate != 1 else np.inf
        
        return {
            'sharpe_ratio': sharpe,
            'sortino_ratio': sortino,
            'max_drawdown': max_dd,
            'calmar_ratio': calmar,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'annualized_return': np.mean(strategy_returns) * 252,
            'annualized_volatility': np.std(strategy_returns) * np.sqrt(252),
            'total_return': cumulative_returns[-1] if len(cumulative_returns) > 0 else 0
        }
    
    def compare_strategies(
        self,
        strategies_dict: dict,
        historical_prices: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Compare multiple strategies.
        
        Parameters:
        -----------
        strategies_dict : dict
            Dictionary of {strategy_name: strategy_object}
        historical_prices : pd.DataFrame
            Historical price data
        
        Returns:
        --------
        pd.DataFrame : Comparison table
        """
        results = {}
        
        for name, strategy in strategies_dict.items():
            metrics = self.calculate_strategy_metrics(strategy, historical_prices)
            results[name] = metrics
        
        return pd.DataFrame(results).T

