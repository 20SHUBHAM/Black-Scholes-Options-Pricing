"""Implied volatility calculation using Newton-Raphson method."""

import numpy as np
from typing import Literal
from src.models.black_scholes import EuropeanCall, EuropeanPut
import config


def calculate_implied_volatility(
    market_price: float,
    spot_price: float,
    strike_price: float,
    time_to_maturity: float,
    risk_free_rate: float,
    option_type: Literal['call', 'put'],
    dividend_yield: float = 0.0,
    initial_guess: float = None,
    tolerance: float = None,
    max_iterations: int = None
) -> float:
    """
    Calculate implied volatility using Newton-Raphson method.
    
    Parameters:
    -----------
    market_price : float
        Observed market price of the option
    spot_price : float
        Current price of underlying asset
    strike_price : float
        Strike price of the option
    time_to_maturity : float
        Time to maturity in years
    risk_free_rate : float
        Risk-free interest rate
    option_type : {'call', 'put'}
        Type of option
    dividend_yield : float, optional
        Continuous dividend yield
    initial_guess : float, optional
        Initial volatility guess (default from config)
    tolerance : float, optional
        Convergence tolerance (default from config)
    max_iterations : int, optional
        Maximum iterations (default from config)
    
    Returns:
    --------
    float : Implied volatility
    
    Raises:
    -------
    ValueError : If convergence fails or inputs are invalid
    """
    # Use config defaults if not specified
    if initial_guess is None:
        initial_guess = config.IV_INITIAL_GUESS
    if tolerance is None:
        tolerance = config.IV_TOLERANCE
    if max_iterations is None:
        max_iterations = config.IV_MAX_ITERATIONS
    
    # Validate inputs
    if market_price <= 0:
        raise ValueError("Market price must be positive")
    if time_to_maturity <= 0:
        raise ValueError("Time to maturity must be positive")
    
    # Check if option is deep in/out of the money (use intrinsic value)
    intrinsic_value = max(spot_price - strike_price, 0) if option_type == 'call' \
                      else max(strike_price - spot_price, 0)
    
    if market_price < intrinsic_value * 0.99:
        raise ValueError(
            f"Market price ({market_price:.4f}) below intrinsic value ({intrinsic_value:.4f})"
        )
    
    # Try Newton-Raphson first
    try:
        return _newton_raphson_iv(
            market_price, spot_price, strike_price, time_to_maturity,
            risk_free_rate, option_type, dividend_yield,
            initial_guess, tolerance, max_iterations
        )
    except ValueError:
        # Fall back to bisection method for robustness
        try:
            return _bisection_iv(
                market_price, spot_price, strike_price, time_to_maturity,
                risk_free_rate, option_type, dividend_yield,
                tolerance, max_iterations
            )
        except ValueError as e:
            raise ValueError(f"Could not calculate implied volatility: {str(e)}")


def _newton_raphson_iv(
    market_price: float,
    spot_price: float,
    strike_price: float,
    time_to_maturity: float,
    risk_free_rate: float,
    option_type: Literal['call', 'put'],
    dividend_yield: float,
    initial_guess: float,
    tolerance: float,
    max_iterations: int
) -> float:
    """Newton-Raphson method for IV calculation."""
    
    sigma = initial_guess
    
    for iteration in range(max_iterations):
        # Create option with current volatility guess
        if option_type == 'call':
            option = EuropeanCall(
                spot_price, strike_price, time_to_maturity,
                risk_free_rate, sigma, dividend_yield
            )
        else:
            option = EuropeanPut(
                spot_price, strike_price, time_to_maturity,
                risk_free_rate, sigma, dividend_yield
            )
        
        # Calculate price difference
        price_diff = option.price() - market_price
        
        # Check convergence
        if abs(price_diff) < tolerance:
            return sigma
        
        # Calculate vega (derivative)
        vega = option.vega() * 100  # Convert to decimal scale
        
        if abs(vega) < 1e-10:
            raise ValueError("Vega too small, cannot converge")
        
        # Newton-Raphson update
        sigma = sigma - price_diff / vega
        
        # Ensure volatility stays positive and reasonable
        sigma = max(0.001, min(sigma, 5.0))
    
    # If we reach here, did not converge
    raise ValueError(f"Newton-Raphson did not converge in {max_iterations} iterations")


def _bisection_iv(
    market_price: float,
    spot_price: float,
    strike_price: float,
    time_to_maturity: float,
    risk_free_rate: float,
    option_type: Literal['call', 'put'],
    dividend_yield: float,
    tolerance: float,
    max_iterations: int
) -> float:
    """Bisection method for IV calculation (fallback)."""
    
    # Set bounds for volatility search
    sigma_low = 0.001
    sigma_high = 5.0
    
    for iteration in range(max_iterations):
        sigma_mid = (sigma_low + sigma_high) / 2
        
        # Create option with mid-point volatility
        if option_type == 'call':
            option = EuropeanCall(
                spot_price, strike_price, time_to_maturity,
                risk_free_rate, sigma_mid, dividend_yield
            )
        else:
            option = EuropeanPut(
                spot_price, strike_price, time_to_maturity,
                risk_free_rate, sigma_mid, dividend_yield
            )
        
        price_mid = option.price()
        
        # Check convergence
        if abs(price_mid - market_price) < tolerance:
            return sigma_mid
        
        # Update bounds
        if price_mid < market_price:
            sigma_low = sigma_mid
        else:
            sigma_high = sigma_mid
        
        # Check if bounds are too close
        if sigma_high - sigma_low < tolerance:
            return sigma_mid
    
    raise ValueError(f"Bisection did not converge in {max_iterations} iterations")


def calculate_iv_for_chain(
    options_df,
    spot_price: float,
    risk_free_rate: float,
    dividend_yield: float = 0.0
):
    """
    Calculate implied volatility for all options in a chain.
    
    Parameters:
    -----------
    options_df : pd.DataFrame
        Options chain data
    spot_price : float
        Current spot price
    risk_free_rate : float
        Risk-free rate
    dividend_yield : float, optional
        Dividend yield
    
    Returns:
    --------
    pd.DataFrame : Options chain with 'implied_vol' column added
    """
    import pandas as pd
    
    result = options_df.copy()
    implied_vols = []
    
    for idx, row in result.iterrows():
        try:
            iv = calculate_implied_volatility(
                market_price=row['mid_price'],
                spot_price=spot_price,
                strike_price=row['strike'],
                time_to_maturity=row['time_to_maturity'],
                risk_free_rate=risk_free_rate,
                option_type=row['type'],
                dividend_yield=dividend_yield
            )
            implied_vols.append(iv)
        except (ValueError, Exception):
            # If IV calculation fails, use NaN
            implied_vols.append(np.nan)
    
    result['implied_vol'] = implied_vols
    
    return result

