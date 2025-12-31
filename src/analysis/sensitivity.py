"""Sensitivity analysis for options and strategies."""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple
from src.models.black_scholes import EuropeanCall, EuropeanPut


class SensitivityAnalyzer:
    """Perform sensitivity analysis on options and strategies."""
    
    def __init__(self, strategy=None):
        """
        Initialize sensitivity analyzer.
        
        Parameters:
        -----------
        strategy : OptionsStrategy, optional
            Strategy to analyze
        """
        self.strategy = strategy
    
    def spot_sensitivity(
        self,
        spot_prices: np.ndarray,
        metric: str = 'pnl'
    ) -> np.ndarray:
        """
        Calculate sensitivity to spot price changes.
        
        Parameters:
        -----------
        spot_prices : np.ndarray
            Array of spot prices to evaluate
        metric : str
            Metric to calculate ('pnl', 'delta', 'gamma', etc.)
        
        Returns:
        --------
        np.ndarray : Metric values at each spot price
        """
        if self.strategy is None:
            raise ValueError("Strategy must be set")
        
        if metric == 'pnl':
            return self.strategy.calculate_pnl_at_expiry(spot_prices)
        else:
            # For Greeks, need to recalculate at each spot
            results = []
            for spot in spot_prices:
                # Update strategy spot price
                original_spot = self.strategy.S
                self.strategy.S = spot
                
                greeks = self.strategy.get_portfolio_greeks()
                results.append(greeks.get(metric, 0))
                
                # Restore original
                self.strategy.S = original_spot
            
            return np.array(results)
    
    def volatility_sensitivity(
        self,
        volatilities: np.ndarray
    ) -> np.ndarray:
        """
        Calculate sensitivity to volatility changes (Vega profile).
        
        Parameters:
        -----------
        volatilities : np.ndarray
            Array of volatilities to evaluate
        
        Returns:
        --------
        np.ndarray : Strategy values at each volatility
        """
        if self.strategy is None:
            raise ValueError("Strategy must be set")
        
        results = []
        original_vol = self.strategy.sigma
        
        for vol in volatilities:
            self.strategy.sigma = vol
            
            # Calculate total strategy value
            total_value = 0
            for leg in self.strategy.legs:
                if leg.option_type == 'call':
                    option = EuropeanCall(
                        self.strategy.S, leg.strike, self.strategy.T,
                        self.strategy.r, vol, self.strategy.q
                    )
                else:
                    option = EuropeanPut(
                        self.strategy.S, leg.strike, self.strategy.T,
                        self.strategy.r, vol, self.strategy.q
                    )
                
                multiplier = 1 if leg.position == 'long' else -1
                total_value += multiplier * option.price() * leg.quantity
            
            results.append(total_value)
        
        # Restore original
        self.strategy.sigma = original_vol
        
        return np.array(results)
    
    def time_decay_analysis(
        self,
        days_array: np.ndarray
    ) -> np.ndarray:
        """
        Calculate time decay (Theta effect).
        
        Parameters:
        -----------
        days_array : np.ndarray
            Array of days from now (e.g., [0, 1, 7, 30])
        
        Returns:
        --------
        np.ndarray : Strategy values at each time point
        """
        if self.strategy is None:
            raise ValueError("Strategy must be set")
        
        results = []
        original_T = self.strategy.T
        
        for days in days_array:
            # Adjust time to maturity
            new_T = max(original_T - days / 365, 0)
            self.strategy.T = new_T
            
            if new_T == 0:
                # At expiration
                current_pnl = self.strategy.calculate_pnl_at_expiry(
                    np.array([self.strategy.S])
                )[0]
            else:
                # Calculate current value
                total_value = 0
                for leg in self.strategy.legs:
                    if leg.option_type == 'call':
                        option = EuropeanCall(
                            self.strategy.S, leg.strike, new_T,
                            self.strategy.r, self.strategy.sigma, self.strategy.q
                        )
                    else:
                        option = EuropeanPut(
                            self.strategy.S, leg.strike, new_T,
                            self.strategy.r, self.strategy.sigma, self.strategy.q
                        )
                    
                    multiplier = 1 if leg.position == 'long' else -1
                    total_value += multiplier * option.price() * leg.quantity
                
                current_pnl = total_value - self.strategy.get_initial_cost()
            
            results.append(current_pnl)
        
        # Restore original
        self.strategy.T = original_T
        
        return np.array(results)
    
    def create_pnl_surface(
        self,
        spot_range: Tuple[float, float],
        vol_range: Tuple[float, float],
        n_points: int = 50
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Create 2D P&L surface (Spot vs Volatility).
        
        Parameters:
        -----------
        spot_range : tuple
            (min_spot, max_spot)
        vol_range : tuple
            (min_vol, max_vol)
        n_points : int
            Number of points in each dimension
        
        Returns:
        --------
        tuple : (spot_grid, vol_grid, pnl_surface)
        """
        if self.strategy is None:
            raise ValueError("Strategy must be set")
        
        spots = np.linspace(spot_range[0], spot_range[1], n_points)
        vols = np.linspace(vol_range[0], vol_range[1], n_points)
        
        spot_grid, vol_grid = np.meshgrid(spots, vols)
        pnl_surface = np.zeros_like(spot_grid)
        
        original_spot = self.strategy.S
        original_vol = self.strategy.sigma
        
        for i in range(n_points):
            for j in range(n_points):
                self.strategy.S = spot_grid[i, j]
                self.strategy.sigma = vol_grid[i, j]
                
                # Calculate current value
                total_value = 0
                for leg in self.strategy.legs:
                    if leg.option_type == 'call':
                        option = EuropeanCall(
                            spot_grid[i, j], leg.strike, self.strategy.T,
                            self.strategy.r, vol_grid[i, j], self.strategy.q
                        )
                    else:
                        option = EuropeanPut(
                            spot_grid[i, j], leg.strike, self.strategy.T,
                            self.strategy.r, vol_grid[i, j], self.strategy.q
                        )
                    
                    multiplier = 1 if leg.position == 'long' else -1
                    total_value += multiplier * option.price() * leg.quantity
                
                pnl_surface[i, j] = total_value - self.strategy.get_initial_cost()
        
        # Restore originals
        self.strategy.S = original_spot
        self.strategy.sigma = original_vol
        
        return spot_grid, vol_grid, pnl_surface
    
    def scenario_analysis(
        self,
        scenarios: Dict[str, Dict[str, float]]
    ) -> pd.DataFrame:
        """
        Perform scenario analysis.
        
        Parameters:
        -----------
        scenarios : dict
            Dictionary of scenarios with changes, e.g.:
            {
                'Base': {'spot_change': 0, 'vol_change': 0},
                'Market Up': {'spot_change': 0.10, 'vol_change': -0.20},
                'Market Down': {'spot_change': -0.10, 'vol_change': 0.30}
            }
        
        Returns:
        --------
        pd.DataFrame : Scenario analysis results
        """
        if self.strategy is None:
            raise ValueError("Strategy must be set")
        
        results = []
        
        original_spot = self.strategy.S
        original_vol = self.strategy.sigma
        
        for scenario_name, changes in scenarios.items():
            # Apply changes
            new_spot = original_spot * (1 + changes.get('spot_change', 0))
            new_vol = original_vol * (1 + changes.get('vol_change', 0))
            new_days = changes.get('days_passed', 0)
            new_T = max(self.strategy.T - new_days / 365, 0)
            
            self.strategy.S = new_spot
            self.strategy.sigma = new_vol
            self.strategy.T = new_T
            
            # Calculate value
            if new_T == 0:
                pnl = self.strategy.calculate_pnl_at_expiry(np.array([new_spot]))[0]
                greeks = {k: 0.0 for k in ['delta', 'gamma', 'vega', 'theta', 'rho']}
            else:
                total_value = 0
                for leg in self.strategy.legs:
                    if leg.option_type == 'call':
                        option = EuropeanCall(
                            new_spot, leg.strike, new_T,
                            self.strategy.r, new_vol, self.strategy.q
                        )
                    else:
                        option = EuropeanPut(
                            new_spot, leg.strike, new_T,
                            self.strategy.r, new_vol, self.strategy.q
                        )
                    
                    multiplier = 1 if leg.position == 'long' else -1
                    total_value += multiplier * option.price() * leg.quantity
                
                pnl = total_value - self.strategy.get_initial_cost()
                greeks = self.strategy.get_portfolio_greeks()
            
            results.append({
                'Scenario': scenario_name,
                'Spot Price': new_spot,
                'Volatility': new_vol,
                'Days Passed': new_days,
                'P&L': pnl,
                'Delta': greeks['delta'],
                'Gamma': greeks['gamma'],
                'Vega': greeks['vega'],
                'Theta': greeks['theta']
            })
        
        # Restore originals
        self.strategy.S = original_spot
        self.strategy.sigma = original_vol
        
        return pd.DataFrame(results)
    
    def greeks_evolution(
        self,
        days_array: np.ndarray
    ) -> pd.DataFrame:
        """
        Track how Greeks evolve over time.
        
        Parameters:
        -----------
        days_array : np.ndarray
            Array of days from now
        
        Returns:
        --------
        pd.DataFrame : Greeks at each time point
        """
        if self.strategy is None:
            raise ValueError("Strategy must be set")
        
        results = []
        original_T = self.strategy.T
        
        for days in days_array:
            new_T = max(original_T - days / 365, 0)
            self.strategy.T = new_T
            
            if new_T > 0:
                greeks = self.strategy.get_portfolio_greeks()
                greeks['Days'] = days
                greeks['Time_to_Maturity'] = new_T
                results.append(greeks)
        
        # Restore original
        self.strategy.T = original_T
        
        return pd.DataFrame(results)

