# Trading API Documentation

Welcome to the Trading API documentation! This folder contains all the guides and references for using and developing the trading_api package.

## 📚 Documentation Files

### Getting Started
- **[README.md](README.md)** - Main project documentation with features, installation, and usage examples

### Guides & How-To
- **[IMPORT_GUIDE.md](IMPORT_GUIDE.md)** - Complete guide on how to import and use the package in different scenarios
- **[TOKEN_CACHING.md](TOKEN_CACHING.md)** - Explanation of the token caching system and how it works

### Technical Details
- **[IMPORT_ARCHITECTURE.md](IMPORT_ARCHITECTURE.md)** - Technical architecture of the import system
- **[IMPORT_REFACTORING_SUMMARY.md](IMPORT_REFACTORING_SUMMARY.md)** - Summary of import system refactoring

## Quick Navigation

### For Users
1. Start with [README.md](README.md) for overview and installation
2. Check [IMPORT_GUIDE.md](IMPORT_GUIDE.md) for usage patterns
3. See [TOKEN_CACHING.md](TOKEN_CACHING.md) to understand token persistence

### For Developers
1. Review [IMPORT_ARCHITECTURE.md](IMPORT_ARCHITECTURE.md) for import structure
2. Read [IMPORT_REFACTORING_SUMMARY.md](IMPORT_REFACTORING_SUMMARY.md) for implementation details
3. Refer to [README.md](README.md) for contribution guidelines

## Key Features

✅ **Unified API Interface** - Single interface for multiple trading platforms
✅ **OAuth Authentication** - Secure browser-based login flows
✅ **Token Caching** - Persistent token storage across sessions
✅ **Order Management** - Place, modify, and cancel orders
✅ **Cross-Platform** - Works on Windows, Linux, and macOS

## Supported Brokers

- **Dhan** - Full integration with Dhan trading platform
- **Fyers** - Full integration with Fyers trading platform
- **Extensible** - Easy to add new brokers

## Quick Start

```python
from trading_api import DhanAPI, Config

api = DhanAPI()
config = Config()
config.load_from_xml('config.xml')
api.authenticate(config.get_dhan_config())

balance = api.get_balance()
print(balance)
```

## Documentation Structure

```
docs/
├── README.md                          # Main project documentation
├── IMPORT_GUIDE.md                   # How to import and use
├── IMPORT_ARCHITECTURE.md            # Import system details
├── IMPORT_REFACTORING_SUMMARY.md     # Refactoring summary
├── TOKEN_CACHING.md                  # Token caching explained
└── INDEX.md                          # This file
```

## Support & Issues

- Check existing documentation for common issues
- See README.md for troubleshooting
- Create an issue in the repository for bugs or feature requests

## Version

Current Version: **1.0.0**

Last Updated: November 2025
