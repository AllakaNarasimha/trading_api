"""
TOKEN CACHING AND AUTHENTICATION FLOW
=====================================

This document explains how token caching works in both Dhan and Fyers implementations.

## Overview

Both implementations now support automatic token caching. After the first successful 
login (whether via direct token or OAuth flow), the access token is saved locally 
in the .tokens/ directory. On subsequent runs, the cached token is used first for 
faster authentication without requiring browser login or credential input.

## File Structure

Tokens are stored in:
- .tokens/dhan_token.json      - Dhan API access token
- .tokens/fyers_token.json     - Fyers API access token

## Authentication Flow - Dhan API

### Priority Order:
1. **Cached Token** (if .tokens/dhan_token.json exists)
   - Loads token from file
   - Validates token with API call
   - If valid → Authenticated immediately ✓
   - If expired → Deletes cached file, proceeds to step 2

2. **Direct Token** (from config.xml access_token)
   - Uses provided token
   - Validates with API call
   - Saves to cache for future use
   - If valid → Authenticated ✓

3. **OAuth Flow** (using app_id + app_secret)
   - Generates consent from auth server
   - Opens browser for user login
   - Receives authorization code via callback
   - Exchanges code for access token
   - Saves to cache for future use
   - Authenticated ✓

### Example Flow:

**First Run:**
```
authenticate(dhan_config)
  ↓
  No cached token found
  ↓
  Direct token provided in config
  ↓
  Validate token with API
  ↓
  Save to .tokens/dhan_token.json
  ↓
  ✓ Authenticated
```

**Second Run (same credentials):**
```
authenticate(dhan_config)
  ↓
  Load from .tokens/dhan_token.json
  ↓
  Validate cached token
  ↓
  ✓ Authenticated (instant, no OAuth needed)
```

**If Cached Token Expires:**
```
authenticate(dhan_config)
  ↓
  Load from .tokens/dhan_token.json
  ↓
  Validation fails
  ↓
  Delete cached file
  ↓
  Try direct token from config
  ↓
  Save new token to cache
  ↓
  ✓ Authenticated
```

## Authentication Flow - Fyers API

### Priority Order:
1. **Cached Token** (if .tokens/fyers_token.json exists)
   - Loads token from file
   - Creates session with cached token
   - If valid → Authenticated immediately ✓
   - If expired → Deletes cached file, proceeds to step 2

2. **Direct Token** (from config.xml access_token)
   - Uses provided token
   - Creates session with token
   - Saves to cache for future use
   - Authenticated ✓

3. **OAuth Flow** (using app_id + app_secret)
   - Opens browser to authorization URL
   - User logs in and grants permission
   - Receives authorization code via callback
   - Exchanges code for access token
   - Creates session with token
   - Saves to cache for future use
   - Authenticated ✓

### Example Flow:

**First OAuth Run:**
```
authenticate(fyers_config with app_id + app_secret)
  ↓
  No cached token found
  ↓
  Browser opens to Fyers login
  ↓
  User logs in
  ↓
  Callback returns auth code
  ↓
  Exchange code for access token
  ↓
  Save to .tokens/fyers_token.json
  ↓
  ✓ Authenticated
```

**Second Run (cached token):**
```
authenticate(fyers_config)
  ↓
  Load from .tokens/fyers_token.json
  ↓
  Create session with cached token
  ↓
  ✓ Authenticated (instant, no browser needed)
```

## Code Examples

### Using Cached Tokens:

```python
from trading_api.implementations import DhanAPI, FyersAPI
from trading_api.utils import Config, TokenManager

config = Config()
config.load_from_xml('config.xml')

# First run - will authenticate and cache token
dhan = DhanAPI()
if dhan.authenticate(config.get_dhan_config()):
    print("Dhan authenticated")
    # Token saved to .tokens/dhan_token.json

# Later run - will use cached token (instant)
dhan2 = DhanAPI()
if dhan2.authenticate(config.get_dhan_config()):
    print("Dhan authenticated using cached token")
```

### Manual Token Management:

```python
from trading_api.utils import TokenManager

token_mgr = TokenManager()

# Check if token exists
if token_mgr.token_exists('dhan'):
    print("Cached token found")
    
# Load token manually
token_data = token_mgr.load_token('dhan')
print(f"Token: {token_data['access_token']}")

# Clear token for fresh authentication
token_mgr.delete_token('dhan')
token_mgr.delete_token('fyers')
token_mgr.clear_all_tokens()
```

## Token Storage Structure

### .tokens/dhan_token.json:
```json
{
  "access_token": "YOUR_DHAN_ACCESS_TOKEN",
  "client_id": "YOUR_DHAN_CLIENT_ID"
}
```

### .tokens/fyers_token.json:
```json
{
  "access_token": "YOUR_FYERS_ACCESS_TOKEN"
}
```

## Security Considerations

⚠️ Important:
- Token files are stored in plain text in .tokens/ directory
- Add .tokens/ to .gitignore to avoid committing tokens
- Never commit token files to version control
- Treat .tokens/ directory like .env file with secrets
- For production, consider encrypted token storage

### Recommended .gitignore entry:
```
.tokens/
*.token.json
```

## Token Expiration

**Dhan API:**
- Direct tokens expire after 24 hours
- Cached tokens are re-validated on each authentication attempt
- Expired tokens are automatically deleted and fresh auth is performed

**Fyers API:**
- Tokens provided via OAuth or direct method
- Session validates token on creation
- Expired cached tokens trigger fresh authentication

## Clearing Cached Tokens

To force fresh authentication (useful for testing or account changes):

```python
from trading_api.utils import TokenManager

token_mgr = TokenManager()

# Clear specific broker
token_mgr.delete_token('dhan')
token_mgr.delete_token('fyers')

# Or clear all at once
token_mgr.clear_all_tokens()
```

Then re-run authentication - it will use credentials from config.xml or OAuth flow.

## Troubleshooting

**Problem: "Token validation failed"**
- Token may be expired
- Clear token: `token_mgr.delete_token('dhan')`
- Re-authenticate with fresh credentials

**Problem: Still prompts for browser login after first auth**
- Check if .tokens/fyers_token.json exists
- Verify token file is readable
- Check if cached token is valid

**Problem: Can't find cached token**
- Ensure .tokens/ directory was created
- Check file permissions
- Verify token file naming: {broker_name}_token.json

## TokenManager API Reference

```python
class TokenManager:
    save_token(broker_name: str, token_data: Dict) -> bool
    load_token(broker_name: str) -> Optional[Dict]
    delete_token(broker_name: str) -> bool
    token_exists(broker_name: str) -> bool
    clear_all_tokens() -> bool
```

All methods include error handling and informative console messages.
"""
