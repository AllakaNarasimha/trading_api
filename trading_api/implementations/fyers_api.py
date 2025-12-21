"""
Fyers API implementation for trading operations using Fyers API v3.
"""

import logging
import os
import subprocess
import sys
import threading
import urllib3
import webbrowser
from typing import Any, Callable, Dict, List, Optional, cast

import certifi

from trading_api.utils.curl_token_exchange import exchange_auth_code_with_curl
from trading_api.utils.expiry_instrument_fetcher import InstrumentExpiryFetcher
from trading_api.utils.instrument_reader import InstrumentReader, UrlType
from trading_api.utils.oauth_handler import FyersOAuthCallbackHandler, OAuthCallbackServer
from trading_api.utils.token_manager import TokenManager
from trading_api.utils import nse_market_status
from trading_api.utils.totp_handler import generate_totp_code, TOTPAuthenticator
from trading_api.utils.fyers_browser_auth import automated_browser_login

from ..interfaces.authentication import IAuthentication
from ..interfaces.fund_management import IFundManagement
from ..interfaces.order_management import IOrderManagement
from ..interfaces.price_watcher import IPriceWatcher

try:
    from fyers_apiv3 import fyersModel
    from fyers_apiv3.FyersWebsocket import data_ws
    from fyers_apiv3.FyersWebsocket.tbt_ws import FyersTbtSocket, SubscriptionModes
    FYERS_AVAILABLE = True
except ImportError:
    FYERS_AVAILABLE = False


# Logs directory path
logs_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'logs')
os.makedirs(logs_dir, exist_ok=True)


# Setup logging for Fyers API
def setup_fyers_logging():
    """Setup logging configuration for Fyers API."""
    # Configure logging
    log_file = os.path.join(logs_dir, 'fyers_api.log')
    
    # Create logger for FyersAPI
    logger = logging.getLogger('FyersAPI')
    logger.setLevel(logging.DEBUG)
    
    # Remove any existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # Create file handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    
    # Create console handler (optional, for development)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # Add handlers to logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


# Global logger instance
fyers_logger = setup_fyers_logging()


