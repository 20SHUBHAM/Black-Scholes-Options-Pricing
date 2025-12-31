"""Black-Scholes option pricing model with Greeks calculation."""

from typing import Optional
import numpy as np
from scipy.stats import norm
from abc import ABC, abstractmethod


class EuropeanOption(ABC):
    """Base class for European options using Black-Scholes model."""
    
    def __init__(
        self,
        spot_price: float,
        strike_price: float,
        time_to_maturity: float,
        risk_free_rate: float,
        volatility: float,
        dividend_yield: float = 0.0
    ):
        """
        Initialize a European option.
        
        Parameters:
        -----------
        spot_price : float
            Current price of the underlying asset
        strike_price : float
            Strike price of the option
        time_to_maturity : float
            Time to maturity in years
        risk_free_rate : float
            Risk-free interest rate (annualized)
        volatility : float
            Volatility of the underlying asset (annualized)
        dividend_yield : float, optional
            Continuous dividend yield (default: 0.0)
        """
        self.S = spot_price
        self.K = strike_price
        self.T = time_to_maturity
        self.r = risk_free_rate
        self.sigma = volatility
        self.q = dividend_yield
        
        # Validate inputs
        self._validate_inputs()
        
        # Calculate d1 and d2
        self.d1, self.d2 = self._calculate_d1_d2()
    
    def _validate_inputs(self) -> None:
        """Validate input parameters."""
        if self.S <= 0:
            raise ValueError("Spot price must be positive")
        if self.K <= 0:
            raise ValueError("Strike price must be positive")
        if self.T < 0:
            raise ValueError("Time to maturity cannot be negative")
        if self.sigma < 0:
            raise ValueError("Volatility cannot be negative")
        if self.r < -1:
            raise ValueError("Risk-free rate must be greater than -100%")
    
    def _calculate_d1_d2(self) -> tuple[float, float]:
        """Calculate d1 and d2 parameters for Black-Scholes formula."""
        if self.T == 0:
            # At expiration
            return (np.inf if self.S > self.K else -np.inf, 
                    np.inf if self.S > self.K else -np.inf)
        
        d1 = (np.log(self.S / self.K) + 
              (self.r - self.q + 0.5 * self.sigma ** 2) * self.T) / \
             (self.sigma * np.sqrt(self.T))
        d2 = d1 - self.sigma * np.sqrt(self.T)
        
        return d1, d2
    
    @abstractmethod
    def price(self) -> float:
        """Calculate the option price."""
        pass
    
    @abstractmethod
    def delta(self) -> float:
        """Calculate Delta: ∂V/∂S."""
        pass
    
    def gamma(self) -> float:
        """
        Calculate Gamma: ∂²V/∂S².
        
        Gamma is the same for calls and puts.
        """
        if self.T == 0:
            return 0.0
        
        return (np.exp(-self.q * self.T) * norm.pdf(self.d1)) / \
               (self.S * self.sigma * np.sqrt(self.T))
    
    def vega(self) -> float:
        """
        Calculate Vega: ∂V/∂σ.
        
        Vega is the same for calls and puts.
        Returns the change in option value for 1% change in volatility.
        """
        if self.T == 0:
            return 0.0
        
        # Vega per 1% change in volatility
        return self.S * np.exp(-self.q * self.T) * norm.pdf(self.d1) * \
               np.sqrt(self.T) / 100
    
    @abstractmethod
    def theta(self) -> float:
        """Calculate Theta: ∂V/∂t (per day)."""
        pass
    
    @abstractmethod
    def rho(self) -> float:
        """Calculate Rho: ∂V/∂r (per 1% change in interest rate)."""
        pass
    
    def get_all_greeks(self) -> dict[str, float]:
        """Return all Greeks as a dictionary."""
        return {
            'delta': self.delta(),
            'gamma': self.gamma(),
            'vega': self.vega(),
            'theta': self.theta(),
            'rho': self.rho()
        }
    
    def intrinsic_value(self) -> float:
        """Calculate the intrinsic value of the option."""
        if isinstance(self, EuropeanCall):
            return max(self.S - self.K, 0)
        else:  # EuropeanPut
            return max(self.K - self.S, 0)
    
    def time_value(self) -> float:
        """Calculate the time value of the option."""
        return self.price() - self.intrinsic_value()


