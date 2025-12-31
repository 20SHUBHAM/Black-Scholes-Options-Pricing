"""Market data fetching using yfinance."""

from typing import Optional
from datetime import datetime, timedelta
import pandas as pd
import yfinance as yf
import numpy as np


class MarketDataFetcher:
    """Fetch market data for options and underlying assets."""
    
    def __init__(self, ticker: str):
        """
        Initialize the market data fetcher.
        
        Parameters:
        -----------
        ticker : str
            Stock ticker symbol (e.g., 'AAPL', 'SPY')
        """
        self.ticker = ticker
        self.stock = yf.Ticker(ticker)
        self._cache = {}
        self._cache_time = {}
    
    def get_current_price(self) -> float:
        """
        Get the current stock price.
        
        Returns:
        --------
        float : Current stock price
        """
        try:
            # Try to get real-time price
            data = self.stock.history(period='1d', interval='1m')
            if not data.empty:
                return float(data['Close'].iloc[-1])
            
            # Fallback to daily data
            data = self.stock.history(period='1d')
            if not data.empty:
                return float(data['Close'].iloc[-1])
            
            raise ValueError(f"Could not fetch price for {self.ticker}")
        except Exception as e:
            raise ValueError(f"Error fetching price for {self.ticker}: {str(e)}")
    
    def get_options_chain(self, expiry_date: Optional[str] = None) -> pd.DataFrame:
        """
        Get options chain for a specific expiry date.
        
        Parameters:
        -----------
        expiry_date : str, optional
            Expiry date in 'YYYY-MM-DD' format. If None, uses nearest expiry.
        
        Returns:
        --------
        pd.DataFrame : Options chain with calls and puts
        """
        try:
            # Get available expiry dates
            expiry_dates = self.stock.options
            
            if not expiry_dates:
                raise ValueError(f"No options available for {self.ticker}")
            
            # Select expiry date
            if expiry_date is None:
                expiry_date = expiry_dates[0]  # Nearest expiry
            elif expiry_date not in expiry_dates:
                # Find closest expiry
                expiry_date = min(expiry_dates, 
                                key=lambda x: abs((pd.to_datetime(x) - 
                                                  pd.to_datetime(expiry_date)).days))
            
            # Fetch options chain
            opt = self.stock.option_chain(expiry_date)
            
            # Process calls
            calls = opt.calls.copy()
            calls['type'] = 'call'
            calls['expiry'] = expiry_date
            
            # Process puts
            puts = opt.puts.copy()
            puts['type'] = 'put'
            puts['expiry'] = expiry_date
            
            # Combine
            options_df = pd.concat([calls, puts], ignore_index=True)
            
            # Calculate mid price
            options_df['mid_price'] = (options_df['bid'] + options_df['ask']) / 2
            
            # Calculate time to maturity in years
            expiry_dt = pd.to_datetime(expiry_date)
            now = pd.Timestamp.now()
            options_df['time_to_maturity'] = (expiry_dt - now).days / 365.0
            
            return options_df
            
        except Exception as e:
            raise ValueError(f"Error fetching options chain: {str(e)}")
    
    def get_all_expiry_dates(self) -> list[str]:
        """
        Get all available expiry dates.
        
        Returns:
        --------
        list[str] : List of expiry dates in 'YYYY-MM-DD' format
        """
        try:
            return list(self.stock.options)
        except Exception as e:
            raise ValueError(f"Error fetching expiry dates: {str(e)}")
    
    def get_historical_data(
        self, 
        period: str = '6mo', 
        interval: str = '1d'
    ) -> pd.DataFrame:
        """
        Get historical price data.
        
        Parameters:
        -----------
        period : str
            Time period ('1mo', '3mo', '6mo', '1y', etc.)
        interval : str
            Data interval ('1d', '1h', etc.)
        
        Returns:
        --------
        pd.DataFrame : Historical price data
        """
        try:
            data = self.stock.history(period=period, interval=interval)
            if data.empty:
                raise ValueError(f"No historical data for {self.ticker}")
            return data
        except Exception as e:
            raise ValueError(f"Error fetching historical data: {str(e)}")
    
    def calculate_historical_volatility(
        self, 
        period: str = '3mo',
        window: int = 30
    ) -> float:
        """
        Calculate historical volatility (annualized).
        
        Parameters:
        -----------
        period : str
            Historical period to consider
        window : int
            Rolling window for volatility calculation
        
        Returns:
        --------
        float : Annualized historical volatility
        """
        try:
            # Get historical data
            data = self.get_historical_data(period=period, interval='1d')
            
            # Calculate log returns
            data['log_return'] = np.log(data['Close'] / data['Close'].shift(1))
            
            # Calculate rolling volatility
            data['rolling_vol'] = data['log_return'].rolling(window=window).std()
            
            # Annualize (252 trading days)
            recent_vol = data['rolling_vol'].iloc[-1] * np.sqrt(252)
            
            return float(recent_vol)
            
        except Exception as e:
            raise ValueError(f"Error calculating historical volatility: {str(e)}")
    
    def get_risk_free_rate(self) -> float:
        """
        Get risk-free rate from 10-year Treasury yield.
        
        Returns:
        --------
        float : Risk-free rate (annualized)
        """
        try:
            # Fetch 10-year Treasury yield
            tnx = yf.Ticker("^TNX")
            data = tnx.history(period='1d')
            
            if not data.empty:
                # TNX is in percentage points, convert to decimal
                return float(data['Close'].iloc[-1]) / 100
            else:
                # Fallback to configured rate
                from config import RISK_FREE_RATE
                return RISK_FREE_RATE
                
        except Exception:
            # Fallback to configured rate
            from config import RISK_FREE_RATE
            return RISK_FREE_RATE
    
    def get_dividend_yield(self) -> float:
        """
        Get annual dividend yield.
        
        Returns:
        --------
        float : Annual dividend yield (as decimal)
        """
        try:
            info = self.stock.info
            div_yield = info.get('dividendYield', 0.0)
            return float(div_yield) if div_yield else 0.0
        except Exception:
            return 0.0
    
    def filter_liquid_options(
        self, 
        options_df: pd.DataFrame,
        min_volume: int = 10,
        max_spread_pct: float = 0.10
    ) -> pd.DataFrame:
        """
        Filter options for liquidity.
        
        Parameters:
        -----------
        options_df : pd.DataFrame
            Options chain data
        min_volume : int
            Minimum volume threshold
        max_spread_pct : float
            Maximum bid-ask spread as percentage of mid price
        
        Returns:
        --------
        pd.DataFrame : Filtered options
        """
        # Filter by volume
        liquid = options_df[options_df['volume'] >= min_volume].copy()
        
        # Filter by bid-ask spread
        liquid['spread_pct'] = (liquid['ask'] - liquid['bid']) / liquid['mid_price']
        liquid = liquid[liquid['spread_pct'] <= max_spread_pct]
        
        # Remove zero bids
        liquid = liquid[liquid['bid'] > 0]
        
        return liquid.drop(columns=['spread_pct'])

