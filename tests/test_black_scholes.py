"""Unit tests for Black-Scholes option pricing."""

import pytest
import numpy as np
from src.models.black_scholes import EuropeanCall, EuropeanPut, verify_put_call_parity


class TestEuropeanCall:
    """Test European call option pricing and Greeks."""
    
    def test_call_price_basic(self):
        """Test call option pricing with known values."""
        call = EuropeanCall(
            spot_price=100,
            strike_price=100,
            time_to_maturity=1.0,
            risk_free_rate=0.05,
            volatility=0.20
        )
        
        price = call.price()
        assert price > 0, "Call price should be positive"
        assert price < 100, "Call price should be less than spot for ATM option"
    
    def test_call_price_itm_otm(self):
        """Test that ITM calls are more expensive than OTM calls."""
        itm_call = EuropeanCall(100, 90, 1.0, 0.05, 0.20)
        atm_call = EuropeanCall(100, 100, 1.0, 0.05, 0.20)
        otm_call = EuropeanCall(100, 110, 1.0, 0.05, 0.20)
        
        assert itm_call.price() > atm_call.price()
        assert atm_call.price() > otm_call.price()
    
    def test_call_intrinsic_value(self):
        """Test intrinsic value calculation."""
        call = EuropeanCall(110, 100, 1.0, 0.05, 0.20)
        assert call.intrinsic_value() == 10.0
        
        call_otm = EuropeanCall(90, 100, 1.0, 0.05, 0.20)
        assert call_otm.intrinsic_value() == 0.0
    
    def test_call_delta_range(self):
        """Test that call Delta is between 0 and 1."""
        call = EuropeanCall(100, 100, 1.0, 0.05, 0.20)
        delta = call.delta()
        assert 0 <= delta <= 1, f"Delta {delta} should be between 0 and 1"
    
    def test_call_gamma_positive(self):
        """Test that Gamma is positive."""
        call = EuropeanCall(100, 100, 1.0, 0.05, 0.20)
        gamma = call.gamma()
        assert gamma > 0, "Gamma should be positive"
    
    def test_call_vega_positive(self):
        """Test that Vega is positive."""
        call = EuropeanCall(100, 100, 1.0, 0.05, 0.20)
        vega = call.vega()
        assert vega > 0, "Vega should be positive"
    
    def test_call_theta_negative(self):
        """Test that Theta is typically negative for long calls."""
        call = EuropeanCall(100, 100, 1.0, 0.05, 0.20)
        theta = call.theta()
        # Theta is typically negative for long options (time decay)
        assert theta < 0, "Theta should be negative (time decay)"
    
    def test_call_rho_positive(self):
        """Test that Rho is positive for calls."""
        call = EuropeanCall(100, 100, 1.0, 0.05, 0.20)
        rho = call.rho()
        assert rho > 0, "Rho should be positive for calls"
    
    def test_call_price_at_expiry(self):
        """Test call price at expiration equals intrinsic value."""
        call = EuropeanCall(110, 100, 0.0, 0.05, 0.20)
        assert abs(call.price() - 10.0) < 1e-10


class TestEuropeanPut:
    """Test European put option pricing and Greeks."""
    
    def test_put_price_basic(self):
        """Test put option pricing with known values."""
        put = EuropeanPut(
            spot_price=100,
            strike_price=100,
            time_to_maturity=1.0,
            risk_free_rate=0.05,
            volatility=0.20
        )
        
        price = put.price()
        assert price > 0, "Put price should be positive"
        assert price < 100, "Put price should be less than strike for ATM option"
    
    def test_put_price_itm_otm(self):
        """Test that ITM puts are more expensive than OTM puts."""
        itm_put = EuropeanPut(100, 110, 1.0, 0.05, 0.20)
        atm_put = EuropeanPut(100, 100, 1.0, 0.05, 0.20)
        otm_put = EuropeanPut(100, 90, 1.0, 0.05, 0.20)
        
        assert itm_put.price() > atm_put.price()
        assert atm_put.price() > otm_put.price()
    
    def test_put_intrinsic_value(self):
        """Test intrinsic value calculation for puts."""
        put = EuropeanPut(90, 100, 1.0, 0.05, 0.20)
        assert put.intrinsic_value() == 10.0
        
        put_otm = EuropeanPut(110, 100, 1.0, 0.05, 0.20)
        assert put_otm.intrinsic_value() == 0.0
    
    def test_put_delta_range(self):
        """Test that put Delta is between -1 and 0."""
        put = EuropeanPut(100, 100, 1.0, 0.05, 0.20)
        delta = put.delta()
        assert -1 <= delta <= 0, f"Delta {delta} should be between -1 and 0"
    
    def test_put_rho_negative(self):
        """Test that Rho is negative for puts."""
        put = EuropeanPut(100, 100, 1.0, 0.05, 0.20)
        rho = put.rho()
        assert rho < 0, "Rho should be negative for puts"
    
    def test_put_price_at_expiry(self):
        """Test put price at expiration equals intrinsic value."""
        put = EuropeanPut(90, 100, 0.0, 0.05, 0.20)
        assert abs(put.price() - 10.0) < 1e-10


