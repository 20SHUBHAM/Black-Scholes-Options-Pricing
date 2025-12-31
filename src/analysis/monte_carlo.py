"""Monte Carlo simulation for options risk analysis."""

import numpy as np
from typing import Optional, Tuple
import config


class MonteCarloSimulator:
    """Monte Carlo simulator for options and strategies."""
    
    def __init__(
        self,
        spot_price: float,
        volatility: float,
        risk_free_rate: float,
        dividend_yield: float = 0.0,
        n_simulations: int = None,
        n_time_steps: int = None,
        random_seed: Optional[int] = 42
    ):
        """
        Initialize Monte Carlo simulator.
        
        Parameters:
        -----------
        spot_price : float
            Current spot price
        volatility : float
            Annualized volatility
        risk_free_rate : float
            Risk-free rate
        dividend_yield : float, optional
            Dividend yield
        n_simulations : int, optional
            Number of simulations (default from config)
        n_time_steps : int, optional
            Number of time steps (default from config)
        random_seed : int, optional
            Random seed for reproducibility
        """
        self.S0 = spot_price
        self.sigma = volatility
        self.r = risk_free_rate
        self.q = dividend_yield
        
        self.n_simulations = n_simulations or config.MC_SIMULATIONS
        self.n_time_steps = n_time_steps or config.MC_TIME_STEPS
        
        self.rng = np.random.default_rng(random_seed)
        self.simulated_paths = None
    
    def simulate_gbm_paths(self, time_horizon: float) -> np.ndarray:
        """
        Simulate stock price paths using Geometric Brownian Motion.
        
        Parameters:
        -----------
        time_horizon : float
            Time horizon in years
        
        Returns:
        --------
        np.ndarray : Shape (n_simulations, n_time_steps + 1) with simulated paths
        """
        dt = time_horizon / self.n_time_steps
        
        # Initialize paths array
        paths = np.zeros((self.n_simulations, self.n_time_steps + 1))
        paths[:, 0] = self.S0
        
        # Generate random shocks
        Z = self.rng.standard_normal((self.n_simulations, self.n_time_steps))
        
        # Calculate drift and diffusion
        drift = (self.r - self.q - 0.5 * self.sigma ** 2) * dt
        diffusion = self.sigma * np.sqrt(dt)
        
        # Simulate paths
        for t in range(1, self.n_time_steps + 1):
            paths[:, t] = paths[:, t - 1] * np.exp(drift + diffusion * Z[:, t - 1])
        
        self.simulated_paths = paths
        return paths
    
    def simulate_terminal_prices(self, time_horizon: float) -> np.ndarray:
        """
        Simulate only terminal (final) prices.
        
        Parameters:
        -----------
        time_horizon : float
            Time horizon in years
        
        Returns:
        --------
        np.ndarray : Array of terminal prices (length n_simulations)
        """
        # More efficient: simulate only final prices
        Z = self.rng.standard_normal(self.n_simulations)
        
        drift = (self.r - self.q - 0.5 * self.sigma ** 2) * time_horizon
        diffusion = self.sigma * np.sqrt(time_horizon)
        
        terminal_prices = self.S0 * np.exp(drift + diffusion * Z)
        
        return terminal_prices
    
    def calculate_var(
        self,
        pnl_distribution: np.ndarray,
        confidence_level: float = 0.95
    ) -> float:
        """
        Calculate Value-at-Risk (VaR).
        
        Parameters:
        -----------
        pnl_distribution : np.ndarray
            Distribution of P&L values
        confidence_level : float
            Confidence level (default: 0.95)
        
        Returns:
        --------
        float : VaR value (positive number representing potential loss)
        """
        # VaR is the percentile of losses
        alpha = 1 - confidence_level
        var = -np.percentile(pnl_distribution, alpha * 100)
        
        return max(var, 0)  # VaR should be non-negative
    
    def calculate_cvar(
        self,
        pnl_distribution: np.ndarray,
        confidence_level: float = 0.95
    ) -> float:
        """
        Calculate Conditional Value-at-Risk (CVaR / Expected Shortfall).
        
        CVaR is the average loss in the worst (1-confidence_level)% of cases.
        
        Parameters:
        -----------
        pnl_distribution : np.ndarray
            Distribution of P&L values
        confidence_level : float
            Confidence level (default: 0.95)
        
        Returns:
        --------
        float : CVaR value (positive number representing potential loss)
        """
        alpha = 1 - confidence_level
        var_threshold = -self.calculate_var(pnl_distribution, confidence_level)
        
        # Average of losses beyond VaR
        tail_losses = pnl_distribution[pnl_distribution <= var_threshold]
        
        if len(tail_losses) == 0:
            return 0.0
        
        cvar = -np.mean(tail_losses)
        
        return max(cvar, 0)
    
    def simulate_strategy_pnl(
        self,
        strategy,
        time_horizon: float,
        use_terminal_only: bool = True
    ) -> np.ndarray:
        """
        Simulate P&L distribution for an options strategy.
        
        Parameters:
        -----------
        strategy : OptionsStrategy
            Strategy to simulate
        time_horizon : float
            Time horizon in years (e.g., until expiry)
        use_terminal_only : bool
            If True, simulate only terminal prices (faster)
        
        Returns:
        --------
        np.ndarray : Distribution of P&L values
        """
        if use_terminal_only:
            terminal_prices = self.simulate_terminal_prices(time_horizon)
        else:
            paths = self.simulate_gbm_paths(time_horizon)
            terminal_prices = paths[:, -1]
        
        # Calculate P&L for each simulated terminal price
        pnl_dist = strategy.calculate_pnl_at_expiry(terminal_prices)
        
        return pnl_dist
    
    def calculate_strategy_var_cvar(
        self,
        strategy,
        time_horizon: float,
        confidence_level: float = 0.95
    ) -> Tuple[float, float]:
        """
        Calculate VaR and CVaR for a strategy.
        
        Parameters:
        -----------
        strategy : OptionsStrategy
            Strategy to analyze
        time_horizon : float
            Time horizon in years
        confidence_level : float
            Confidence level
        
        Returns:
        --------
        tuple : (VaR, CVaR)
        """
        pnl_dist = self.simulate_strategy_pnl(strategy, time_horizon)
        
        var = self.calculate_var(pnl_dist, confidence_level)
        cvar = self.calculate_cvar(pnl_dist, confidence_level)
        
        return var, cvar
    
    def get_distribution_statistics(
        self,
        pnl_distribution: np.ndarray
    ) -> dict:
        """
        Calculate statistics of P&L distribution.
        
        Parameters:
        -----------
        pnl_distribution : np.ndarray
            Distribution of P&L values
        
        Returns:
        --------
        dict : Statistics (mean, std, percentiles, etc.)
        """
        return {
            'mean': np.mean(pnl_distribution),
            'median': np.median(pnl_distribution),
            'std': np.std(pnl_distribution),
            'min': np.min(pnl_distribution),
            'max': np.max(pnl_distribution),
            'percentile_5': np.percentile(pnl_distribution, 5),
            'percentile_25': np.percentile(pnl_distribution, 25),
            'percentile_75': np.percentile(pnl_distribution, 75),
            'percentile_95': np.percentile(pnl_distribution, 95),
            'var_95': self.calculate_var(pnl_distribution, 0.95),
            'cvar_95': self.calculate_cvar(pnl_distribution, 0.95),
            'prob_profit': np.mean(pnl_distribution > 0),
            'prob_loss': np.mean(pnl_distribution < 0)
        }
    
    def stress_test(
        self,
        strategy,
        scenarios: dict
    ) -> dict:
        """
        Perform stress testing on a strategy.
        
        Parameters:
        -----------
        strategy : OptionsStrategy
            Strategy to test
        scenarios : dict
            Dictionary of scenarios, e.g.:
            {
                'market_crash': {'spot_change': -0.20, 'vol_change': 0.50},
                'vol_spike': {'spot_change': 0.0, 'vol_change': 1.0}
            }
        
        Returns:
        --------
        dict : P&L for each scenario
        """
        results = {}
        
        for scenario_name, params in scenarios.items():
            # Apply scenario changes
            new_spot = self.S0 * (1 + params.get('spot_change', 0))
            new_vol = self.sigma * (1 + params.get('vol_change', 0))
            
            # Calculate P&L at new conditions
            # Note: This is approximate; for accuracy, should reprice each leg
            spot_pnl = strategy.calculate_pnl_at_expiry(np.array([new_spot]))[0]
            
            # Vega impact (approximate)
            greeks = strategy.get_portfolio_greeks()
            vol_pnl = greeks['vega'] * params.get('vol_change', 0) * self.sigma * 100
            
            total_pnl = spot_pnl + vol_pnl
            
            results[scenario_name] = {
                'spot_pnl': spot_pnl,
                'vol_pnl': vol_pnl,
                'total_pnl': total_pnl,
                'new_spot': new_spot,
                'new_vol': new_vol
            }
        
        return results