class EuropeanCall(EuropeanOption):
    """European Call Option."""
    
    def price(self) -> float:
        """
        Calculate European call option price using Black-Scholes formula.
        
        Returns:
        --------
        float : Call option price
        """
        if self.T == 0:
            return max(self.S - self.K, 0)
        
        return (self.S * np.exp(-self.q * self.T) * norm.cdf(self.d1) -
                self.K * np.exp(-self.r * self.T) * norm.cdf(self.d2))
    
    def delta(self) -> float:
        """
        Calculate Delta for call option.
        
        Returns:
        --------
        float : Delta value (0 to 1)
        """
        if self.T == 0:
            return 1.0 if self.S > self.K else 0.0
        
        return np.exp(-self.q * self.T) * norm.cdf(self.d1)
    
    def theta(self) -> float:
        """
        Calculate Theta for call option.
        
        Returns Theta per day (divide annual Theta by 365).
        
        Returns:
        --------
        float : Theta value (typically negative)
        """
        if self.T == 0:
            return 0.0
        
        term1 = -(self.S * norm.pdf(self.d1) * self.sigma * 
                  np.exp(-self.q * self.T)) / (2 * np.sqrt(self.T))
        term2 = self.r * self.K * np.exp(-self.r * self.T) * norm.cdf(self.d2)
        term3 = self.q * self.S * np.exp(-self.q * self.T) * norm.cdf(self.d1)
        
        # Return theta per day
        return (term1 - term2 + term3) / 365
    
    def rho(self) -> float:
        """
        Calculate Rho for call option.
        
        Returns Rho per 1% change in interest rate.
        
        Returns:
        --------
        float : Rho value (typically positive for calls)
        """
        if self.T == 0:
            return 0.0
        
        # Rho per 1% change in rate
        return self.K * self.T * np.exp(-self.r * self.T) * \
               norm.cdf(self.d2) / 100


class EuropeanPut(EuropeanOption):
    """European Put Option."""
    
    def price(self) -> float:
        """
        Calculate European put option price using Black-Scholes formula.
        
        Returns:
        --------
        float : Put option price
        """
        if self.T == 0:
            return max(self.K - self.S, 0)
        
        return (self.K * np.exp(-self.r * self.T) * norm.cdf(-self.d2) -
                self.S * np.exp(-self.q * self.T) * norm.cdf(-self.d1))
    
    def delta(self) -> float:
        """
        Calculate Delta for put option.
        
        Returns:
        --------
        float : Delta value (-1 to 0)
        """
        if self.T == 0:
            return -1.0 if self.S < self.K else 0.0
        
        return -np.exp(-self.q * self.T) * norm.cdf(-self.d1)
    
    def theta(self) -> float:
        """
        Calculate Theta for put option.
        
        Returns Theta per day (divide annual Theta by 365).
        
        Returns:
        --------
        float : Theta value (can be positive or negative)
        """
        if self.T == 0:
            return 0.0
        
        term1 = -(self.S * norm.pdf(self.d1) * self.sigma * 
                  np.exp(-self.q * self.T)) / (2 * np.sqrt(self.T))
        term2 = self.r * self.K * np.exp(-self.r * self.T) * norm.cdf(-self.d2)
        term3 = self.q * self.S * np.exp(-self.q * self.T) * norm.cdf(-self.d1)
        
        # Return theta per day
        return (term1 + term2 - term3) / 365
    
    def rho(self) -> float:
        """
        Calculate Rho for put option.
        
        Returns Rho per 1% change in interest rate.
        
        Returns:
        --------
        float : Rho value (typically negative for puts)
        """
        if self.T == 0:
            return 0.0
        
        # Rho per 1% change in rate
        return -self.K * self.T * np.exp(-self.r * self.T) * \
               norm.cdf(-self.d2) / 100


def verify_put_call_parity(
    call_price: float,
    put_price: float,
    spot_price: float,
    strike_price: float,
    time_to_maturity: float,
    risk_free_rate: float,
    dividend_yield: float = 0.0,
    tolerance: float = 0.01
) -> tuple[bool, float]:
    """
    Verify put-call parity: C - P = S*e^(-qT) - K*e^(-rT).
    
    Parameters:
    -----------
    call_price, put_price : float
        Market prices of call and put options
    spot_price, strike_price : float
        Current spot and strike prices
    time_to_maturity, risk_free_rate : float
        Time to maturity (years) and risk-free rate
    dividend_yield : float, optional
        Continuous dividend yield
    tolerance : float, optional
        Acceptable deviation from parity (default: 0.01)
    
    Returns:
    --------
    tuple[bool, float] : (parity_holds, deviation)
    """
    lhs = call_price - put_price
    rhs = spot_price * np.exp(-dividend_yield * time_to_maturity) - \
          strike_price * np.exp(-risk_free_rate * time_to_maturity)
    
    deviation = abs(lhs - rhs)
    parity_holds = deviation <= tolerance
    
    return parity_holds, deviation