def ensure_ssl_certificates():
    """Ensure SSL certificates are properly configured."""
    try:
        certifi_path = certifi.where()
        
        # Verify certifi can find certificates
        if not certifi_path or not os.path.exists(certifi_path):
            fyers_logger.warning("certifi certificate bundle not found")
            fyers_logger.info("Installing/updating certifi...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "certifi"])
        
        # On Windows, also install python-certifi-win32
        if sys.platform.startswith('win'):
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", "python-certifi-win32"])
            except Exception:
                pass  # Optional package, not critical
        
        fyers_logger.info(f"SSL certificates configured: {certifi_path}")
        return True
    except Exception as e:
        fyers_logger.warning(f"Failed to ensure SSL certificates: {e}")
        return False

# Configure SSL certificates for proper HTTPS verification
try:
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    # Configure requests session with SSL verification
    os.environ['SSL_CERT_FILE'] = certifi.where()
    
    # For Windows systems, use requests with verify=False for Fyers API (API is secure)
    # This is a workaround for certificate chain issues on Windows
    if sys.platform.startswith('win'):
        _FYERS_VERIFY_SSL = False  # Fyers API uses valid certificates, chain issue is local
    else:
        _FYERS_VERIFY_SSL = True
except Exception as e:
    fyers_logger.warning(f"Failed to configure SSL: {e}")
    _FYERS_VERIFY_SSL = False


class FyersSession:
    """Wrapper for Fyers SessionModel to manage authenticated API calls."""
    
    def __init__(self, client_id: str, redirect_uri: str, response_type: str, state: str, 
                 secret_key: str, grant_type: str):
        """Initialize Fyers session with OAuth credentials."""
        if not FYERS_AVAILABLE:
            raise ImportError("fyers-apiv3 library not installed")
        
        
        
        self.session = fyersModel.SessionModel(
            client_id=client_id,
            redirect_uri=redirect_uri,
            response_type=response_type,
            state=state,
            secret_key=secret_key,
            grant_type=grant_type,
        )


class FyersAPI(IAuthentication, IOrderManagement, IFundManagement, IPriceWatcher):
    """Fyers trading API implementation using Fyers API v3."""

    def __init__(self):
        """Initialize Fyers API client."""
        # Ensure SSL certificates are properly configured
        ensure_ssl_certificates()

        if not hasattr(self, "instrument_reader"):
            self._init_instrument_reader()
        
        self._base_url = "https://api.fyers.in/api/v3"
        self._token = None
        self._access_token = None
        self._is_authenticated = False
        self._session: Optional[FyersSession] = None
        self._fyers_model = None  # FyersModel for trading operations
        self._subscriptions: Dict[str, Callable] = {}
        self._subscribed_symbols = set()
        self._channel = '1'
        self._mode = SubscriptionModes.DEPTH
        self._ws_thread = None
        self._data_ws = None
        self._data_subscriptions: Dict[str, Callable] = {}
        self._data_ws_thread = None
        self._ws = None
        self._app_id: Optional[str] = None
        self._app_secret: Optional[str] = None
        self._redirect_uri: Optional[str] = None
        self._token_manager = TokenManager()
        
        if not FYERS_AVAILABLE:
            fyers_logger.warning("fyers-apiv3 library not installed. Install with: pip install fyers-apiv3")
    
    def _init_instrument_reader(self) -> None:
        """Initialize instrument reader for market data."""
        self.InstrumentReader = InstrumentReader
        self.UrlType = UrlType
        self.instrument_reader = self.InstrumentReader("market_data")
        self.instruments_cm = self.instrument_reader.get_csv_data(self.UrlType.CM)
        self.instruments_fo = self.instrument_reader.get_csv_data(self.UrlType.FO)
        self.inst_fetcher = InstrumentExpiryFetcher(self.instruments_fo)

    def _get_funds_profile(self) -> Optional[Dict[str, Any]]:
        """Get funds profile from Fyers API with validation."""
        if not self._fyers_model:
            return None
        if self._is_authenticated is False:
            try:
                funds = self._fyers_model.funds()
                if funds and funds.get('code') == 200 and funds.get('s') == 'ok':
                    self.funds = funds
                    self._is_authenticated = True
                    return funds
                return None
            except Exception:
                return None
        if self._is_authenticated and self.funds is not None:
            self._is_authenticated = True
            return self.funds
        return None

    # ========== IAuthentication Interface Methods ==========
    def authenticate(self, credentials: Dict[str, Any]) -> List[Any]:
        """Authenticate with Fyers API v3 using OAuth flow.
        
        Args:
            credentials: Dictionary containing authentication credentials:
                - app_id: Fyers app ID (required)
                - app_secret: Fyers app secret (required)
                - callback_url: OAuth callback URL (optional, default: http://localhost:8000)
                - access_token: Direct access token (optional, bypasses OAuth flow)
                - user_id: Fyers user ID for automated login (optional)
                - password: Fyers password for automated login (optional)
                - totp_secret: TOTP secret key for 2FA (optional, base32 encoded)
                - pin: Fyers PIN for 2FA (optional, alternative to TOTP)
                - headless: Run browser in headless mode for automation (optional, default: False)
                - auto_login: Enable automated browser login (optional, default: False if user_id provided)
        
        Returns:
            ["success", apiclient] if successful, ["error", errormessage] if failed
        """
        try:
            if not FYERS_AVAILABLE:
                fyers_logger.error("fyers-apiv3 library not installed")
                return ["error", "fyers-apiv3 library not installed"]
            
            self._app_id = credentials.get('app_id')
            self._app_secret = credentials.get('app_secret')
            self._redirect_uri = credentials.get('callback_url', 'http://localhost:8000')
            
            # Method 1: Try to use cached token first
            cached_token_data = self._token_manager.load_token('fyers')
            if cached_token_data and 'access_token' in cached_token_data:
                self._token = cached_token_data['access_token']
                self._access_token = cached_token_data['access_token']
                try:
                    # Ensure required credentials are available
                    if not self._app_id or not self._app_secret or not self._redirect_uri:
                        return ["error", "Missing required credentials for cached token authentication"]
                    
                    # Type assertions for mypy
                    app_id = cast(str, self._app_id)
                    app_secret = cast(str, self._app_secret)
                    redirect_uri = cast(str, self._redirect_uri)
                    
                    self._session = FyersSession(
                        client_id=app_id,
                        redirect_uri=redirect_uri,
                        response_type=credentials.get('response_type', 'code'),
                        state=credentials.get('state', 'state123'),
                        secret_key=app_secret,
                        grant_type=credentials.get('grant_type', 'authorization_code')
                    )
                    self._session.session.set_token(self._access_token)
                    self._fyers_model = fyersModel.FyersModel(client_id=app_id, token=self._access_token, log_path=logs_dir)
                    
                    # Validate the token
                    if self._get_funds_profile():
                        return ["success", self._fyers_model]                   

                except Exception:
                    fyers_logger.warning("Cached token expired, proceeding with fresh authentication")
                    self._token_manager.delete_token('fyers')
            
            # Method 2: Try direct token from credentials
            access_token = credentials.get('access_token')
            if access_token:
                # Ensure required credentials are available
                if not self._app_id or not self._app_secret or not self._redirect_uri:
                    return ["error", "Missing required credentials for direct token authentication"]
                
                # Type assertions for mypy
                app_id = cast(str, self._app_id)
                app_secret = cast(str, self._app_secret)
                redirect_uri = cast(str, self._redirect_uri)
                
                self._token = access_token
                self._access_token = access_token
                self._session = FyersSession(
                    client_id=app_id,
                    redirect_uri=redirect_uri,
                    response_type=credentials.get('response_type', 'code'),
                    state=credentials.get('state', 'state123'),
                    secret_key=app_secret,
                    grant_type=credentials.get('grant_type', 'authorization_code')
                )
                self._session.session.set_token(access_token)
                self._fyers_model = fyersModel.FyersModel(client_id=app_id, token=access_token, log_path=logs_dir)
                
                # Validate the token
                if not self._get_funds_profile():
                    return ["error", "Token validation failed"]
                
                # Save token for future use
                self._token_manager.save_token('fyers', {
                    'access_token': access_token
                })

                fyers_logger.info("Successfully authenticated with Fyers API (cached token)")
                self._is_authenticated = True
                return ["success", self._fyers_model]
            
            # Method 3: Automated login with TOTP (if credentials provided)
            user_id = credentials.get('user_id')
            password = credentials.get('password')
            totp_secret = credentials.get('totp_secret')
            pin = credentials.get('pin')
            auto_login = credentials.get('auto_login', bool(user_id and password))
            
            if auto_login and user_id and password and (totp_secret or pin):
                fyers_logger.info("Attempting automated login with TOTP/PIN")
                try:
                    auth_code = self._automated_login(
                        user_id=user_id,
                        password=password,
                        totp_secret=totp_secret,
                        pin=pin,
                        headless=credentials.get('headless', False)
                    )
                    
                    if auth_code:
                        access_token = self._exchange_auth_code(auth_code)
                        if access_token:
                            self._token = access_token
                            self._access_token = access_token
                            self._fyers_model = fyersModel.FyersModel(
                                client_id=cast(str, self._app_id),
                                token=access_token,
                                log_path=logs_dir
                            )
                            
                            if self._get_funds_profile():
                                self._token_manager.save_token('fyers', {'access_token': access_token})
                                self._is_authenticated = True
                                fyers_logger.info("Successfully authenticated with automated TOTP login")
                                return ["success", self._fyers_model]
                except Exception as e:
                    fyers_logger.warning(f"Automated login failed: {e}, falling back to manual OAuth")
            
            # Method 4: Manual OAuth flow
            if not self._app_id or not self._app_secret:
                fyers_logger.error("app_id and app_secret required for OAuth flow")
                return ["error", "app_id and app_secret required for OAuth flow"]
            
            # Ensure app_id and app_secret are not None before proceeding
            if self._app_id is None or self._app_secret is None or self._redirect_uri is None:
                fyers_logger.error("Required credentials are missing")
                return ["error", "Required credentials are missing"]
            
            result = self._oauth_login()
            if result:
                return ["success", self._fyers_model]
            else:
                return ["error", "OAuth authentication failed"]
        except Exception as e:
            fyers_logger.error(f"Fyers authentication error: {e}")
            return ["error", str(e)]

    def _oauth_login(self) -> bool:
        """Initiate OAuth login flow using SessionModel."""
        assert self._app_id is not None
        assert self._app_secret is not None
        assert self._redirect_uri is not None
        try:
            # Initialize SessionModel with OAuth credentials
            self._session = FyersSession(
                client_id=self._app_id,
                redirect_uri=self._redirect_uri,
                response_type='code',   
                state='state',             
                secret_key=self._app_secret,
                grant_type='authorization_code'
            )
            
            # Generate authorization URL via SessionModel
            auth_url = self._session.session.generate_authcode()
            fyers_logger.info(f"Opening authorization URL: {auth_url}")
            
            # Try to open in Google Chrome incognito first, fallback to default browser
            opened = False
            if sys.platform.startswith('win'):
                chrome_paths = [
                    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
                    "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe"
                ]
                for path in chrome_paths:
                    if os.path.exists(path):
                        try:
                            subprocess.Popen([path, '--incognito', auth_url])
                            fyers_logger.info("Opened in Google Chrome incognito")
                            opened = True
                            break
                        except Exception:
                            pass
            if not opened:
                webbrowser.open(auth_url)
                fyers_logger.info("Opened in default browser")
            
            callback_server = OAuthCallbackServer(FyersOAuthCallbackHandler)
            callback_data = callback_server.listen_for_callback()
            
            if not callback_data:
                fyers_logger.error("Failed to receive authorization response")
                return False
            
            # Handle different callback data formats
            if 'access_token' in callback_data:
                # Direct access token received
                self._token = callback_data['access_token']
                self._access_token = callback_data['access_token']
                self._session.session.set_token(self._access_token)
                self._fyers_model = fyersModel.FyersModel(client_id=self._app_id, token=self._access_token, log_path=logs_dir)
                
                # Validate the token
                if not self._get_funds_profile():
                    fyers_logger.error("Token validation failed")
                    return False                
                
                # Save token for future use
                self._token_manager.save_token('fyers', {
                    'access_token': self._access_token
                })
                self._is_authenticated = True
                fyers_logger.info("Successfully authenticated with Fyers API v3")
                return True
            elif 'auth_code' in callback_data:
                # Authorization code received, exchange for token
                access_token = self._exchange_auth_code(callback_data['auth_code'])
                if not access_token:
                    fyers_logger.error("Failed to exchange authorization code for token")
                    return False
                
                self._token = access_token
                self._access_token = access_token
                self._session.session.set_token(access_token)
                self._fyers_model = fyersModel.FyersModel(client_id=self._app_id, token=access_token, log_path=logs_dir)
                
                # Validate the token
                if self._get_funds_profile() is None:
                    fyers_logger.error("Token validation failed")
                    return False               
               
                # Save token for future use
                self._token_manager.save_token('fyers', {
                    'access_token': access_token
                })
                self._is_authenticated = True
                fyers_logger.info("Successfully authenticated with Fyers API v3")
                return True
            elif 'code' in callback_data:
                # Alternative code format
                access_token = self._exchange_auth_code(callback_data['code'])
                if not access_token:
                    fyers_logger.error("Failed to exchange authorization code for token")
                    return False
                
                if not self._app_id:
                    fyers_logger.error("app_id is required")
                    return False
                
                self._token = access_token
                self._access_token = access_token
                self._session.session.set_token(access_token)
                self._fyers_model = fyersModel.FyersModel(client_id=self._app_id, token=access_token, log_path=logs_dir)
                
                # Validate the token
                if self._get_funds_profile() is None:
                    fyers_logger.error("Token validation failed")
                    return False                
               
                # Save token for future use
                self._token_manager.save_token('fyers', {
                    'access_token': access_token
                })
                self._is_authenticated = True
                fyers_logger.info("Successfully authenticated with Fyers API v3")
                return True
            else:
                fyers_logger.error("No valid authorization data received")
                return False
            
        except Exception as e:
            fyers_logger.error(f"OAuth login error: {e}")
            return False

    def _automated_login(
        self,
        user_id: str,
        password: str,
        totp_secret: Optional[str] = None,
        pin: Optional[str] = None,
        headless: bool = False
    ) -> Optional[str]:
        """Perform automated browser login with TOTP support.
        
        Args:
            user_id: Fyers user ID
            password: Fyers password
            totp_secret: TOTP secret key (base32 encoded)
            pin: Fyers PIN (alternative to TOTP)
            headless: Run browser in headless mode
            
        Returns:
            Authorization code if successful, None otherwise
        """
        try:
            # Initialize SessionModel to get auth URL
            if not self._app_id or not self._app_secret or not self._redirect_uri:
                fyers_logger.error("Required credentials missing for automated login")
                return None
            
            self._session = FyersSession(
                client_id=self._app_id,
                redirect_uri=self._redirect_uri,
                response_type='code',
                state='state',
                secret_key=self._app_secret,
                grant_type='authorization_code'
            )
            
            auth_url = self._session.session.generate_authcode()
            fyers_logger.info("Generated authorization URL for automated login")
            
            # Perform automated browser login
            auth_code = automated_browser_login(
                auth_url=auth_url,
                user_id=user_id,
                password=password,
                totp_secret=totp_secret,
                pin=pin,
                headless=headless
            )
            
            if auth_code:
                fyers_logger.info("Automated login successful")
                return auth_code
            else:
                fyers_logger.error("Automated login failed to obtain auth code")
                return None
                
        except Exception as e:
            fyers_logger.error(f"Automated login error: {e}")
            return None
    
    def _exchange_auth_code(self, auth_code: str) -> Optional[str]:
        """Exchange authorization code for access token using curl command."""
        if not self._app_id or not self._app_secret:
            fyers_logger.error("app_id and app_secret are required for token exchange")
            return None

        return exchange_auth_code_with_curl(auth_code, self._app_id, self._app_secret)

    def get_token(self) -> str:
        """Get authentication token."""
        return self._token or ""

    def refresh_token(self) -> bool:
        """Refresh authentication token."""
        try:
            if not self._is_authenticated:
                return False
            return True
        except Exception as e:
            fyers_logger.error(f"Fyers token refresh error: {e}")
            return False

    def is_authenticated(self) -> bool:
        """Check authentication status."""
        return self._is_authenticated

    def _ensure_authenticated(self) -> bool:
        """Ensure the client is authenticated."""
        if self._is_authenticated and self._fyers_model:
            # Validate the current token
            if self._get_funds_profile() is None:
                fyers_logger.info("Token validation failed, re-authenticating...")
                self._is_authenticated = False
                self._token = None
                self._access_token = None
                self._fyers_model = None
                self._token_manager.delete_token('fyers')
        
        # If not authenticated or validation failed, try to authenticate
        if not self._is_authenticated:
            if self._app_id and self._app_secret:
                result = self.authenticate({
                    'app_id': self._app_id,
                    'app_secret': self._app_secret,
                    'callback_url': self._redirect_uri or 'http://localhost:8000'
                })
                if isinstance(result, list) and result[0] == "success":
                    return True
            fyers_logger.error("Re-authentication failed")
            return False
        
        return self._is_authenticated

    # ========== IOrderManagement Interface Methods ==========
    def place_order(self, order_details: Dict[str, Any]) -> Dict[str, Any]:
        """Place order on Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return {'error': 'Not authenticated'}
            
            if not FYERS_AVAILABLE:
                return {'error': 'fyers-apiv3 library not available'}
            
            # Prepare order data as dictionary
            order_data = {
                "symbol": order_details.get('symbol', ''),
                "qty": order_details.get('quantity', 1),
                "type": self._map_order_type(order_details.get('order_type', 'LIMIT')),
                "side": self._map_side(order_details.get('side', 'BUY')),
                "productType": order_details.get('product_type', 'CNC'),
                "limitPrice": order_details.get('price', 0),
                "stopPrice": order_details.get('stop_price', 0),
                "validity": order_details.get('time_in_force', 'DAY'),
                "disclosedQty": order_details.get('disclosed_qty', 0),
                "offlineOrder": False
            }
            
            response = self._fyers_model.place_order(data=order_data)
            
            if response.get('s') == 'error':
                return {'error': response.get('message', 'Order placement failed')}
            
            return {
                'order_id': response.get('id', ''),
                'status': response.get('s', 'pending'),
                'symbol': order_details.get('symbol'),
                'qty': order_details.get('quantity'),
                'message': response.get('message', 'Order placed successfully')
            }
        except Exception as e:
            return {'error': str(e)}

    def modify_order(self, order_id: str, modification_details: Dict[str, Any]) -> Dict[str, Any]:
        """Modify order on Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return {'error': 'Not authenticated'}
            
            # Prepare modification data
            modify_data = {
                "id": order_id,
                "type": modification_details.get('type'),
                "limitPrice": modification_details.get('price', 0),
                "stopPrice": modification_details.get('stop_price', 0),
                "qty": modification_details.get('quantity', 0)
            }
            
            response = self._fyers_model.modify_order(data=modify_data)
            
            if response.get('s') == 'error':
                return {'error': response.get('message', 'Order modification failed')}
            
            return {
                'order_id': order_id,
                'status': response.get('s', 'modified'),
                'message': response.get('message', 'Order modified successfully')
            }
        except Exception as e:
            return {'error': str(e)}

    def cancel_order(self, order_id: str) -> bool:
        """Cancel order on Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return False
            
            cancel_data = {"id": order_id}
            response = self._fyers_model.cancel_order(data=cancel_data)
            if response.get('s') == 'error':
                return False
            return response.get('s') == 'ok'
        except Exception as e:
            fyers_logger.error(f"Fyers cancel order error: {e}")
            return False

    def get_order_status(self, order_id: str) -> Dict[str, Any]:
        """Get order status from Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return {'error': 'Not authenticated'}
            
            response = self._fyers_model.orderbook()
            if response.get('s') == 'error':
                return {'error': response.get('message', 'Failed to get order status')}
            orders = response.get('orderBook', [])
            order = next((o for o in orders if o.get('id') == order_id), None)
            
            if not order:
                return {'error': 'Order not found'}
            
            return {
                'order_id': order_id,
                'status': order.get('status', 'unknown'),
                'quantity': order.get('qty'),
                'price': order.get('limitPrice'),
                'filled': order.get('filledQty', 0)
            }
        except Exception as e:
            return {'error': str(e)}

    def get_all_orders(self) -> List[Dict[str, Any]]:
        """Get all orders from Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return []
            
            response = self._fyers_model.orderbook()
            if response.get('s') == 'error':
                return []
            orders = response.get('orderBook', []) if response else []
            return orders
        except Exception as e:
            fyers_logger.error(f"Fyers get all orders error: {e}")
            return []

    # ========== IFundManagement Interface Methods ==========
    def get_balance(self) -> Dict[str, Any]:
        """Get account balance from Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return {'error': 'Not authenticated'}
            
            funds = self._get_funds_profile()
            
            if not funds:
                return {'error': 'Failed to fetch funds data'}
            
            fund_limit = funds.get('fund_limit', [])
            
            # Extract balance data from the list
            balance_data = {}
            for item in fund_limit:
                title = item.get('title', '')
                equity_amount = item.get('equityAmount', 0)
                commodity_amount = item.get('commodityAmount', 0)
                balance_data[title] = {
                    'equity': equity_amount,
                    'commodity': commodity_amount
                }
            
            # Map to standard fields
            available = balance_data.get('Available Balance', {}).get('equity', 0)
            used = balance_data.get('Utilized Amount', {}).get('equity', 0)
            total = balance_data.get('Total Balance', {}).get('equity', 0)
            
            return {
                'available': available,
                'used': used,
                'total': total,
                'all_data': balance_data,
                'message': 'Balance fetched successfully'
            }
        except Exception as e:
            return {'error': str(e)}

    def get_holdings(self) -> Dict[str, Any]:
        """Get holdings from Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return {'error': 'Not authenticated'}
            
            response = self._fyers_model.holdings()
            if response.get('s') == 'error':
                return {'error': response.get('message', 'Failed to get holdings')}
            return response if response else {}
        except Exception as e:
            return {'error': str(e)}

    def get_positions(self) -> Dict[str, Any]:
        """Get positions from Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return {'error': 'Not authenticated'}
            
            response = self._fyers_model.positions()
            if response.get('s') == 'error':
                return {'error': response.get('message', 'Failed to get positions')}
            return response if response else {}
        except Exception as e:
            return {'error': str(e)}

    def get_margin_requirement(self, symbol: str, quantity: int) -> Dict[str, Any]:
        """Get margin requirement from Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return {'error': 'Not authenticated'}
            
            # Fyers API v3 does not have direct margin calculation
            # Estimate margin based on current price (assuming 10% margin)
            price_data = self.get_price(symbol)
            if 'error' in price_data:
                return {'error': 'Unable to fetch price for margin calculation'}
            
            ltp = price_data.get('ltp', 0)
            if ltp == 0:
                return {'error': 'Invalid price for margin calculation'}
            
            # Estimate margin requirement (10% of order value)
            margin_required = quantity * ltp * 0.1
            return {
                'margin_required': margin_required,
                'estimated': True,
                'assumptions': '10% margin on order value',
                'ltp': ltp,
                'quantity': quantity
            }
        except Exception as e:
            return {'error': str(e)}

    def get_price(self, symbol: str) -> Dict[str, Any]:
        """Get price from Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return {'error': 'Not authenticated'}           
            
            quote_response = self._fyers_model.quotes(
                data={"symbols": symbol}
            )

            # Check for error response
            if isinstance(quote_response, dict) and quote_response.get('s') == 'error':
                return {'error': quote_response.get('message', 'Authentication failed')}
            
            # Handle the response which is a dictionary
            if isinstance(quote_response, dict) and 'd' in quote_response and quote_response['d']:
                data = quote_response['d'][0].get('v', {})
            else:
                data = {}
                
            return {
                'symbol': symbol,
                'ltp': data.get('lp', 0),
                'bid': data.get('bid', 0),
                'ask': data.get('ask', 0),
                'open': data.get('open_price', 0),
                'high': data.get('high_price', 0),
                'low': data.get('low_price', 0),
                'close': data.get('prev_close_price', 0),
                'change': data.get('ch', 0),
                'change_percent': data.get('chp', 0),
                'volume': data.get('volume', 0),
                'atp': data.get('atp', 0),
                'spread': data.get('spread', 0),
                'exchange': data.get('exchange', ''),
                'description': data.get('description', ''),
                'short_name': data.get('short_name', ''),
                'message': 'Price fetched successfully'
            }
        except Exception as e:
            return {'error': str(e)}

    def get_quotes(self, symbols: List[str]) -> Dict[str, Dict[str, Any]]:
        """Get quotes for multiple symbols from Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return {}
            
            quotes_response = self._fyers_model.quotes(data={"symbols": ",".join(symbols)})
            
            # Cast response to dict for type checking
            quotes_response = cast(Dict[str, Any], quotes_response)
            
            if quotes_response.get('s') == 'error':
                return {}
            
            # Handle the response which could be a dictionary or nested structure
            if not isinstance(quotes_response, dict):
                return {}
                
            quotes = {}
            data_list = quotes_response.get('d', [])
            for symbol in symbols:
                item = next((item for item in data_list if item.get('n') == symbol), None)
                if item and 'v' in item:
                    data = item['v']
                else:
                    data = {}
                
                quotes[symbol] = {
                    'ltp': data.get('lp', 0),
                    'bid': data.get('bid', 0),
                    'ask': data.get('ask', 0),
                    'open': data.get('open_price', 0),
                    'high': data.get('high_price', 0),
                    'low': data.get('low_price', 0),
                    'close': data.get('prev_close_price', 0),
                    'change': data.get('ch', 0),
                    'change_percent': data.get('chp', 0),
                    'volume': data.get('volume', 0),
                    'atp': data.get('atp', 0),
                    'spread': data.get('spread', 0),
                    'exchange': data.get('exchange', ''),
                    'description': data.get('description', ''),
                    'short_name': data.get('short_name', '')
                }
            return quotes
        except Exception as e:
            return {}

    # ========== IPriceWatcher Interface Methods ==========
    def subscribe_to_price(self, symbol: str, callback: Callable) -> bool:
        """Subscribe to real-time LTP price updates from Fyers using DataSocket."""
        try:
            if not self._ensure_authenticated() or not self._session:
                return False
            
            if not FYERS_AVAILABLE:
                return False
            
            if not self._access_token:
                return False
            
            self._data_subscriptions[symbol] = callback
            
            if not self._data_ws:
                self._data_ws = data_ws.FyersDataSocket(
                    access_token=self._access_token,
                    log_path=logs_dir,
                    litemode=False,
                    write_to_file=False,
                    reconnect=True,
                    on_message=self._on_data_message,
                    on_error=self._on_data_error,
                    on_close=self._on_data_close,
                    on_connect=self._on_data_connect
                )
                self._data_ws.connect()
                self._data_ws_thread = threading.Thread(target=self._data_ws.keep_running)
                self._data_ws_thread.daemon = True
                self._data_ws_thread.start()
            
            # Subscribe to symbols
            symbols_list = list(self._data_subscriptions.keys())
            self._data_ws.subscribe(symbols=symbols_list, data_type="SymbolUpdate")
            return True
        except Exception as e:
            fyers_logger.error(f"Fyers LTP subscription error: {e}")
            return False

    # ========== WebSocket Callback Methods ==========
    def _on_ws_open(self) -> None:
        """Callback for WebSocket open."""
        fyers_logger.info("WebSocket opened")

    def _on_ws_close(self, message: str) -> None:
        """Callback for WebSocket close."""
        fyers_logger.info(f"WebSocket closed: {message}")

    def _on_ws_error(self, message: str) -> None:
        """Callback for WebSocket error."""
        fyers_logger.error(f"WebSocket error: {message}")

    def _on_depth_update(self, ticker: str, message: Dict[str, Any]) -> None:
        """Callback for depth updates."""
        if ticker in self._subscriptions:
            callback = self._subscriptions[ticker]
            callback(ticker, message)

    def _on_error_message(self, message: str) -> None:
        """Callback for error messages."""
        fyers_logger.error(f"Error message: {message}")

    def _on_data_message(self, message: Dict[str, Any]) -> None:
        """Callback for data WebSocket messages."""
        try:
            symbol = message.get('symbol')
            if symbol and symbol in self._data_subscriptions:
                callback = self._data_subscriptions[symbol]
                callback(symbol, message)
        except Exception as e:
            fyers_logger.error(f"Data WebSocket message error: {e}")

    def _on_data_error(self, message: str) -> None:
        """Callback for data WebSocket errors."""
        fyers_logger.error(f"Data WebSocket error: {message}")

    def _on_data_close(self, message: str) -> None:
        """Callback for data WebSocket close."""
        fyers_logger.info(f"Data WebSocket closed: {message}")

    def _on_data_connect(self) -> None:
        """Callback for data WebSocket connect."""
        fyers_logger.info("Data WebSocket connected")

    def unsubscribe_from_price(self, symbol: str) -> bool:
        """Unsubscribe from LTP price updates from Fyers."""
        try:
            if not self._ensure_authenticated():
                return False
            
            if symbol in self._data_subscriptions:
                del self._data_subscriptions[symbol]
            
            if self._data_ws and self._data_subscriptions:
                symbols_list = list(self._data_subscriptions.keys())
                self._data_ws.subscribe(symbols=symbols_list, data_type="SymbolUpdate")
            elif self._data_ws and not self._data_subscriptions:
                self._data_ws = None
                if self._data_ws_thread:
                    self._data_ws_thread.join(timeout=1)
                    self._data_ws_thread = None
            return True
        except Exception as e:
            fyers_logger.error(f"Fyers LTP unsubscription error: {e}")
            return False

    def subscribe_to_depth(self, symbol: str, callback: Callable) -> bool:
        """Subscribe to real-time depth updates from Fyers using TbtSocket."""
        try:
            if not self._ensure_authenticated() or not self._session:
                return False
            
            if not FYERS_AVAILABLE:
                return False
            
            if not self._access_token:
                return False
            
            if symbol not in self._subscribed_symbols:
                self._subscribed_symbols.add(symbol)
            self._subscriptions[symbol] = callback
            
            if not self._ws:
                self._ws = FyersTbtSocket(
                    access_token=self._access_token,
                    write_to_file=False,
                    log_path=logs_dir,
                    on_open=self._on_ws_open,
                    on_close=self._on_ws_close,
                    on_error=self._on_ws_error,
                    on_depth_update=self._on_depth_update,
                    on_error_message=self._on_error_message
                )
                self._ws.connect()
                self._ws_thread = threading.Thread(target=self._ws.keep_running)
                self._ws_thread.daemon = True
                self._ws_thread.start()
            
            # Subscribe all
            self._ws.subscribe(symbol_tickers=self._subscribed_symbols, channelNo=self._channel, mode=self._mode)
            self._ws.switchChannel(resume_channels={self._channel}, pause_channels=set())
            return True
        except Exception as e:
            fyers_logger.error(f"Fyers depth subscription error: {e}")
            return False

    def unsubscribe_from_depth(self, symbol: str) -> bool:
        """Unsubscribe from depth updates from Fyers."""
        try:
            if not self._ensure_authenticated():
                return False
            
            if symbol in self._subscribed_symbols:
                self._subscribed_symbols.discard(symbol)
            if symbol in self._subscriptions:
                del self._subscriptions[symbol]
            
            if self._ws and self._subscribed_symbols:
                self._ws.subscribe(symbol_tickers=self._subscribed_symbols, channelNo=self._channel, mode=self._mode)
                self._ws.switchChannel(resume_channels={self._channel}, pause_channels=set())
            elif self._ws and not self._subscribed_symbols:
                self._ws = None
                if self._ws_thread:
                    self._ws_thread.join(timeout=1)
                    self._ws_thread = None
            return True
        except Exception as e:
            fyers_logger.error(f"Fyers depth unsubscription error: {e}")
            return False

    def get_historical_data(self, symbol: str, resolution: str, date_format: str, period_start: int, period_end: int, cont_flag: str = "1") -> List[List[Any]]:
        """Get historical data from Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return []
            
            # Use FyersModel.history() method for historical data
            data = self._fyers_model.history(
                data={
                    "symbol": symbol,
                    "resolution": resolution,
                    "date_format": date_format,
                    "range_from": str(period_start),
                    "range_to": str(period_end),
                    "cont_flag": cont_flag
                }
            )
            
            # Cast response to dict for type checking
            data = cast(Dict[str, Any], data)
            
            if data.get('s') == 'error':
                return []
                
            return data.get('candles', []) if data and isinstance(data, dict) else []
        except Exception as e:
            fyers_logger.error(f"Fyers historical data error: {e}")
            return []

    def get_option_chain(self, symbol: str, strikecount: int = 1, timestamp: str = "") -> Dict[str, Any]:
        """Get option chain data from Fyers."""
        try:
            if not self._ensure_authenticated() or not self._fyers_model:
                return {'error': 'Not authenticated', 'code': 401, 's': 'error', 'message': 'Not authenticated'}
            
            # Prepare option chain request data
            data = {
                "symbol": symbol,
                "strikecount": strikecount,
                "timestamp": timestamp
            }
            
            # Call Fyers API optionchain method
            response = self._fyers_model.optionchain(data=data)
            
            # Cast response to dict for type checking
            response = cast(Dict[str, Any], response)
            
            # Check for error response
            if response.get('s') == 'error':
                fyers_logger.error(f"Option chain fetch error: {response.get('message', 'Unknown error')}")
                return response
            
            # Return successful response
            return response
        except Exception as e:
            fyers_logger.error(f"Fyers option chain error: {e}")
            return {
                'error': str(e),
                'code': 500,
                's': 'error',
                'message': str(e)
            }

    def get_market_status(self) -> Dict[str, Any]:
        """Get NSE market status (no authentication required)."""
        try:
            return nse_market_status.get_market_status()
        except Exception as e:
            fyers_logger.error(f"Error fetching market status: {e}")
            return {
                'error': str(e),
                'equity': {'is_open': False, 'message': 'Unable to fetch market status'},
                'derivatives': {'is_open': False, 'message': 'Unable to fetch market status'}
            }

    def get_trading_holidays(self, market_type: str = "CM") -> List[str]:
        """Get NSE trading holidays (no authentication required)."""
        try:
            return nse_market_status.get_holidays(market_type)
        except Exception as e:
            fyers_logger.error(f"Error fetching trading holidays: {e}")
            return []

    def get_trading_hours(self, market_type: str = "equity") -> Dict[str, Dict[str, str]]:
        """Get NSE trading hours (no authentication required)."""
        try:
            return nse_market_status.get_trading_hours(market_type)
        except Exception as e:
            fyers_logger.error(f"Error fetching trading hours: {e}")
            return {}

    def is_market_open(self, market_type: str = "equity") -> Dict[str, Any]:
        """Check if NSE market is currently open (no authentication required)."""
        try:
            return nse_market_status.is_market_open(market_type)
        except Exception as e:
            fyers_logger.error(f"Error checking market open status: {e}")
            return {
                'is_open': False,
                'error': str(e),
                'message': 'Unable to check market status'
            }

    # ========== Utility Methods ==========
    @staticmethod
    def _map_order_type(order_type: str) -> str:
        """Map order type to Fyers API v3 format."""
        mapping = {
            'LIMIT': '1',
            'MARKET': '2',
            'STOP': '3',
            'STOP_LIMIT': '4'
        }
        return mapping.get(order_type, '1')

    @staticmethod
    def _map_side(side: str) -> str:
        """Map order side to Fyers API v3 format."""
        return '1' if side.upper() == 'BUY' else '-1'
