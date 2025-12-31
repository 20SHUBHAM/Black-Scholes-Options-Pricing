"""Options trading strategies implementation."""

from typing import List, Dict, Literal
import numpy as np
import pandas as pd
from dataclasses import dataclass
from src.models.black_scholes import EuropeanCall, EuropeanPut


@dataclass
class OptionLeg:
    """Single option leg in a strategy."""
    option_type: Literal['call', 'put']
    strike: float
    position: Literal['long', 'short']
    quantity: int = 1
    price: float = 0.0  # Market price per contract


class OptionsStrategy:
    """Base class for options strategies."""
    
    def __init__(self, name: str, legs: List[OptionLeg],
                 spot_price: float, time_to_maturity: float,
                 risk_free_rate: float, volatility: float,
                 dividend_yield: float = 0.0):
        """
        Initialize an options strategy.
        
        Parameters:
        -----------
        name : str
            Strategy name
        legs : List[OptionLeg]
            List of option legs
        spot_price : float
            Current spot price
        time_to_maturity : float
            Time to maturity in years
        risk_free_rate : float
            Risk-free rate
        volatility : float
            Volatility
        dividend_yield : float, optional
            Dividend yield
        """
        self.name = name
        self.legs = legs
        self.S = spot_price
        self.T = time_to_maturity
        self.r = risk_free_rate
        self.sigma = volatility
        self.q = dividend_yield
    
    def get_initial_cost(self) -> float:
        """
        Calculate initial cost (debit) or credit of the strategy.
        
        Returns:
        --------
        float : Initial cost (positive for debit, negative for credit)
        """
        cost = 0.0
        for leg in self.legs:
            multiplier = 1 if leg.position == 'long' else -1
            cost += multiplier * leg.price * leg.quantity
        
        return cost
    
    def calculate_payoff_at_expiry(self, spot_prices: np.ndarray) -> np.ndarray:
        """
        Calculate payoff at expiration for various spot prices.
        
        Parameters:
        -----------
        spot_prices : np.ndarray
            Array of spot prices to evaluate
        
        Returns:
        --------
        np.ndarray : Payoff values
        """
        payoff = np.zeros_like(spot_prices, dtype=float)
        
        for leg in self.legs:
            leg_payoff = np.zeros_like(spot_prices, dtype=float)
            
            if leg.option_type == 'call':
                leg_payoff = np.maximum(spot_prices - leg.strike, 0)
            else:  # put
                leg_payoff = np.maximum(leg.strike - spot_prices, 0)
            
            # Apply position (long = +, short = -)
            multiplier = 1 if leg.position == 'long' else -1
            payoff += multiplier * leg_payoff * leg.quantity
        
        return payoff
    
    def calculate_pnl_at_expiry(self, spot_prices: np.ndarray) -> np.ndarray:
        """
        Calculate P&L at expiration (payoff - initial cost).
        
        Parameters:
        -----------
        spot_prices : np.ndarray
            Array of spot prices to evaluate
        
        Returns:
        --------
        np.ndarray : P&L values
        """
        return self.calculate_payoff_at_expiry(spot_prices) - self.get_initial_cost()
    
    def get_portfolio_greeks(self) -> Dict[str, float]:
        """
        Calculate aggregate Greeks for the entire strategy.
        
        Returns:
        --------
        dict : Portfolio Greeks
        """
        portfolio_greeks = {
            'delta': 0.0,
            'gamma': 0.0,
            'vega': 0.0,
            'theta': 0.0,
            'rho': 0.0
        }
        
        for leg in self.legs:
            # Create option object
            if leg.option_type == 'call':
                option = EuropeanCall(
                    self.S, leg.strike, self.T,
                    self.r, self.sigma, self.q
                )
            else:
                option = EuropeanPut(
                    self.S, leg.strike, self.T,
                    self.r, self.sigma, self.q
                )
            
            # Get Greeks
            greeks = option.get_all_greeks()
            
            # Apply position and quantity
            multiplier = 1 if leg.position == 'long' else -1
            multiplier *= leg.quantity
            
            for greek_name, greek_value in greeks.items():
                portfolio_greeks[greek_name] += multiplier * greek_value
        
        return portfolio_greeks
    
    def get_max_profit(self) -> float:
        """
        Calculate maximum profit potential.
        
        Returns:
        --------
        float : Maximum profit (np.inf if unlimited)
        """
        # Evaluate P&L at various spot prices
        spot_range = np.linspace(0.01, self.S * 3, 1000)
        pnl = self.calculate_pnl_at_expiry(spot_range)
        
        max_pnl = np.max(pnl)
        
        # Check if profit is unlimited (slope at edges)
        if pnl[-1] > pnl[-2] + 1e-6:
            return np.inf
        
        return max_pnl
    
    def get_max_loss(self) -> float:
        """
        Calculate maximum loss potential.
        
        Returns:
        --------
        float : Maximum loss (np.inf if unlimited)
        """
        # Evaluate P&L at various spot prices
        spot_range = np.linspace(0.01, self.S * 3, 1000)
        pnl = self.calculate_pnl_at_expiry(spot_range)
        
        min_pnl = np.min(pnl)
        
        # Check if loss is unlimited (slope at edges)
        if pnl[0] < pnl[1] - 1e-6 or pnl[-1] < pnl[-2] - 1e-6:
            return np.inf
        
        return abs(min_pnl)
    
    def get_breakeven_points(self) -> List[float]:
        """
        Find breakeven points where P&L = 0.
        
        Returns:
        --------
        list : Breakeven spot prices
        """
        spot_range = np.linspace(0.01, self.S * 3, 10000)
        pnl = self.calculate_pnl_at_expiry(spot_range)
        
        # Find zero crossings
        breakevens = []
        for i in range(len(pnl) - 1):
            if pnl[i] * pnl[i + 1] < 0:  # Sign change
                # Linear interpolation for more accuracy
                x1, x2 = spot_range[i], spot_range[i + 1]
                y1, y2 = pnl[i], pnl[i + 1]
                breakeven = x1 - y1 * (x2 - x1) / (y2 - y1)
                breakevens.append(breakeven)
        
        return breakevens
    
    def get_probability_of_profit(self) -> float:
        """
        Estimate probability of profit using Delta approximation.
        
        Returns:
        --------
        float : Probability of profit (0 to 1)
        """
        breakevens = self.get_breakeven_points()
        
        if not breakevens:
            # Check if always profitable or always losing
            test_pnl = self.calculate_pnl_at_expiry(np.array([self.S]))
            return 1.0 if test_pnl[0] > 0 else 0.0
        
        # For simplicity, use closest breakeven and Delta
        # This is an approximation; proper calculation would use Black-Scholes PDF
        breakeven = min(breakevens, key=lambda x: abs(x - self.S))
        
        # Approximate using normal distribution
        from scipy.stats import norm
        drift = (self.r - self.q - 0.5 * self.sigma ** 2) * self.T
        diffusion = self.sigma * np.sqrt(self.T)
        d = (np.log(breakeven / self.S) - drift) / diffusion
        
        # Probability above breakeven (rough approximation)
        if breakeven < self.S:
            return norm.cdf(-d)  # Prob below breakeven
        else:
            return norm.cdf(d)  # Prob above breakeven


