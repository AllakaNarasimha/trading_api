# Project Structure

This document outlines the complete structure of the trading_api project.

## Directory Layout

```
trading_api/
│
├── docs/                           # 📚 Documentation (READ THIS FIRST)
│   ├── INDEX.md                   # Documentation index and navigation
│   ├── README.md                  # Main project documentation
│   ├── IMPORT_GUIDE.md            # How to import and use the package
│   ├── IMPORT_ARCHITECTURE.md     # Import system architecture
│   ├── IMPORT_REFACTORING_SUMMARY.md  # Refactoring details
│   ├── TOKEN_CACHING.md           # Token caching explanation
│   └── STRUCTURE.md               # This file
│
├── trading_api/                    # 🎯 Main package
│   ├── __init__.py                # Package initialization & exports
│   ├── __main__.py                # CLI entry point (python -m trading_api)
│   ├── main.py                    # Main application logic
│   │
│   ├── interfaces/                # 📋 Abstract interfaces (contracts)
│   │   ├── __init__.py
│   │   ├── authentication.py      # IAuthentication
│   │   ├── order_management.py    # IOrderManagement
│   │   ├── fund_management.py     # IFundManagement
│   │   └── price_watcher.py       # IPriceWatcher
│   │
│   ├── implementations/           # ⚙️ Concrete implementations
│   │   ├── __init__.py
│   │   ├── authentication.py      # Base authentication impl
│   │   ├── dhan_api.py            # Dhan broker implementation
│   │   └── fyers_api.py           # Fyers broker implementation
│   │
│   └── utils/                      # 🛠️ Utility modules
│       ├── __init__.py
│       ├── config.py              # Configuration (XML loader)
│       ├── token_manager.py       # Token persistence
│       └── oauth_handler.py       # OAuth callback handler
│
├── .tokens/                        # 🔐 Local token storage (git-ignored)
│   └── {broker_name}_token.json   # Cached tokens
│
├── config.xml                      # ⚙️ Configuration file
├── requirements.txt               # 📦 Python dependencies
├── setup.py                       # 📦 setuptools configuration
├── pyproject.toml                 # 📦 Modern Python packaging
├── MANIFEST.in                    # 📦 Package manifest
├── .gitignore                     # 🔒 Git ignore rules
└── .gitattributes                 # 📝 Git attributes (optional)
```

## Module Purpose

### Interfaces (Abstract Contracts)
- `IAuthentication` - Login and token management
- `IOrderManagement` - Order operations (CRUD)
- `IFundManagement` - Account and fund information
- `IPriceWatcher` - Market price and quote data

### Implementations
- `AuthenticationImpl` - Base authentication logic
- `DhanAPI` - Dhan trading platform adapter
- `FyersAPI` - Fyers trading platform adapter

### Utilities
- `Config` - XML configuration loading
- `TokenManager` - Local token persistence
- `OAuthCallbackHandler` - OAuth redirect handling

## File Relationships

```
User Code
    ↓
trading_api/__init__.py (main entry point)
    ├── Exports interfaces
    ├── Exports implementations
    └── Exports utilities
        ↓
    implementations/*.py (broker adapters)
        ├── Uses: interfaces/
        └── Uses: utils/
            ├── Config (XML loading)
            ├── TokenManager (caching)
            └── OAuthCallbackHandler (auth)
```

## Key Files

| File | Purpose | Size |
|------|---------|------|
| `trading_api/__init__.py` | Package root & exports | <50 LOC |
| `trading_api/__main__.py` | CLI entry point | <10 LOC |
| `trading_api/main.py` | Application logic | ~80 LOC |
| `trading_api/implementations/dhan_api.py` | Dhan implementation | ~450 LOC |
| `trading_api/implementations/fyers_api.py` | Fyers implementation | ~500 LOC |
| `trading_api/utils/config.py` | XML config loader | ~100 LOC |
| `trading_api/utils/token_manager.py` | Token persistence | ~100 LOC |
| `trading_api/utils/oauth_handler.py` | OAuth callbacks | ~150 LOC |

