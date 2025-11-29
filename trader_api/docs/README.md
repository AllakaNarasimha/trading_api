# Trading API

A unified Python interface for multiple trading platforms including Dhan and Fyers with advanced authentication, token management, and real-time data capabilities.

## Features

- **Unified Interface**: Consistent API across multiple trading platforms
- **Advanced Authentication**: OAuth flow, token caching, and automatic refresh
- **Order Management**: Place, modify, and cancel orders with full lifecycle tracking
- **Fund Management**: Real-time balance, holdings, and position monitoring
- **Price Watching**: Real-time and historical price data with WebSocket support
- **Token Security**: Secure token caching with automatic expiration handling
- **Cross-Platform**: Windows, macOS, and Linux support with SSL certificate handling
- **Extensible Architecture**: Easy to add new trading platforms

## Project Structure

```
trading_api/
│
├── interfaces/              # Abstract interfaces (contracts)
│   ├── __init__.py
│   ├── authentication.py    # Authentication interface
│   ├── order_management.py  # Order management interface
│   ├── fund_management.py   # Fund management interface
│   └── price_watcher.py     # Price watching interface
│
├── implementations/         # Concrete implementations
│   ├── __init__.py
│   ├── dhan_api.py          # Dhan platform implementation
│   └── fyers_api.py         # Fyers platform implementation
│
├── utils/                   # Utility modules
│   ├── __init__.py
│   ├── config.py            # XML configuration management
│   ├── token_manager.py     # Secure token caching
│   ├── oauth_handler.py     # OAuth callback handling
│   └── curl_token_exchange.py # Curl-based token exchange
│
├── __init__.py
├── main.py                  # Main entry point with authentication testing
├── requirements.txt         # Core dependencies
└── config.xml              # Configuration file
```

## Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager

### Option 1: Development Mode (Recommended)

```bash
git clone <repository-url>
cd trading_api

# Create virtual environment
python -m venv .venv
# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# Install core dependencies
pip install -r requirements.txt

# Install in development mode (editable)
pip install -e .
```

### Option 2: Standard Installation

```bash
# Install from source
pip install -r requirements.txt
pip install .
```

### Dependencies

**Core Dependencies:**
- `requests>=2.28.0` - HTTP client library
- `certifi>=2023.0.0` - SSL certificate bundle
- `python-certifi-win32>=1.6.0` - Windows SSL certificate support
- `fyers-apiv3>=3.1.7` - Fyers API SDK
- `dhanhq>=2.0.2` - Dhan HQ API SDK

**Optional Dependencies:**
```bash
# Data analysis features
pip install pandas numpy

# Async operations
pip install aiohttp

# Development tools
pip install pytest black flake8 mypy sphinx sphinx-rtd-theme
```

## Quick Start

### As a Standalone Application

```bash
# From the project directory
python -m trading_api

# Or directly
python trading_api/main.py
```

### As an Installed Library

```python
# In any Python project (after: pip install -e .)
from trading_api.implementations import DhanAPI, FyersAPI
from trading_api.utils import Config

# Load configuration from XML
config = Config()
config.load_from_xml('config.xml')

# Initialize and authenticate Dhan API
dhan = DhanAPI()
dhan_config = config.get_dhan_config()
dhan.authenticate(dhan_config)
balance = dhan.get_balance()
print(f"Dhan Balance: {balance}")

# Initialize and authenticate Fyers API
fyers = FyersAPI()
fyers_config = config.get_fyers_config()
fyers.authenticate(fyers_config)
fyers_balance = fyers.get_balance()
print(f"Fyers Balance: {fyers_balance}")
```

## Usage

### Configuration

Create a `config.xml` file in the project root with your API credentials:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<config>
    <dhan>
        <client_id>your_dhan_client_id</client_id>
        <access_token>your_dhan_access_token</access_token>
    </dhan>
    <fyers>
        <app_id>your_fyers_app_id</app_id>
        <app_secret>your_fyers_app_secret</app_secret>
        <redirect_uri>http://localhost:8080</redirect_uri>
    </fyers>
</config>
```

### Authentication

#### Dhan API Authentication

The Dhan API uses a direct access token approach:

```python
from trading_api.implementations.dhan_api import DhanAPI

# Initialize with credentials
dhan_api = DhanAPI(client_id="your_client_id", access_token="your_token")

# Authenticate
dhan_api.authenticate()
```

#### Fyers API Authentication

The Fyers API uses OAuth 2.0 with manual token exchange:

```python
from trading_api.implementations.fyers_api import FyersAPI

# Initialize with credentials
fyers_api = FyersAPI(app_id="your_app_id", app_secret="your_app_secret", redirect_uri="http://localhost:8080")

# Start authentication flow
auth_url = fyers_api.get_authorization_url()
print(f"Visit this URL to authorize: {auth_url}")

# After user authorizes, get the auth code from the redirect
auth_code = input("Enter the authorization code from the redirect URL: ")