class TestPutCallParity:
    """Test put-call parity relationship."""
    
    def test_put_call_parity_holds(self):
        """Test that put-call parity holds for European options."""
        S, K, T, r, sigma = 100, 100, 1.0, 0.05, 0.20
        
        call = EuropeanCall(S, K, T, r, sigma)
        put = EuropeanPut(S, K, T, r, sigma)
        
        call_price = call.price()
        put_price = put.price()
        
        parity_holds, deviation = verify_put_call_parity(
            call_price, put_price, S, K, T, r, tolerance=0.01
        )
        
        assert parity_holds, f"Put-call parity violated by {deviation:.4f}"
    
    def test_put_call_parity_with_dividends(self):
        """Test put-call parity with dividends."""
        S, K, T, r, sigma, q = 100, 100, 1.0, 0.05, 0.20, 0.02
        
        call = EuropeanCall(S, K, T, r, sigma, q)
        put = EuropeanPut(S, K, T, r, sigma, q)
        
        call_price = call.price()
        put_price = put.price()
        
        parity_holds, deviation = verify_put_call_parity(
            call_price, put_price, S, K, T, r, q, tolerance=0.01
        )
        
        assert parity_holds, f"Put-call parity with dividends violated by {deviation:.4f}"


class TestInputValidation:
    """Test input validation."""
    
    def test_negative_spot_price(self):
        """Test that negative spot price raises error."""
        with pytest.raises(ValueError):
            EuropeanCall(-100, 100, 1.0, 0.05, 0.20)
    
    def test_negative_strike_price(self):
        """Test that negative strike price raises error."""
        with pytest.raises(ValueError):
            EuropeanCall(100, -100, 1.0, 0.05, 0.20)
    
    def test_negative_time(self):
        """Test that negative time to maturity raises error."""
        with pytest.raises(ValueError):
            EuropeanCall(100, 100, -1.0, 0.05, 0.20)
    
    def test_negative_volatility(self):
        """Test that negative volatility raises error."""
        with pytest.raises(ValueError):
            EuropeanCall(100, 100, 1.0, 0.05, -0.20)


class TestGreeksConsistency:
    """Test consistency of Greeks calculations."""
    
    def test_gamma_same_for_call_and_put(self):
        """Test that Gamma is the same for calls and puts."""
        call = EuropeanCall(100, 100, 1.0, 0.05, 0.20)
        put = EuropeanPut(100, 100, 1.0, 0.05, 0.20)
        
        assert abs(call.gamma() - put.gamma()) < 1e-10, "Gamma should be same for call and put"
    
    def test_vega_same_for_call_and_put(self):
        """Test that Vega is the same for calls and puts."""
        call = EuropeanCall(100, 100, 1.0, 0.05, 0.20)
        put = EuropeanPut(100, 100, 1.0, 0.05, 0.20)
        
        assert abs(call.vega() - put.vega()) < 1e-10, "Vega should be same for call and put"
    
    def test_delta_difference(self):
        """Test that put Delta = call Delta - 1."""
        call = EuropeanCall(100, 100, 1.0, 0.05, 0.20, 0.0)
        put = EuropeanPut(100, 100, 1.0, 0.05, 0.20, 0.0)
        
        # For zero dividend, put delta = call delta - 1
        assert abs(put.delta() - (call.delta() - 1.0)) < 1e-10


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

