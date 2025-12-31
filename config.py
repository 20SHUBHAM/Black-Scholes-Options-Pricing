"""Configuration settings for the Black-Scholes Validator."""

# Risk-free rate (US 10-year Treasury yield, update as needed)
RISK_FREE_RATE = 0.045  # 4.5%

# Monte Carlo simulation parameters
MC_SIMULATIONS = 10000
MC_TIME_STEPS = 252  # Daily steps for 1 year

# Statistical parameters
CONFIDENCE_LEVEL = 0.95
BOOTSTRAP_ITERATIONS = 1000

# Data fetching
CACHE_EXPIRY_MINUTES = 5

# Numerical methods
IV_TOLERANCE = 1e-6
IV_MAX_ITERATIONS = 100
IV_INITIAL_GUESS = 0.3

# Visualization
PLOTLY_TEMPLATE = "plotly_white"
COLOR_CALL = "#2E86AB"
COLOR_PUT = "#A23B72"