# Pre-defined strategies

def create_bull_call_spread(
    long_strike: float,
    short_strike: float,
    long_price: float,
    short_price: float,
    spot_price: float,
    time_to_maturity: float,
    risk_free_rate: float,
    volatility: float,
    dividend_yield: float = 0.0
) -> OptionsStrategy:
    """Create a bull call spread strategy."""
    legs = [
        OptionLeg('call', long_strike, 'long', 1, long_price),
        OptionLeg('call', short_strike, 'short', 1, short_price)
    ]
    
    return OptionsStrategy(
        "Bull Call Spread", legs, spot_price, time_to_maturity,
        risk_free_rate, volatility, dividend_yield
    )


def create_bear_put_spread(
    long_strike: float,
    short_strike: float,
    long_price: float,
    short_price: float,
    spot_price: float,
    time_to_maturity: float,
    risk_free_rate: float,
    volatility: float,
    dividend_yield: float = 0.0
) -> OptionsStrategy:
    """Create a bear put spread strategy."""
    legs = [
        OptionLeg('put', long_strike, 'long', 1, long_price),
        OptionLeg('put', short_strike, 'short', 1, short_price)
    ]
    
    return OptionsStrategy(
        "Bear Put Spread", legs, spot_price, time_to_maturity,
        risk_free_rate, volatility, dividend_yield
    )


def create_long_straddle(
    strike: float,
    call_price: float,
    put_price: float,
    spot_price: float,
    time_to_maturity: float,
    risk_free_rate: float,
    volatility: float,
    dividend_yield: float = 0.0
) -> OptionsStrategy:
    """Create a long straddle strategy."""
    legs = [
        OptionLeg('call', strike, 'long', 1, call_price),
        OptionLeg('put', strike, 'long', 1, put_price)
    ]
    
    return OptionsStrategy(
        "Long Straddle", legs, spot_price, time_to_maturity,
        risk_free_rate, volatility, dividend_yield
    )


def create_iron_condor(
    put_buy_strike: float,
    put_sell_strike: float,
    call_sell_strike: float,
    call_buy_strike: float,
    put_buy_price: float,
    put_sell_price: float,
    call_sell_price: float,
    call_buy_price: float,
    spot_price: float,
    time_to_maturity: float,
    risk_free_rate: float,
    volatility: float,
    dividend_yield: float = 0.0
) -> OptionsStrategy:
    """Create an iron condor strategy."""
    legs = [
        OptionLeg('put', put_buy_strike, 'long', 1, put_buy_price),
        OptionLeg('put', put_sell_strike, 'short', 1, put_sell_price),
        OptionLeg('call', call_sell_strike, 'short', 1, call_sell_price),
        OptionLeg('call', call_buy_strike, 'long', 1, call_buy_price)
    ]
    
    return OptionsStrategy(
        "Iron Condor", legs, spot_price, time_to_maturity,
        risk_free_rate, volatility, dividend_yield
    )


def create_butterfly_spread(
    lower_strike: float,
    middle_strike: float,
    upper_strike: float,
    lower_price: float,
    middle_price: float,
    upper_price: float,
    spot_price: float,
    time_to_maturity: float,
    risk_free_rate: float,
    volatility: float,
    dividend_yield: float = 0.0,
    option_type: Literal['call', 'put'] = 'call'
) -> OptionsStrategy:
    """Create a butterfly spread strategy."""
    legs = [
        OptionLeg(option_type, lower_strike, 'long', 1, lower_price),
        OptionLeg(option_type, middle_strike, 'short', 2, middle_price),
        OptionLeg(option_type, upper_strike, 'long', 1, upper_price)
    ]
    
    name = f"Butterfly Spread ({'Call' if option_type == 'call' else 'Put'})"
    
    return OptionsStrategy(
        name, legs, spot_price, time_to_maturity,
        risk_free_rate, volatility, dividend_yield
    )