## Import Relationships

```
Within Package (relative imports):
├── interfaces/ → (no imports from others)
├── implementations/ 
│   ├── → interfaces/
│   ├── → utils/config.py
│   ├── → utils/token_manager.py
│   └── → utils/oauth_handler.py
└── utils/ → (some interdependencies)

Entry Points (absolute imports):
├── trading_api/__init__.py → all modules
├── trading_api/__main__.py → main.py
└── trading_api/main.py → implementations & utils

External Users (absolute imports):
└── from trading_api import DhanAPI, FyersAPI, Config
```

## Configuration Files

### `config.xml`
- Broker credentials (app_id, app_secret, access_token)
- API endpoints
- Callback URLs
- General settings (timeout, logging level)

### `requirements.txt`
- Production dependencies: requests, fyers-apiv3, dhanhq, certifi
- Development dependencies: pytest, black, flake8, mypy
- Optional dependencies: pandas, numpy, aiohttp

### `setup.py` & `pyproject.toml`
- Package metadata (name, version, author)
- Entry points (CLI command: `trading-api`)
- Dependency specifications
- Build configuration

## Documentation Files

| File | Content |
|------|---------|
| `docs/INDEX.md` | Documentation navigation |
| `docs/README.md` | Main project documentation |
| `docs/IMPORT_GUIDE.md` | Import patterns & usage |
| `docs/IMPORT_ARCHITECTURE.md` | Import system details |
| `docs/IMPORT_REFACTORING_SUMMARY.md` | Refactoring history |
| `docs/TOKEN_CACHING.md` | Token caching system |
| `docs/STRUCTURE.md` | This file |

## Adding New Features

### Add New Trading Platform
1. Create `trading_api/implementations/new_broker_api.py`
2. Implement all interfaces (IAuthentication, etc.)
3. Update `trading_api/implementations/__init__.py`
4. Add configuration section in `config.xml`
5. Add tests in `tests/` (if applicable)

### Add New Utility
1. Create file in `trading_api/utils/`
2. Export in `trading_api/utils/__init__.py`
3. Export in main `trading_api/__init__.py` if public
4. Document in relevant docs file

### Add New Interface
1. Create `trading_api/interfaces/new_interface.py`
2. Define ABC (Abstract Base Class)
3. Export in `trading_api/interfaces/__init__.py`
4. Export in main `trading_api/__init__.py`
5. Implement in all broker classes

## Dependency Graph

```
External Libraries
├── requests (HTTP)
├── fyers-apiv3 (Fyers API)
├── dhanhq (Dhan API)
└── certifi (SSL certificates)

↓

trading_api/
├── interfaces/ (no external deps)
├── implementations/ (uses external + interfaces + utils)
├── utils/ (uses external)
└── main.py (uses all)
```

## Testing Structure (Future)

```
tests/
├── test_dhan_api.py
├── test_fyers_api.py
├── test_config.py
├── test_token_manager.py
└── conftest.py
```

## Environment & Secrets

```
.env (not in repo)
├── DHAN_CLIENT_ID
├── DHAN_APP_SECRET
├── FYERS_APP_ID
├── FYERS_APP_SECRET
└── API_TIMEOUT

.tokens/ (git-ignored)
├── dhan_token.json
└── fyers_token.json

config.xml (in repo with placeholders)
├── Placeholder values
├── Settings
└── Endpoint URLs
```

## Clean Architecture

```
Presentation Layer (main.py, CLI)
          ↓
Business Logic (implementations)
          ↓
Abstraction Layer (interfaces)
          ↓
Data/External Services (utils)
```

This structure ensures:
- ✅ Separation of concerns
- ✅ Easy to test
- ✅ Easy to extend
- ✅ Easy to maintain
- ✅ Clear dependencies
