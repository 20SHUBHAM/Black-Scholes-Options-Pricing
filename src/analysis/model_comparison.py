"""Model comparison and statistical analysis."""

import numpy as np
import pandas as pd
from scipy import stats
from typing import Optional
from src.models.black_scholes import EuropeanCall, EuropeanPut


class ModelComparison:
    """Compare Black-Scholes theoretical prices with market prices."""
    
    def __init__(self, options_df: pd.DataFrame, spot_price: float,
                 risk_free_rate: float, dividend_yield: float = 0.0):
        """
        Initialize model comparison.
        
        Parameters:
        -----------
        options_df : pd.DataFrame
            Options chain with market prices
        spot_price : float
            Current spot price
        risk_free_rate : float
            Risk-free rate
        dividend_yield : float, optional
            Dividend yield
        """
        self.options_df = options_df.copy()
        self.spot_price = spot_price
        self.risk_free_rate = risk_free_rate
        self.dividend_yield = dividend_yield
        
        # Calculate BS prices
        self._calculate_bs_prices()
        self._calculate_pricing_errors()
    
    def _calculate_bs_prices(self) -> None:
        """Calculate Black-Scholes theoretical prices."""
        bs_prices = []
        
        for _, row in self.options_df.iterrows():
            # Use implied vol if available, otherwise skip
            if pd.isna(row.get('implied_vol')):
                bs_prices.append(np.nan)
                continue
            
            try:
                if row['type'] == 'call':
                    option = EuropeanCall(
                        self.spot_price,
                        row['strike'],
                        row['time_to_maturity'],
                        self.risk_free_rate,
                        row['implied_vol'],
                        self.dividend_yield
                    )
                else:
                    option = EuropeanPut(
                        self.spot_price,
                        row['strike'],
                        row['time_to_maturity'],
                        self.risk_free_rate,
                        row['implied_vol'],
                        self.dividend_yield
                    )
                
                bs_prices.append(option.price())
            except Exception:
                bs_prices.append(np.nan)
        
        self.options_df['bs_price'] = bs_prices
    
    def _calculate_pricing_errors(self) -> None:
        """Calculate pricing errors and metrics."""
        # Absolute error
        self.options_df['price_error'] = \
            self.options_df['bs_price'] - self.options_df['mid_price']
        
        # Percentage error
        self.options_df['price_error_pct'] = \
            (self.options_df['price_error'] / self.options_df['mid_price']) * 100
        
        # Moneyness
        self.options_df['moneyness'] = \
            self.options_df['strike'] / self.spot_price
        
        # Categorize moneyness
        def categorize_moneyness(row):
            m = row['moneyness']
            if row['type'] == 'call':
                if m < 0.95:
                    return 'ITM'
                elif m > 1.05:
                    return 'OTM'
                else:
                    return 'ATM'
            else:  # put
                if m > 1.05:
                    return 'ITM'
                elif m < 0.95:
                    return 'OTM'
                else:
                    return 'ATM'
        
        self.options_df['moneyness_cat'] = \
            self.options_df.apply(categorize_moneyness, axis=1)
    
    def get_summary_statistics(self) -> dict:
        """
        Calculate summary statistics of pricing errors.
        
        Returns:
        --------
        dict : Summary statistics
        """
        clean_errors = self.options_df['price_error_pct'].dropna()
        
        if len(clean_errors) == 0:
            return {}
        
        return {
            'mean_error_pct': clean_errors.mean(),
            'median_error_pct': clean_errors.median(),
            'std_error_pct': clean_errors.std(),
            'rmse_pct': np.sqrt((clean_errors ** 2).mean()),
            'mae_pct': clean_errors.abs().mean(),
            'min_error_pct': clean_errors.min(),
            'max_error_pct': clean_errors.max(),
            'n_options': len(clean_errors)
        }
    
    def get_statistics_by_moneyness(self) -> pd.DataFrame:
        """
        Get error statistics grouped by moneyness.
        
        Returns:
        --------
        pd.DataFrame : Statistics by moneyness category
        """
        grouped = self.options_df.groupby('moneyness_cat')['price_error_pct']
        
        stats_df = pd.DataFrame({
            'Mean Error %': grouped.mean(),
            'Std Error %': grouped.std(),
            'MAE %': grouped.apply(lambda x: x.abs().mean()),
            'Count': grouped.count()
        })
        
        return stats_df
    
    def get_statistics_by_type(self) -> pd.DataFrame:
        """
        Get error statistics grouped by option type.
        
        Returns:
        --------
        pd.DataFrame : Statistics by call/put
        """
        grouped = self.options_df.groupby('type')['price_error_pct']
        
        stats_df = pd.DataFrame({
            'Mean Error %': grouped.mean(),
            'Std Error %': grouped.std(),
            'MAE %': grouped.apply(lambda x: x.abs().mean()),
            'RMSE %': grouped.apply(lambda x: np.sqrt((x ** 2).mean())),
            'Count': grouped.count()
        })
        
        return stats_df
    
    def calculate_confidence_intervals(
        self, 
        confidence_level: float = 0.95,
        n_bootstrap: int = 1000
    ) -> dict:
        """
        Calculate confidence intervals using bootstrap resampling.
        
        Parameters:
        -----------
        confidence_level : float
            Confidence level (default: 0.95)
        n_bootstrap : int
            Number of bootstrap iterations
        
        Returns:
        --------
        dict : Confidence intervals for key metrics
        """
        errors = self.options_df['price_error_pct'].dropna().values
        
        if len(errors) < 10:
            return {}
        
        # Bootstrap resampling
        bootstrap_means = []
        bootstrap_stds = []
        bootstrap_maes = []
        
        rng = np.random.default_rng(42)
        
        for _ in range(n_bootstrap):
            sample = rng.choice(errors, size=len(errors), replace=True)
            bootstrap_means.append(np.mean(sample))
            bootstrap_stds.append(np.std(sample))
            bootstrap_maes.append(np.mean(np.abs(sample)))
        
        # Calculate confidence intervals
        alpha = 1 - confidence_level
        lower_percentile = (alpha / 2) * 100
        upper_percentile = (1 - alpha / 2) * 100
        
        return {
            'mean_error': {
                'estimate': np.mean(errors),
                'ci_lower': np.percentile(bootstrap_means, lower_percentile),
                'ci_upper': np.percentile(bootstrap_means, upper_percentile),
                'confidence_level': confidence_level
            },
            'std_error': {
                'estimate': np.std(errors),
                'ci_lower': np.percentile(bootstrap_stds, lower_percentile),
                'ci_upper': np.percentile(bootstrap_stds, upper_percentile),
                'confidence_level': confidence_level
            },
            'mae': {
                'estimate': np.mean(np.abs(errors)),
                'ci_lower': np.percentile(bootstrap_maes, lower_percentile),
                'ci_upper': np.percentile(bootstrap_maes, upper_percentile),
                'confidence_level': confidence_level
            }
        }
    
    def calculate_r_squared(self) -> float:
        """
        Calculate R-squared between BS and market prices.
        
        Returns:
        --------
        float : R-squared value
        """
        clean_df = self.options_df.dropna(subset=['bs_price', 'mid_price'])
        
        if len(clean_df) < 2:
            return np.nan
        
        ss_res = ((clean_df['mid_price'] - clean_df['bs_price']) ** 2).sum()
        ss_tot = ((clean_df['mid_price'] - clean_df['mid_price'].mean()) ** 2).sum()
        
        if ss_tot == 0:
            return np.nan
        
        return 1 - (ss_res / ss_tot)
    
    def get_volatility_smile_data(self, option_type: str = 'both') -> pd.DataFrame:
        """
        Get data for volatility smile visualization.
        
        Parameters:
        -----------
        option_type : str
            'call', 'put', or 'both'
        
        Returns:
        --------
        pd.DataFrame : Strike, moneyness, and implied vol data
        """
        df = self.options_df.copy()
        
        if option_type != 'both':
            df = df[df['type'] == option_type]
        
        # Remove NaN IVs
        df = df.dropna(subset=['implied_vol'])
        
        # Sort by strike
        df = df.sort_values('strike')
        
        return df[['strike', 'moneyness', 'implied_vol', 'type']]
    
    def detect_mispricing(
        self, 
        threshold_pct: float = 5.0,
        min_price: float = 0.10
    ) -> pd.DataFrame:
        """
        Detect potentially mispriced options.
        
        Parameters:
        -----------
        threshold_pct : float
            Minimum percentage error to flag
        min_price : float
            Minimum option price to consider (filter out illiquid)
        
        Returns:
        --------
        pd.DataFrame : Mispriced options
        """
        # Filter for significant pricing errors
        mispriced = self.options_df[
            (self.options_df['price_error_pct'].abs() > threshold_pct) &
            (self.options_df['mid_price'] > min_price)
        ].copy()
        
        # Sort by absolute error
        mispriced['abs_error_pct'] = mispriced['price_error_pct'].abs()
        mispriced = mispriced.sort_values('abs_error_pct', ascending=False)
        
        # Select relevant columns
        cols = ['type', 'strike', 'mid_price', 'bs_price', 'price_error_pct',
                'moneyness_cat', 'implied_vol', 'volume', 'openInterest']
        
        return mispriced[cols]

