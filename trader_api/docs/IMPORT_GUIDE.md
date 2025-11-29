# Import Guide for trading_api

This document explains how to import and use the `trading_api` package in different scenarios.

## Installation

### Option 1: Development Installation (Local)

```bash
# Clone or navigate to the project directory
cd trading_api

# Install in development mode
pip install -e .
```

### Option 2: Production Installation

```bash
# Install from PyPI (when published)
pip install trading-api

# Or install from GitHub
pip install git+https://github.com/yourusername/trading_api.git
```

## Import Patterns

### Pattern 1: Import from Package Root (Recommended)

**When to use:** This is the standard way and works whether the package is installed or run as a standalone app.

```python
# Import main classes
from trading_api.implementations import DhanAPI, FyersAPI
from trading_api.interfaces import (
    IAuthentication,
    IOrderManagement,
    IFundManagement,
    IPriceWatcher,
)
from trading_api.utils import Config, TokenManager

# Usage example
api = DhanAPI()
config = Config()
config.load_from_xml('config.xml')
dhan_config = config.get_dhan_config()
api.authenticate(dhan_config)
```

### Pattern 2: Import Specific API

```python
# Import specific broker API
from trading_api.implementations import DhanAPI

dhan = DhanAPI()
```

### Pattern 3: Import All Available Components

```python
# Import everything from trading_api
import trading_api

# Access components
api = trading_api.FyersAPI()
config = trading_api.Config()
auth_handler = trading_api.BaseOAuthCallbackHandler()
```

### Pattern 4: Import as Alias (Recommended for clarity)

```python
import trading_api as ta

# Use aliased imports
dhan_api = ta.DhanAPI()
fyers_api = ta.FyersAPI()
config = ta.Config()
```

## Within Package - Internal Imports

When working within the package codebase, use relative imports:

```python
# In trading_api/implementations/dhan_api.py
from ..interfaces.authentication import IAuthentication
from ..utils.config import Config
from ..utils.token_manager import TokenManager

# In trading_api/utils/config.py
# (No relative imports needed for standard library imports)
```

## Module Structure

```
trading_api/
├── __init__.py              # Main package export
├── main.py                  # Standalone CLI entry point
├── interfaces/              # Abstract interfaces
│   ├── __init__.py
│   ├── authentication.py
│   ├── order_management.py
│   ├── fund_management.py
│   └── price_watcher.py
├── implementations/         # Concrete implementations
│   ├── __init__.py
│   ├── dhan_api.py
│   ├── fyers_api.py
│   └── authentication.py
└── utils/                   # Utility functions
    ├── __init__.py
    ├── config.py
    ├── token_manager.py
    └── oauth_handler.py
```

## Available Exports

All classes and utilities available from `trading_api`:

### Interfaces
- `IAuthentication` - Authentication interface
- `IOrderManagement` - Order management interface
- `IFundManagement` - Fund management interface
- `IPriceWatcher` - Price watching interface

### Implementations
- `DhanAPI` - Dhan broker implementation
- `FyersAPI` - Fyers broker implementation
- `AuthenticationImpl` - Authentication implementation

### Utilities
- `Config` - Configuration loader (XML)
- `TokenManager` - Token persistence manager
- `BaseOAuthCallbackHandler` - Base OAuth callback handler
- `OAuthCallbackServer` - OAuth callback server
- `FyersOAuthCallbackHandler` - Fyers OAuth handler
- `DhanOAuthCallbackHandler` - Dhan OAuth handler

## Usage Examples

### Standalone Application

```python
#!/usr/bin/env python3
from trading_api.implementations import DhanAPI, FyersAPI
from trading_api.utils import Config

def main():
    config = Config()
    config.load_from_xml('config.xml')
    
    # Authenticate with Dhan
    dhan = DhanAPI()
    if dhan.authenticate(config.get_dhan_config()):
        balance = dhan.get_balance()
        print(f"Dhan Balance: {balance}")
    
    # Authenticate with Fyers
    fyers = FyersAPI()
    if fyers.authenticate(config.get_fyers_config()):
        balance = fyers.get_balance()
        print(f"Fyers Balance: {balance}")

if __name__ == '__main__':
    main()
```

### As an Installed Library

```python
# In your project (after pip install trading-api)
from trading_api import DhanAPI, Config

config = Config()
# ... use config ...

dhan = DhanAPI()
dhan.authenticate(config.get_dhan_config())
orders = dhan.get_all_orders()
```

### In a Web Application (Flask/FastAPI)

```python
from flask import Flask
from trading_api.implementations import FyersAPI, DhanAPI
from trading_api.utils import Config

app = Flask(__name__)

# Initialize APIs
config = Config()
config.load_from_xml('config.xml')

dhan_api = DhanAPI()
fyers_api = FyersAPI()

@app.route('/authenticate')
def authenticate():
    dhan_status = dhan_api.authenticate(config.get_dhan_config())
    fyers_status = fyers_api.authenticate(config.get_fyers_config())
    return {
        'dhan': 'connected' if dhan_status else 'failed',
        'fyers': 'connected' if fyers_status else 'failed'
    }

@app.route('/balance')
def balance():
    return {
        'dhan': dhan_api.get_balance(),
        'fyers': fyers_api.get_balance()
    }
```

## Troubleshooting Import Issues

### Issue 1: `ModuleNotFoundError: No module named 'trading_api'`

**Solution:** Ensure the package is installed:
```bash
pip install -e .              # For development
# or
pip install trading-api       # For production
```

### Issue 2: `ImportError: cannot import name 'DhanAPI'`

**Solution:** Verify the export is in `__init__.py`:
```python
from trading_api.implementations import DhanAPI  # Correct
```

### Issue 3: Relative imports fail when running script directly

**Solution:** Use absolute imports from package root:
```python
# Don't do this when running directly:
from .implementations import DhanAPI

# Do this instead:
from trading_api.implementations import DhanAPI
```

### Issue 4: `config.xml` not found

**Solution:** Ensure config file is in the current working directory or provide absolute path:
```python
config = Config()
config.load_from_xml('/full/path/to/config.xml')
```

## Best Practices

1. **Always use absolute imports from package root** - Works in all scenarios
2. **Import only what you need** - Improves code clarity and performance
3. **Use type hints** - Makes code more maintainable
4. **Organize imports** - Standard library → Third-party → Local
5. **Document dependencies** - Keep requirements.txt and pyproject.toml updated

## Running as CLI Tool

Once installed, you can run the package as a command:

```bash
# Install in development mode
pip install -e .

# Run as command
trading-api

# Or run as module
python -m trading_api
```