# Exchange for access token
fyers_api.authenticate(auth_code)
```

**Note:** The Fyers implementation uses a manual curl-based token exchange to work around SSL certificate issues in the official library.

### Basic Operations

```python
# Get account balance
balance = api.get_balance()

# Get holdings
holdings = api.get_holdings()

# Place an order
order_response = api.place_order(
    symbol="NSE:RELIANCE-EQ",
    side="BUY",
    quantity=1,
    order_type="MARKET"
)

# Get order status
order_status = api.get_order_status(order_id)
```

### Testing Authentication

Run the main test script to verify both APIs are working:

```bash
python -m trading_api
```

This will test authentication for both Dhan and Fyers APIs and display the results.

### Working with Orders

```python
# Place an order
order_response = api.place_order({
    'symbol': 'INFY',
    'quantity': 1,
    'price': 1500,
    'order_type': 'LIMIT',
    'side': 'BUY'
})

order_id = order_response['order_id']

# Get order status
status = api.get_order_status(order_id)

# Modify order
api.modify_order(order_id, {
    'price': 1510,
    'quantity': 2
})

# Cancel order
api.cancel_order(order_id)

# Get all orders
all_orders = api.get_all_orders()
```

### Price Watching

```python
# Get current price
price = api.get_price('INFY')
print(f"LTP: {price['ltp']}")

# Get quotes for multiple symbols
quotes = api.get_quotes(['INFY', 'TCS', 'WIPRO'])

# Subscribe to price updates
def price_callback(symbol, price_data):
    print(f"{symbol}: {price_data}")

api.subscribe_to_price('INFY', price_callback)

# Get historical data
historical = api.get_historical_data('INFY', '1d', 30)

# Get option chain data
option_chain = api.get_option_chain('NSE:TCS-EQ', strikecount=1)
print(f"Call OI: {option_chain['data']['callOi']}")
print(f"Put OI: {option_chain['data']['putOi']}")
```

### Market Status (No Login Required)

```python
# Check if market is currently open
status = api.is_market_open("equity")
print(f"Market Open: {status['is_open']}")

# Get market status
market_status = api.get_market_status()
print(f"Equity: {market_status['equity']['is_open']}")

# Get trading holidays
holidays = api.get_trading_holidays("CM")

# Get trading hours
hours = api.get_trading_hours("equity")
```

## Interfaces

### IAuthentication
Handles API authentication and token management.

**Methods:**
- `authenticate(credentials)` - Authenticate with the API
- `get_token()` - Get current authentication token
- `refresh_token()` - Refresh authentication token
- `is_authenticated()` - Check authentication status

### IOrderManagement
Manages order operations (place, modify, cancel).

**Methods:**
- `place_order(order_details)` - Place a new order
- `modify_order(order_id, modification_details)` - Modify an existing order
- `cancel_order(order_id)` - Cancel an order
- `get_order_status(order_id)` - Get order status
- `get_all_orders()` - Get all orders

### IFundManagement
Manages account balance and fund information.

**Methods:**
- `get_balance()` - Get account balance
- `get_holdings()` - Get current holdings
- `get_positions()` - Get open positions
- `get_margin_requirement(symbol, quantity)` - Get margin requirement

### IPriceWatcher
Provides price and market data functionality.

**Methods:**
- `get_price(symbol)` - Get current price
- `get_quotes(symbols)` - Get quotes for multiple symbols
- `subscribe_to_price(symbol, callback)` - Subscribe to price updates
- `unsubscribe_from_price(symbol)` - Unsubscribe from price updates
- `get_historical_data(symbol, interval, period)` - Get historical data
- `get_market_status()` - Get NSE market status (no authentication required)
- `get_trading_holidays(market_type)` - Get NSE trading holidays (no authentication required)
- `get_trading_hours(market_type)` - Get NSE trading hours (no authentication required)
- `is_market_open(market_type)` - Check if NSE market is currently open (no authentication required)

## Running the Application

```bash
python trading_api/main.py
```

## Fyers API Implementation Notes

Due to SSL certificate issues and endpoint bugs in the official `fyers-apiv3` library, this implementation uses a manual curl-based token exchange for authentication. The process involves:

1. **Authorization URL Generation**: Standard OAuth 2.0 flow to get user consent
2. **Manual Token Exchange**: Using curl commands to exchange the authorization code for access tokens
3. **SHA-256 Hashing**: The `appIdHash` is calculated as `SHA-256(app_id:app_secret)`
4. **Token Caching**: Access tokens are cached in JSON files for reuse

### Token Exchange Process

```python
# The curl command used internally:
curl -X POST "https://api-t1.fyers.in/api/v3/token" \
  -H "Content-Type: application/json" \
  -d '{
    "grant_type": "authorization_code",
    "appIdHash": "'$(echo -n "app_id:app_secret" | sha256sum | cut -d' ' -f1)'",
    "code": "authorization_code",
    "redirect_uri": "http://localhost:8080"
  }'
```

This approach ensures reliable authentication even when the official library has issues.

## Dhan API Implementation Notes

The Dhan API uses the `dhanhq` library with proper `DhanContext` initialization:

```python
from dhanhq import dhanhq, DhanContext

# Create context with client_id and access_token
dhan_context = DhanContext(client_id, access_token)

# Initialize the client
dhan_client = dhanhq(dhan_context)
```

This ensures compatibility with the latest `dhanhq>=2.0.2` library API.

## NSE Market Status (No Authentication Required)

Access NSE market data without any login credentials:

```python
from trading_api.utils import nse_market_status
from datetime import datetime, timedelta

# Check if market is open right now
status = nse_market_status.is_market_open("equity")
print(f"Market Open: {status['is_open']}")
print(f"Session: {status['session']}")
print(f"Message: {status['message']}")

# Get trading hours
hours = nse_market_status.get_trading_hours("equity")
print(f"Regular: {hours['regular']['start']} - {hours['regular']['end']}")

# Get trading holidays
holidays = nse_market_status.get_holidays("CM")
print(f"Total Holidays: {len(holidays)}")

# Check if today is a holiday
is_today_holiday = nse_market_status.is_holiday(datetime.now(), "CM")

# Get next trading day
next_day = nse_market_status.get_next_trading_day()

# Get trading days between dates
start = datetime.now()
end = start + timedelta(days=30)
trading_days = nse_market_status.get_trading_days_between(start, end)

# Get comprehensive market status
market_status = nse_market_status.get_market_status()
```

**Features:**
- ✅ No authentication required
- ✅ Real-time market status check
- ✅ NSE trading holidays for all markets
- ✅ Trading hours for equity and derivatives
- ✅ Holiday and weekend detection
- ✅ Trading day calculations
- ✅ Caching for performance
- ✅ Fallback holidays if API unavailable

**Market Types:**
- **CM (Capital Market)** - Equity trading
- **FO (Futures & Options)** - Derivatives trading

**Trading Sessions:**
- **Pre-open** - Market preparation (09:00-09:15 for equity)
- **Regular** - Regular trading hours (09:15-15:30)
- **Post-close** - After market closes (15:40-16:00 for equity)

## Development

### Packaging and Distribution

Create distribution packages for PyPI or local installation:

```bash
# Clean previous builds and cache
# On Unix/Linux/macOS:
rm -rf dist/ build/ *.egg-info/
pip cache purge

# On Windows (PowerShell):
Get-Item dist/,build/,*.egg-info/ -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force
pip cache purge

# Install build tools
pip install build twine

# Create distribution packages
python -m build

# Or using setup.py (legacy)
python setup.py clean --all
python setup.py sdist bdist_wheel

# Upload to PyPI (optional)
twine upload dist/*
```

The `dist/` directory will contain:
- `.tar.gz` source distribution
- `.whl` wheel distribution (preferred for installation)

**Quick packaging command:**
```bash
# On Unix/Linux/macOS:
rm -rf dist/ build/ *.egg-info/ && pip cache purge && python -m build

# On Windows (PowerShell):
Get-Item dist/,build/,*.egg-info/ -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force; pip cache purge; python -m build
```

### Running Tests

```bash
pytest tests/
```

### Code Quality

```bash
# Format code
black trading_api/

# Check code quality
flake8 trading_api/

# Type checking
mypy trading_api/
```

## Adding a New Trading Platform

1. Create a new implementation file in `implementations/`
2. Import required interfaces in the new file
3. Implement all required interface methods
4. Update `implementations/__init__.py` to export the new class
5. Add configuration for the new platform in `utils/config.py`

Example:

```python
# implementations/my_broker_api.py
from ..interfaces import (
    IAuthentication,
    IOrderManagement,
    IFundManagement,
    IPriceWatcher
)

class MyBrokerAPI(IAuthentication, IOrderManagement, 
                   IFundManagement, IPriceWatcher):
    # Implement all methods
    pass
```

## Error Handling

All methods return either:
- Boolean values for success/failure operations
- Dictionary responses for data operations
- List responses for multiple data items
- Exception messages in error field of response

```python
response = api.place_order(order_details)
if 'error' in response:
    print(f"Error: {response['error']}")
else:
    print(f"Order ID: {response['order_id']}")
```

## Logging

Logging is configured based on the `LOG_LEVEL` environment variable. By default, logs are written to the file specified in `LOG_FILE`.

## Security Considerations

- Never commit `.env` files with sensitive credentials
- Use environment variables for API keys
- Implement proper token refresh mechanisms
- Validate all input parameters before API calls
- Use HTTPS for all API communications

## Contributing

Contributions are welcome! Please follow these guidelines:
- Follow PEP 8 style guide
- Add docstrings to all functions and classes
- Write tests for new features
- Update README with new functionality

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues, questions, or suggestions, please create an issue in the repository.

## Future Enhancements

- [ ] WebSocket support for real-time updates
- [ ] Async/await support
- [ ] Caching mechanism for frequently accessed data
- [ ] Advanced order types (OCO, bracket orders)
- [ ] Portfolio analytics
- [ ] Risk management tools
- [ ] Database persistence layer
- [ ] REST API wrapper
- [ ] CLI interface
- [ ] Mobile app support
