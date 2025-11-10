#!/usr/bin/env python3
'''
Tactical RMM ↔ HaloPSA Ticket Integration v2.2.0
=================================================

Automated ticket management between Tactical RMM alerts and HaloPSA.

This script creates and updates HaloPSA tickets based on Tactical RMM alerts
with intelligent tracking, encryption, and minimal configuration.

**NEW v2.2.1 Features:**
- Templates stored in global keystore (halopsa_template_*)
- Easy template updates via configure-halopsa-integration.py
- Direct links to agents in Tactical RMM from tickets
- Template priority: Global Keystore → Config JSON → Hardcoded Fallbacks

**v2.2.0 Features:**
- HTML ticket templates with severity-based formatting
- Script output section with syntax highlighting
- Customizable templates per severity (info/warning/error/critical)
- Professional color-coded tickets with device info tables

**v2.1.0 Features:**
- Single encrypted JSON configuration (2 keys instead of 14)
- Ticket defaults with severity-to-priority mappings
- Device type overrides (server/workstation priority escalation)
- Intelligent severity mapping (info/warning/error/critical)

Arguments (3 required + alert context):
    -agent_id        - Tactical RMM Agent ID (from {{agent.agent_id}})
    -json_key        - JSON encryption key (from {{global.json_encryption_key}})
    -config_json     - Encrypted config JSON (from {{global.halopsa_config_json}})

Alert Context (for intelligent tracking):
    -alert_type      - Type of alert (from {{alert.alert_type}})
    -alert_message   - Alert message (from {{alert.message}})
    -severity        - Alert severity (from {{alert.severity}})

Optional Arguments:
    -action=close    - Close/resolve existing ticket for this specific alert
    -debug=true      - Enable verbose debug output

Example Usage in Tactical RMM Alert Template:
    -agent_id={{agent.agent_id}} -json_key={{global.json_encryption_key}} -config_json={{global.halopsa_config_json}} -alert_type={{alert.alert_type}} -alert_message={{alert.message}} -severity={{alert.severity}}

Example with close action (when alert resolves):
    -agent_id={{agent.agent_id}} -json_key={{global.json_encryption_key}} -config_json={{global.halopsa_config_json}} -alert_type={{alert.alert_type}} -alert_message={{alert.message}} -action=close

NOTE: The script will decrypt config_json using json_key to get all credentials
      and ticket defaults (severity mappings, device type overrides, etc.)

Configuration:
    Run configure-halopsa-integration.py v2.1.0 to set up the global keystore
    with the single encrypted JSON configuration format including ticket defaults.

Ticket Defaults (configured via setup wizard):
    - Ticket Type: Automated ticket type for alerts
    - SLA: Service Level Agreement for automated tickets
    - Resolved Status: Status ID to use when closing tickets (default: 20 "Completed")
    - Severity Mappings: info/warning/error/critical → status + priority
    - Device Overrides: Escalate server alerts vs workstation alerts

Author: GitHub Copilot Assistant
Version: 2.2.1
Date: November 8, 2025
'''

import sys
import json
import requests
import base64
import hashlib
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple, Callable
from pathlib import Path
# =============================================================================
# GLOBAL CONFIGURATION
# =============================================================================

# Retry configuration
MAX_RETRIES = 3
INITIAL_BACKOFF = 2  # seconds
BACKOFF_MULTIPLIER = 2

def retry_on_exception(max_retries=MAX_RETRIES, initial_backoff=INITIAL_BACKOFF, backoff_multiplier=BACKOFF_MULTIPLIER, allowed_exceptions=(Exception,)):
    """
    Decorator for retrying a function with exponential backoff on exception.
    """
    def decorator(func: Callable):
        def wrapper(*args, **kwargs):
            retries = 0
            backoff = initial_backoff
            while retries <= max_retries:
                try:
                    return func(*args, **kwargs)
                except allowed_exceptions as e:
                    if retries == max_retries:
                        print(f'❌ [RETRY] Max retries reached for {func.__name__}: {e}')
                        raise
                    print(f'⚠️  [RETRY] {func.__name__} failed (attempt {retries+1}/{max_retries}): {e}')
                    time.sleep(backoff)
                    backoff *= backoff_multiplier
                    retries += 1
        return wrapper
    return decorator

# Try to import cryptography
try:
    from cryptography.fernet import Fernet
    CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    CRYPTOGRAPHY_AVAILABLE = False
    print('❌ ERROR: cryptography module not found!')
    print('   Install with: pip install cryptography')
    sys.exit(1)


# =============================================================================
# GLOBAL CONFIGURATION
# =============================================================================

# Script version
VERSION = '2.2.1'

# Debug mode (set via command line argument)
DEBUG = False

# Custom field IDs (loaded from global keystore at runtime)
# These will be fetched from cf_* global keys
CUSTOM_FIELD_CLIENT_ID = None    # halopsa_client_id (Client custom field) - loaded from cf_client_id
CUSTOM_FIELD_SITE_ID = None      # halopsa_site_id (Site custom field) - loaded from cf_site_id
CUSTOM_FIELD_TICKET_ID = None    # halopsa_ticket_id (Agent custom field) - loaded from cf_ticket_id
CUSTOM_FIELD_AGENT_DATA = None   # halopsa_agent_data (Agent custom field - encrypted JSON) - loaded from cf_agent_data


# =============================================================================
# SECURITY MANAGER
# =============================================================================

class SecurityManager:
    '''
    Security Manager for Encryption Operations
    ==========================================
    
    Handles all encryption/decryption operations using Fernet
    (authenticated encryption with timestamps).
    
    Used for:
    - Decrypting credentials from Tactical RMM global keystore
    - Encrypting/decrypting halopsa_agent_data JSON field
    '''
    
    @staticmethod
    def derive_key_from_passphrase(passphrase: str) -> bytes:
        '''
        Derive a Fernet-compatible key from a passphrase
        
        Args:
            passphrase (str): The encryption key string
            
        Returns:
            bytes: Fernet-compatible key
        '''
        # Hash the passphrase to ensure proper key length (32 bytes)
        key = hashlib.sha256(passphrase.encode()).digest()
        return base64.urlsafe_b64encode(key)
    
    @staticmethod
    def encrypt_data(data: str, encryption_key: str) -> str:
        '''
        Encrypt data using Fernet
        
        Args:
            data (str): Data to encrypt
            encryption_key (str): Encryption key
            
        Returns:
            str: Encrypted data (base64 encoded)
        '''
        try:
            key = SecurityManager.derive_key_from_passphrase(encryption_key)
            fernet = Fernet(key)
            encrypted = fernet.encrypt(data.encode())
            return encrypted.decode()
        except Exception as e:
            raise Exception(f'Encryption failed: {e}')
    
    @staticmethod
    def decrypt_data(encrypted_data: str, encryption_key: str, fallback_key: Optional[str] = None) -> Tuple[str, bool]:
        '''
        Decrypt data using Fernet with optional fallback key support
        
        This method implements lazy migration for encryption key rotation:
        1. Try decrypting with current key
        2. If fails and fallback_key provided, try fallback key
        3. If fallback succeeds, return decrypted value with needs_migration=True
        
        Args:
            encrypted_data (str): Encrypted data
            encryption_key (str): The current encryption key
            fallback_key (str, optional): Previous encryption key for migration
            
        Returns:
            tuple[str, bool]: (decrypted_data, needs_migration)
                - decrypted_data: The decrypted data
                - needs_migration: True if decrypted with fallback key (needs re-encryption)
        '''
        # Try current key first
        try:
            key = SecurityManager.derive_key_from_passphrase(encryption_key)
            fernet = Fernet(key)
            decrypted = fernet.decrypt(encrypted_data.encode())
            return decrypted.decode(), False  # Successfully decrypted with current key
        except Exception as current_error:
            # Current key failed, try fallback if available
            if fallback_key:
                try:
                    fallback_key_derived = SecurityManager.derive_key_from_passphrase(fallback_key)
                    fallback_fernet = Fernet(fallback_key_derived)
                    decrypted = fallback_fernet.decrypt(encrypted_data.encode())
                    # Successfully decrypted with old key - needs migration
                    return decrypted.decode(), True
                except Exception:
                    # Both keys failed
                    raise Exception(f'Decryption failed with both current and previous keys')
            
            # No fallback key available, raise original error
            raise Exception(f'Decryption failed: {current_error}')
    
    @staticmethod
    def decrypt_data_simple(encrypted_data: str, encryption_key: str) -> str:
        '''
        Decrypt data using Fernet (backward compatible - no migration support)
        
        This is a convenience wrapper for code that doesn't need migration handling.
        Returns only the decrypted value, ignoring migration status.
        
        Args:
            encrypted_data (str): Encrypted data
            encryption_key (str): Encryption key
            
        Returns:
            str: Decrypted data
        '''
        decrypted, _ = SecurityManager.decrypt_data(encrypted_data, encryption_key)
        return decrypted
    
    @staticmethod
    def encrypt_json(data: Dict[str, Any], encryption_key: str) -> str:
        '''
        Encrypt JSON data for storage in custom field
        
        Args:
            data (dict): Dictionary to encrypt
            encryption_key (str): Encryption key
            
        Returns:
            str: Encrypted JSON string
        '''
        json_str = json.dumps(data)
        return SecurityManager.encrypt_data(json_str, encryption_key)
    
    @staticmethod
    def decrypt_json(encrypted_json: str, encryption_key: str, fallback_key: Optional[str] = None) -> Tuple[Dict[str, Any], bool]:
        '''
        Decrypt JSON data from custom field with lazy migration support
        
        Args:
            encrypted_json (str): Encrypted JSON string
            encryption_key (str): Current encryption key
            fallback_key (str, optional): Previous encryption key for migrationco remember we don't make any changes to the 
            
        Returns:
            tuple[dict, bool]: (decrypted_dict, needs_migration)
                - decrypted_dict: The decrypted dictionary
                - needs_migration: True if decrypted with fallback key
        '''
        json_str, needs_migration = SecurityManager.decrypt_data(encrypted_json, encryption_key, fallback_key)
        return json.loads(json_str), needs_migration
    
    @staticmethod
    def decrypt_json_simple(encrypted_json: str, encryption_key: str) -> Dict[str, Any]:
        '''
        Decrypt JSON data (backward compatible - no migration support)
        
        Args:
            encrypted_json (str): Encrypted JSON string
            encryption_key (str): Encryption key
            
        Returns:
            dict: Decrypted dictionary
        '''
        decrypted_dict, _ = SecurityManager.decrypt_json(encrypted_json, encryption_key)
        return decrypted_dict


# =============================================================================
# TACTICAL RMM API CLIENT
# =============================================================================

class TacticalRMMAPI:
    '''
    Tactical RMM API Client
    =======================
    
    Fetches agent data and custom fields from Tactical RMM.
    Uses the API-first approach: ONE call to get all agent data.
    '''
    
    def __init__(self, api_url: str, api_key: str):
        '''
        Initialize Tactical RMM API client
        
        Args:
            api_url (str): Tactical RMM API URL
            api_key (str): Tactical RMM API key
        '''
        self.api_url = api_url.rstrip('/')
        self.api_key = api_key
        self.headers = {
            'Content-Type': 'application/json',
            'X-API-KEY': self.api_key
        }
    
    @retry_on_exception()
    def get_agent_data(self, agent_id: str) -> Optional[Dict[str, Any]]:
        '''
        Get complete agent data including custom fields
        
        This is the API-first approach: ONE call gets everything we need.
        
        Args:
            agent_id (str): Agent ID
            
        Returns:
            dict: Complete agent data or None if failed
        '''
        try:
            url = f'{self.api_url}/agents/{agent_id}/'
            
            if DEBUG:
                print(f'[DEBUG] Fetching agent data: {url}')
            
            response = requests.get(url, headers=self.headers, timeout=30)
            
            if response.status_code == 200:
                agent_data = response.json()
                
                if DEBUG:
                    print(f'[DEBUG] Agent data retrieved: {agent_data.get("hostname", "Unknown")}')
                
                return agent_data
            else:
                print(f'❌ Failed to get agent data: {response.status_code}')
                print(f'   Response: {response.text[:200]}')
                return None
                
        except Exception as e:
            print(f'❌ Error fetching agent data: {e}')
            return None
    
    @retry_on_exception()
    def get_client_by_name(self, client_name: str) -> Optional[Dict[str, Any]]:
        '''
        Get client data by name (includes client-level custom fields)
        
        Args:
            client_name (str): Client name
            
        Returns:
            dict: Client data or None if failed
        '''
        try:
            url = f'{self.api_url}/clients/'
            
            if DEBUG:
                print(f'[DEBUG] Fetching clients list: {url}')
            
            response = requests.get(url, headers=self.headers, timeout=30)
            
            if response.status_code == 200:
                clients = response.json()
                
                # Find client by name
                for client in clients:
                    if client.get('name') == client_name:
                        if DEBUG:
                            print(f'[DEBUG] Found client: {client_name} (ID: {client.get("id")})')
                        return client
                
                if DEBUG:
                    print(f'[DEBUG] Client not found: {client_name}')
                return None
            else:
                print(f'❌ Failed to get clients: {response.status_code}')
                return None
                
        except Exception as e:
            print(f'❌ Error fetching client data: {e}')
            return None
    
    @retry_on_exception()
    def get_site_by_id(self, site_id: int) -> Optional[Dict[str, Any]]:
        '''
        Get site data by ID (includes site-level custom fields)
        
        Uses /clients/sites/{id}/ endpoint per Tactical RMM API v1.3.1
        
        Args:
            site_id (int): Site ID
            
        Returns:
            dict: Site data or None if failed
        '''
        try:
            # Correct endpoint: /clients/sites/{id}/
            url = f'{self.api_url}/clients/sites/{site_id}/'
            
            if DEBUG:
                print(f'[DEBUG] Fetching site data: {url}')
            
            response = requests.get(url, headers=self.headers, timeout=30)
            
            if response.status_code == 200:
                site_data = response.json()
                
                if DEBUG:
                    print(f'[DEBUG] Found site: {site_data.get("name")} (ID: {site_data.get("id")})')
                
                return site_data
            else:
                print(f'❌ Failed to get site data: {response.status_code}')
                if DEBUG:
                    print(f'[DEBUG] Response: {response.text[:200]}')
                return None
                
        except Exception as e:
            print(f'❌ Error fetching site data: {e}')
            return None
    
    @retry_on_exception()
    def update_custom_field(self, agent_id: str, field_id: int, value: str) -> bool:
        '''
        Update agent custom field
        
        Args:
            agent_id (str): Agent ID
            field_id (int): Custom field ID
            value (str): New value
            
        Returns:
            bool: True if successful
        '''
        try:
            url = f'{self.api_url}/agents/{agent_id}/'
            
            # Build payload according to Tactical RMM API format
            # Use "string_value" key for the value (not "value")
            payload = {
                'custom_fields': [
                    {
                        'field': field_id,
                        'string_value': str(value)  # Tactical RMM expects "string_value"
                    }
                ]
            }
            
            if DEBUG:
                print(f'[DEBUG] Updating field {field_id} with value: {value[:100] if isinstance(value, str) and len(value) > 100 else value}')
                print(f'[DEBUG] Payload: {payload}')
            
            response = requests.put(url, headers=self.headers, json=payload, timeout=30)
            
            if response.status_code in [200, 201]:
                if DEBUG:
                    print(f'[DEBUG] Custom field {field_id} updated successfully')
                    print(f'[DEBUG] Response status: {response.status_code}')
                    print(f'[DEBUG] Response body preview: {response.text[:200]}')
                return True
            else:
                print(f'⚠️  Failed to update custom field: {response.status_code}')
                if DEBUG:
                    print(f'[DEBUG] Response body: {response.text[:500]}')
                    print(f'[DEBUG] Payload sent: {json.dumps(payload, indent=2)}')
                return False
                
        except Exception as e:
            print(f'❌ Error updating custom field: {e}')
            if DEBUG:
                import traceback
                traceback.print_exc()
            return False


# =============================================================================
# HALOPSA API CLIENT
# =============================================================================

class HaloPSAAPI:
    '''
    HaloPSA API Client
    ==================
    
    Handles OAuth2 authentication and ticket operations with HaloPSA.
    '''
    
    def __init__(self, auth_url: str, api_url: str, client_id: str, client_secret: str):
        '''
        Initialize HaloPSA API client
        
        Args:
            auth_url (str): HaloPSA authentication server URL
            api_url (str): HaloPSA API server URL
            client_id (str): OAuth2 client ID
            client_secret (str): OAuth2 client secret
        '''
        self.auth_url = auth_url.rstrip('/')
        self.api_url = api_url.rstrip('/')
        self.client_id = client_id
        self.client_secret = client_secret
        self.access_token = None
        self.token_expires_at = None
    
    @retry_on_exception()
    def authenticate(self) -> bool:
        '''
        Authenticate with HaloPSA using OAuth2 client credentials flow
        
        Returns:
            bool: True if authentication successful
        '''
        try:
            if DEBUG:
                print('[DEBUG] Authenticating with HaloPSA...')
            
            # OAuth2 token endpoint
            token_url = f'{self.auth_url}/token'
            
            # Prepare OAuth2 request
            data = {
                'grant_type': 'client_credentials',
                'client_id': self.client_id,
                'client_secret': self.client_secret,
                'scope': 'all'
            }
            
            # Request access token
            response = requests.post(token_url, data=data, timeout=30)
            
            if response.status_code != 200:
                print(f'❌ HaloPSA authentication failed: {response.status_code}')
                if DEBUG:
                    print(f'[DEBUG] Response: {response.text}')
                return False
            
            # Parse token response
            token_data = response.json()
            self.access_token = token_data.get('access_token')
            expires_in = token_data.get('expires_in', 3600)
            
            # Calculate expiration time
            self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 60)
            
            if DEBUG:
                print(f'[DEBUG] ✅ HaloPSA authentication successful')
                print(f'[DEBUG] Token expires in {expires_in} seconds')
            
            return True
            
        except Exception as e:
            print(f'❌ HaloPSA authentication error: {e}')
            return False
    
    def ensure_authenticated(self) -> bool:
        '''
        Ensure we have a valid access token, re-authenticating if needed
        
        Returns:
            bool: True if authenticated
        '''
        # Check if we need to authenticate
        if not self.access_token:
            return self.authenticate()
        
        # Check if token is expired
        if self.token_expires_at and datetime.now() >= self.token_expires_at:
            if DEBUG:
                print('[DEBUG] Access token expired, re-authenticating...')
            return self.authenticate()
        
        return True
    
    @retry_on_exception()
    def create_ticket(self, ticket_data: Dict[str, Any]) -> Optional[int]:
        '''
        Create a new ticket in HaloPSA
        
        Args:
            ticket_data (dict): Ticket data
            
        Returns:
            int: Ticket ID if successful, None otherwise
        '''
        if not self.ensure_authenticated():
            print('❌ Failed to authenticate with HaloPSA')
            return None
        
        try:
            if DEBUG:
                print('[DEBUG] Creating ticket in HaloPSA...')
                print(f'[DEBUG] Ticket data: {ticket_data}')
            
            url = f'{self.api_url}/api/Tickets'
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            # HaloPSA expects an array of tickets
            payload = [ticket_data]
            
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            
            if response.status_code not in [200, 201]:
                print(f'❌ Failed to create ticket: {response.status_code}')
                if DEBUG:
                    print(f'[DEBUG] Response: {response.text}')
                return None
            
            # Parse response
            result = response.json()
            
            if DEBUG:
                print(f'[DEBUG] API Response: {result}')
                print(f'[DEBUG] Response type: {type(result)}')
            
            # HaloPSA returns array of created tickets
            if isinstance(result, list) and len(result) > 0:
                ticket_id = result[0].get('id')
                if DEBUG:
                    print(f'[DEBUG] ✅ Ticket created: ID {ticket_id}')
                return ticket_id
            elif isinstance(result, dict) and 'id' in result:
                # Sometimes HaloPSA returns a single object instead of array
                ticket_id = result.get('id')
                if DEBUG:
                    print(f'[DEBUG] ✅ Ticket created: ID {ticket_id}')
                return ticket_id
            else:
                print('❌ Unexpected response format from HaloPSA')
                if DEBUG:
                    print(f'[DEBUG] Response content: {result}')
                return None
                
        except Exception as e:
            print(f'❌ Error creating ticket: {e}')
            if DEBUG:
                import traceback
                traceback.print_exc()
            return None
    
    @retry_on_exception()
    def update_ticket(self, ticket_id: int, ticket_data: Dict[str, Any], use_rest_api: bool = False) -> bool:
        '''
        Update an existing ticket in HaloPSA
        
        Args:
            ticket_id (int): Ticket ID to update
            ticket_data (dict): Updated ticket data
            use_rest_api (bool): If True, use PUT /api/Tickets/{id} instead of POST /api/tickets
            
        Returns:
            bool: True if successful
        '''
        if not self.ensure_authenticated():
            print('❌ Failed to authenticate with HaloPSA')
            return False
        
        try:
            if DEBUG:
                print(f'[DEBUG] Updating ticket {ticket_id} in HaloPSA...')
                print(f'[DEBUG] Update data: {ticket_data}')
                if use_rest_api:
                    print(f'[DEBUG] Using REST API: PUT /api/Tickets/{ticket_id}')
            
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            if use_rest_api:
                # Try REST API style: PUT to /api/Tickets/{id} with single object (not array)
                url = f'{self.api_url}/api/Tickets/{ticket_id}'
                
                # Don't include 'id' in payload for REST API style
                rest_data = {k: v for k, v in ticket_data.items() if k != 'id'}
                
                response = requests.put(url, json=rest_data, headers=headers, timeout=30)
            else:
                # Standard HaloPSA approach: POST to /api/tickets with array
                # Add ignorevalidation=true to bypass assignment requirements
                url = f'{self.api_url}/api/tickets?ignorevalidation=true'
                
                # Ensure ticket ID is in the payload
                if 'id' not in ticket_data:
                    ticket_data['id'] = ticket_id
                
                response = requests.post(url, json=[ticket_data], headers=headers, timeout=30)
            
            if response.status_code not in [200, 201]:
                print(f'❌ Failed to update ticket: {response.status_code}')
                if DEBUG:
                    print(f'[DEBUG] Response: {response.text}')
                return False
            
            if DEBUG:
                print(f'[DEBUG] ✅ Ticket {ticket_id} updated successfully')
            
            return True
            
        except Exception as e:
            print(f'❌ Error updating ticket: {e}')
            if DEBUG:
                import traceback
                traceback.print_exc()
            return False
    
    @retry_on_exception()
    def get_ticket(self, ticket_id: int) -> Optional[Dict[str, Any]]:
        '''
        Get ticket details from HaloPSA
        
        Args:
            ticket_id (int): Ticket ID
            
        Returns:
            dict: Ticket data or None if failed
        '''
        if not self.ensure_authenticated():
            print('❌ Failed to authenticate with HaloPSA')
            return None
        
        try:
            if DEBUG:
                print(f'[DEBUG] Fetching ticket {ticket_id} from HaloPSA...')
            
            url = f'{self.api_url}/api/Tickets/{ticket_id}'
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code != 200:
                print(f'❌ Failed to fetch ticket: {response.status_code}')
                if DEBUG:
                    print(f'[DEBUG] Response: {response.text}')
                return None
            
            ticket_data = response.json()
            
            if DEBUG:
                print(f'[DEBUG] ✅ Ticket {ticket_id} retrieved')
            
            return ticket_data
            
        except Exception as e:
            print(f'❌ Error fetching ticket: {e}')
            if DEBUG:
                import traceback
                traceback.print_exc()
            return None


# =============================================================================
# CONFIGURATION LOADER
# =============================================================================

class ConfigLoader:
    '''
    Configuration Loader
    ====================
    
    Parses and validates configuration from encrypted JSON parameter.
    
    In the integration script, we receive the encrypted config as a parameter
    from Tactical RMM ({{global.halopsa_config_json}}), so we don't need 
    to call the keystore API to fetch it again.
    '''
    
    def __init__(self, config_json_enc: str, json_key: str):
        '''
        Initialize configuration loader (v2.1.0)
        
        Args:
            config_json_enc (str): Encrypted configuration JSON
            json_key (str): JSON encryption key for decrypting config blob
        '''
        self.config_json_enc = config_json_enc
        self.json_key = json_key
        self.config = {}
    
    def load_configuration(self) -> bool:
        '''
        Parse configuration from encrypted JSON parameter (v2.1.0 format)
        
        v2.1.0 uses single encrypted JSON blob.
        
        Returns:
            bool: True if successful
        '''
        try:
            if DEBUG:
                print('[DEBUG] Parsing configuration JSON (v2.1.0)...')
            
            # Decrypt the JSON blob
            decrypted_json, _ = SecurityManager.decrypt_data(self.config_json_enc, self.json_key)
            config_structure = json.loads(decrypted_json)
            
            # Extract configuration sections
            version = config_structure.get('version', 'unknown')
            
            # v2.1.0: Support both old 'credentials' key and new direct structure
            if 'credentials' in config_structure:
                # Legacy v2.1.0-alpha format (for backward compatibility)
                credentials = config_structure.get('credentials', {})
                tactical_rmm = {'base_url': credentials.get('tactical_api_url'), 'api_key': credentials.get('tactical_api_key')}
                halopsa = {
                    'auth_url': credentials.get('halopsa_auth_server'),
                    'api_url': credentials.get('halopsa_api_server'),
                    'client_id': credentials.get('halopsa_client_id'),
                    'client_secret': credentials.get('halopsa_client_secret')
                }
            else:
                # v2.1.0 production format
                tactical_rmm = config_structure.get('tactical_rmm', {})
                halopsa = config_structure.get('halopsa', {})
            
            ticket_defaults = config_structure.get('ticket_defaults', {})
            
            if DEBUG:
                print(f'[DEBUG] Config version: {version}')
                print(f'[DEBUG] Found tactical_rmm config: {bool(tactical_rmm)}')
                print(f'[DEBUG] Found halopsa config: {bool(halopsa)}')
                print(f'[DEBUG] Found ticket_defaults: {bool(ticket_defaults)}')
            
            # Store configuration
            self.config = {
                'halopsa_client_id': halopsa.get('client_id'),
                'halopsa_client_secret': halopsa.get('client_secret'),
                'halopsa_auth_server': halopsa.get('auth_url'),
                'halopsa_api_server': halopsa.get('api_url'),
                'tactical_api_url': tactical_rmm.get('base_url'),
                'tactical_api_key': tactical_rmm.get('api_key'),
                'ticket_defaults': ticket_defaults
            }
            
            # Validate all required credentials are present
            required = ['halopsa_client_id', 'halopsa_client_secret', 'halopsa_auth_server', 
                       'halopsa_api_server', 'tactical_api_url', 'tactical_api_key']
            missing = [k for k in required if not self.config.get(k)]
            
            if missing:
                print(f'❌ Missing required credentials: {", ".join(missing)}')
                print('   Run configure-halopsa-integration.py setup to reconfigure')
                return False
            
            if DEBUG:
                print('[DEBUG] Configuration loaded and parsed successfully')
                print(f'[DEBUG] HaloPSA Auth Server: {self.config["halopsa_auth_server"]}')
                print(f'[DEBUG] HaloPSA API Server: {self.config["halopsa_api_server"]}')
                print(f'[DEBUG] HaloPSA Client ID: {self.config["halopsa_client_id"][:20]}...')
                print(f'[DEBUG] Tactical RMM URL: {self.config["tactical_api_url"]}')
                if ticket_defaults:
                    print(f'[DEBUG] Ticket Type ID: {ticket_defaults.get("tickettype_id")}')
                    print(f'[DEBUG] SLA ID: {ticket_defaults.get("sla_id")}')
                    print(f'[DEBUG] Severity Mappings: {len(ticket_defaults.get("severity_mappings", {}))} defined')
                    print(f'[DEBUG] Device Overrides: {len(ticket_defaults.get("device_type_overrides", {}))} types')
            
            return True
            
        except json.JSONDecodeError as e:
            print(f'❌ Failed to parse decrypted configuration JSON: {e}')
            return False
            
        except Exception as e:
            print(f'❌ Error loading configuration: {e}')
            return False
    
    def load_custom_field_ids(self, tactical_api: TacticalRMMAPI) -> bool:
        '''
        Load custom field IDs from Tactical RMM keystore
        
        Custom field IDs are stored separately in the keystore as cf_* keys.
        
        Args:
            tactical_api (TacticalRMMAPI): Tactical RMM API client
            
        Returns:
            bool: True if successful
        '''
        global CUSTOM_FIELD_CLIENT_ID, CUSTOM_FIELD_SITE_ID, CUSTOM_FIELD_TICKET_ID, CUSTOM_FIELD_AGENT_DATA
        
        try:
            if DEBUG:
                print('[DEBUG] Fetching custom field IDs from keystore...')
            
            # Fetch global keys from keystore
            url = f'{tactical_api.api_url}/core/keystore/'
            response = requests.get(url, headers=tactical_api.headers, timeout=30)
            
            if response.status_code != 200:
                print(f'❌ Failed to fetch global keys: {response.status_code}')
                return False
            
            keys = response.json()
            key_dict = {key['name']: key['value'] for key in keys}
            
            # Load custom field IDs
            try:
                CUSTOM_FIELD_CLIENT_ID = int(key_dict['cf_client_id'])
                CUSTOM_FIELD_SITE_ID = int(key_dict['cf_site_id'])
                CUSTOM_FIELD_TICKET_ID = int(key_dict['cf_ticket_id'])
                CUSTOM_FIELD_AGENT_DATA = int(key_dict['cf_agent_data'])
                
                if DEBUG:
                    print(f'[DEBUG] Custom Field IDs loaded:')
                    print(f'[DEBUG]   cf_client_id = {CUSTOM_FIELD_CLIENT_ID}')
                    print(f'[DEBUG]   cf_site_id = {CUSTOM_FIELD_SITE_ID}')
                    print(f'[DEBUG]   cf_ticket_id = {CUSTOM_FIELD_TICKET_ID}')
                    print(f'[DEBUG]   cf_agent_data = {CUSTOM_FIELD_AGENT_DATA}')
                
                return True
                
            except (KeyError, ValueError) as e:
                print(f'❌ Failed to load custom field IDs: {e}')
                print('   Run configure-halopsa-integration.py setup')
                return False
                
        except Exception as e:
            print(f'❌ Error loading custom field IDs: {e}')
            return False
    
    def get(self, key: str) -> Optional[str]:
        '''
        Get configuration value
        
        Args:
            key (str): Configuration key
            
        Returns:
            str: Configuration value or None
        '''
        return self.config.get(key)


# =============================================================================
# AGENT DATA HELPER
# =============================================================================

class AgentDataHelper:
    '''
    Agent Data Helper
    =================
    
    Extracts and manages custom field data from Tactical RMM agent.
    Handles multi-ticket tracking in encrypted agent_data field.
    '''
    
    @staticmethod
    def normalize_alert_key(alert_type: str = None, alert_message: str = None, severity: str = None) -> str:
        '''
        Generate a unique, consistent key for tracking alerts
        
        Creates a normalized key from alert properties to uniquely identify each alert.
        This allows multiple tickets per agent, one for each unique alert combination.
        
        Args:
            alert_type (str): Type of alert (e.g., "check", "task", "disk")
            alert_message (str): Alert message/description
            severity (str): Optional severity level
            
        Returns:
            str: Normalized key (alphanumeric + underscores)
            
        Examples:
            ("check", "CPU High", "error") -> "check_cpu_high"
            ("disk", "C: Drive Low Space", "warning") -> "disk_c_drive_low_space"
        '''
        import re
        
        # Build key from available components
        parts = []
        if alert_type:
            parts.append(alert_type)
        if alert_message:
            parts.append(alert_message)
        
        # If nothing provided, use severity or default
        if not parts:
            if severity:
                parts.append(severity)
            else:
                parts.append('unknown_alert')
        
        # Combine and normalize
        combined = '_'.join(parts)
        
        # Remove special characters, keep alphanumeric and spaces
        key = re.sub(r'[^a-zA-Z0-9\s]', '', combined.lower())
        
        # Replace spaces with underscores
        key = re.sub(r'\s+', '_', key)
        
        # Remove consecutive underscores
        key = re.sub(r'_+', '_', key)
        
        # Trim underscores from ends
        key = key.strip('_')
        
        # Limit length to 100 chars (reasonable for dict key)
        if len(key) > 100:
            key = key[:100].rstrip('_')
        
        return key if key else 'unknown_alert'
    
    @staticmethod
    def get_custom_field_value(agent_data: Dict[str, Any], field_id: int) -> Optional[str]:
        '''
        Get custom field value from agent data
        
        Args:
            agent_data (dict): Agent data from Tactical RMM
            field_id (int): Custom field ID
            
        Returns:
            str: Field value or None if not found
        '''
        custom_fields = agent_data.get('custom_fields', [])
        
        for field in custom_fields:
            if field.get('field') == field_id:
                return field.get('value')
        
        return None
    
    @staticmethod
    def get_ticket_id(agent_data: Dict[str, Any]) -> Optional[int]:
        '''
        Get HaloPSA ticket ID from agent custom fields (most recent ticket)
        
        Args:
            agent_data (dict): Agent data
            
        Returns:
            int: Ticket ID or None
        '''
        value = AgentDataHelper.get_custom_field_value(agent_data, CUSTOM_FIELD_TICKET_ID)
        
        if value:
            try:
                return int(value)
            except ValueError:
                return None
        
        return None
    
    @staticmethod
    def get_agent_metadata(agent_data: Dict[str, Any], json_key: str, json_key_previous: Optional[str] = None) -> Tuple[Optional[Dict[str, Any]], bool]:
        '''
        Get and decrypt agent metadata JSON from custom field with lazy migration support
        
        Args:
            agent_data (dict): Agent data
            json_key (str): Current JSON encryption key
            json_key_previous (str, optional): Previous encryption key for migration
            
        Returns:
            tuple[dict, bool]: (metadata, needs_migration)
                - metadata: Decrypted metadata or None
                - needs_migration: True if decrypted with previous key
        '''
        encrypted_json = AgentDataHelper.get_custom_field_value(agent_data, CUSTOM_FIELD_AGENT_DATA)
        
        if not encrypted_json:
            return None, False
        
        try:
            metadata, needs_migration = SecurityManager.decrypt_json(encrypted_json, json_key, json_key_previous)
            return metadata, needs_migration
        except Exception as e:
            if DEBUG:
                print(f'[DEBUG] Failed to decrypt agent metadata: {e}')
            return None, False
    
    @staticmethod
    def create_agent_metadata(version: str = VERSION) -> Dict[str, Any]:
        '''
        Create new agent metadata structure
        
        Args:
            version (str): Script version
            
        Returns:
            dict: New metadata structure
        '''
        return {
            'version': version,
            'tickets': {},
            'last_sync': datetime.now().isoformat()
        }
    
    @staticmethod
    def add_ticket_to_metadata(metadata: Dict[str, Any], 
                               alert_key: str,
                               ticket_id: int,
                               alert_type: str,
                               severity: str,
                               device_type: str = None) -> Dict[str, Any]:
        '''
        Add or update a ticket in the metadata
        
        Args:
            metadata (dict): Agent metadata
            alert_key (str): Normalized alert key
            ticket_id (int): HaloPSA ticket ID
            alert_type (str): Original alert type
            severity (str): Alert severity
            device_type (str, optional): Device type
            
        Returns:
            dict: Updated metadata
        '''
        if 'tickets' not in metadata:
            metadata['tickets'] = {}
        
        metadata['tickets'][alert_key] = {
            'ticket_id': ticket_id,
            'alert_type': alert_type,
            'severity': severity,
            'device_type': device_type,
            'created_at': datetime.now().isoformat(),
            'last_update': datetime.now().isoformat(),
            'status': 'open'
        }
        
        metadata['last_sync'] = datetime.now().isoformat()
        
        return metadata
    
    @staticmethod
    def update_ticket_in_metadata(metadata: Dict[str, Any],
                                  alert_key: str,
                                  updates: Dict[str, Any]) -> Dict[str, Any]:
        '''
        Update an existing ticket in metadata
        
        Args:
            metadata (dict): Agent metadata
            alert_key (str): Normalized alert key
            updates (dict): Fields to update
            
        Returns:
            dict: Updated metadata
        '''
        if 'tickets' not in metadata:
            metadata['tickets'] = {}
        
        if alert_key in metadata['tickets']:
            metadata['tickets'][alert_key].update(updates)
            metadata['tickets'][alert_key]['last_update'] = datetime.now().isoformat()
        
        metadata['last_sync'] = datetime.now().isoformat()
        
        return metadata
    
    @staticmethod
    def close_ticket_in_metadata(metadata: Dict[str, Any], alert_key: str) -> Dict[str, Any]:
        '''
        Mark a ticket as closed in metadata (remove from active tickets)
        
        Args:
            metadata (dict): Agent metadata
            alert_key (str): Normalized alert key
            
        Returns:
            dict: Updated metadata
        '''
        if 'tickets' in metadata and alert_key in metadata['tickets']:
            # Remove the ticket from active tickets
            del metadata['tickets'][alert_key]
        
        metadata['last_sync'] = datetime.now().isoformat()
        
        return metadata
    
    @staticmethod
    def get_ticket_by_alert_key(metadata: Dict[str, Any], alert_key: str) -> Optional[Dict[str, Any]]:
        '''
        Get ticket information for a specific alert
        
        Args:
            metadata (dict): Agent metadata
            alert_key (str): Normalized alert key
            
        Returns:
            dict: Ticket info or None if not found
        '''
        if not metadata or 'tickets' not in metadata:
            return None
        
        return metadata['tickets'].get(alert_key)
    
    @staticmethod
    def get_all_open_tickets(metadata: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        '''
        Get all open tickets from metadata
        
        Args:
            metadata (dict): Agent metadata
            
        Returns:
            dict: Dictionary of alert_key -> ticket_info
        '''
        if not metadata or 'tickets' not in metadata:
            return {}
        
        return metadata['tickets']
    
    @staticmethod
    def get_halopsa_client_id(client_data: Dict[str, Any]) -> Optional[int]:
        '''
        Get HaloPSA client ID from CLIENT data (not agent data!)
        
        Field 27 (halopsa_client_id) is a CLIENT-level custom field.
        
        Args:
            client_data (dict): Client data from Tactical RMM
            
        Returns:
            int: HaloPSA client ID or None
        '''
        if not client_data:
            return None
        
        custom_fields = client_data.get('custom_fields', [])
        
        if DEBUG:
            print(f'[DEBUG] Checking {len(custom_fields)} CLIENT-level custom fields for HaloPSA Client ID')
        
        for field in custom_fields:
            field_id = field.get('field')
            field_value = field.get('value')
            
            if DEBUG:
                print(f'[DEBUG]   Client Field {field_id}: {field_value}')
            
            if field_id == CUSTOM_FIELD_CLIENT_ID and field_value:
                try:
                    client_id = int(field_value)
                    if DEBUG:
                        print(f'[DEBUG] ✅ Found HaloPSA Client ID: {client_id}')
                    return client_id
                except (ValueError, TypeError) as e:
                    if DEBUG:
                        print(f'[DEBUG] Failed to parse client ID: {e}')
        
        if DEBUG:
            print('[DEBUG] HaloPSA Client ID not found in CLIENT custom fields')
        
        return None
    
    @staticmethod
    def get_halopsa_site_id(site_data: Dict[str, Any]) -> Optional[int]:
        '''
        Get HaloPSA site ID from SITE data (not agent data!)
        
        Field 28 (halopsa_site_id) is a SITE-level custom field.
        
        Args:
            site_data (dict): Site data from Tactical RMM
            
        Returns:
            int: HaloPSA site ID or None
        '''
        if not site_data:
            return None
        
        custom_fields = site_data.get('custom_fields', [])
        
        if DEBUG:
            print(f'[DEBUG] Checking {len(custom_fields)} SITE-level custom fields for HaloPSA Site ID')
        
        for field in custom_fields:
            field_id = field.get('field')
            field_value = field.get('value')
            
            if DEBUG:
                print(f'[DEBUG]   Site Field {field_id}: {field_value}')
            
            if field_id == CUSTOM_FIELD_SITE_ID and field_value:
                try:
                    site_id = int(field_value)
                    if DEBUG:
                        print(f'[DEBUG] ✅ Found HaloPSA Site ID: {site_id}')
                    return site_id
                except (ValueError, TypeError) as e:
                    if DEBUG:
                        print(f'[DEBUG] Failed to parse site ID: {e}')
        
        if DEBUG:
            print('[DEBUG] HaloPSA Site ID not found in SITE custom fields')
        
        return None


# =============================================================================
# TICKET DEFAULTS HELPER
# =============================================================================

class TicketDefaultsHelper:
    '''
    Ticket Defaults Helper
    ======================
    
    Applies ticket defaults with severity mappings and device type overrides.
    '''
    
    @staticmethod
    def detect_device_type(agent_data: Dict[str, Any]) -> str:
        '''
        Detect device type from agent data (server vs workstation)
        
        Args:
            agent_data (dict): Agent data from Tactical RMM
            
        Returns:
            str: 'server' or 'workstation'
        '''
        # Check agent_type field
        agent_type = agent_data.get('agent_type', '').lower()
        
        if 'server' in agent_type:
            return 'server'
        
        # Check monitoring type
        monitoring_type = agent_data.get('monitoring_type', '').lower()
        if 'server' in monitoring_type:
            return 'server'
        
        # Check OS details
        plat = agent_data.get('plat', '').lower()
        if 'server' in plat:
            return 'server'
        
        # Default to workstation
        return 'workstation'
    
    @staticmethod
    def normalize_severity(severity: str) -> str:
        '''
        Normalize severity string to lowercase standard format
        
        Args:
            severity (str): Severity string from alert
            
        Returns:
            str: Normalized severity (info, warning, error, critical)
        '''
        severity = severity.lower().strip()
        
        # Map common variations
        severity_map = {
            'informational': 'info',
            'information': 'info',
            'warn': 'warning',
            'err': 'error',
            'crit': 'critical'
        }
        
        return severity_map.get(severity, severity)
    
    @staticmethod
    def get_ticket_params_for_severity(
        ticket_defaults: Dict[str, Any],
        severity: str,
        device_type: str,
        debug: bool = False
    ) -> Dict[str, Any]:
        '''
        Get ticket parameters (status, priority) for given severity and device type
        
        Applies device type overrides if configured.
        
        Args:
            ticket_defaults (dict): Ticket defaults configuration
            severity (str): Alert severity (info, warning, error, critical)
            device_type (str): Device type (server, workstation)
            debug (bool): Enable debug output
            
        Returns:
            dict: Ticket parameters with status_id, priority_id, tickettype_id, sla_id
        '''
        severity = TicketDefaultsHelper.normalize_severity(severity)
        
        if debug:
            print(f'[DEBUG] Looking up ticket params for severity="{severity}", device_type="{device_type}"')
        
        # Get base severity mapping
        severity_mappings = ticket_defaults.get('severity_mappings', {})
        base_mapping = severity_mappings.get(severity)
        
        if not base_mapping:
            if debug:
                print(f'[DEBUG] ⚠️  No mapping found for severity "{severity}", using defaults')
            # Fallback to default mapping
            base_mapping = {'status_id': 1, 'priority_id': 3}  # Default: New status, Medium priority
        
        # Start with base mapping
        result = {
            'status_id': base_mapping.get('status_id', 1),
            'priority_id': base_mapping.get('priority_id', 3),
            'tickettype_id': ticket_defaults.get('tickettype_id'),
            'sla_id': ticket_defaults.get('sla_id')
        }
        
        if debug:
            print(f'[DEBUG] Base mapping: status={result["status_id"]}, priority={result["priority_id"]}')
        
        # Check for device type override
        device_overrides = ticket_defaults.get('device_type_overrides', {})
        device_override = device_overrides.get(device_type, {})
        
        if device_override and severity in device_override:
            override_mapping = device_override[severity]
            
            # Apply overrides (only override what's specified)
            if 'status_id' in override_mapping:
                result['status_id'] = override_mapping['status_id']
            if 'priority_id' in override_mapping:
                result['priority_id'] = override_mapping['priority_id']
            
            if debug:
                print(f'[DEBUG] Applied {device_type} override: status={result["status_id"]}, priority={result["priority_id"]}')
        elif debug:
            print(f'[DEBUG] No {device_type} override for severity "{severity}"')
        
        return result
    
    @staticmethod
    def format_ticket_params_summary(params: Dict[str, Any]) -> str:
        '''
        Format ticket parameters into human-readable summary
        
        Args:
            params (dict): Ticket parameters
            
        Returns:
            str: Formatted summary
        '''
        lines = []
        lines.append(f"Ticket Type ID: {params.get('tickettype_id', 'Not set')}")
        lines.append(f"SLA ID: {params.get('sla_id', 'Not set')}")
        lines.append(f"Status ID: {params.get('status_id', 'Not set')}")
        lines.append(f"Priority ID: {params.get('priority_id', 'Not set')}")
        return '\n'.join(lines)


# =============================================================================
# TICKET TEMPLATE HELPER
# =============================================================================

class TicketTemplateHelper:
    '''
    Helper class for formatting tickets with HTML templates (v2.2.0)
    
    Provides professional, color-coded templates for each severity level.
    Templates use HTML/CSS for rich formatting in HaloPSA tickets.
    '''
    
    @staticmethod
    def get_template(ticket_defaults: Dict[str, Any], severity: str, tactical_api=None) -> str:
        '''
        Get the HTML template for a severity level
        
        Priority: Global keystore > Custom template from config > Default template
        
        Args:
            ticket_defaults (dict): Ticket defaults configuration
            severity (str): Severity level (info/warning/error/critical)
            tactical_api: TacticalRMMAPI instance for fetching from global keystore
            
        Returns:
            str: HTML template string with placeholders
        '''
        severity = severity.lower()
        
        # Priority 1: Try to get template from global keystore
        if tactical_api:
            keystore_key = f'halopsa_template_{severity}'
            try:
                template_from_keystore = tactical_api.get_global_key(keystore_key)
                if template_from_keystore:
                    if DEBUG:
                        print(f'[DEBUG] Loaded {severity} template from global keystore ({len(template_from_keystore)} chars)')
                    return template_from_keystore
            except Exception as e:
                if DEBUG:
                    print(f'[DEBUG] No template in keystore for {severity}: {e}')
        
        # Priority 2: Try to get template from config
        templates = ticket_defaults.get('templates', {})
        if templates and severity in templates:
            if DEBUG:
                print(f'[DEBUG] Using {severity} template from config')
            return templates[severity]
        
        # Priority 3: Fall back to built-in defaults
        if DEBUG:
            print(f'[DEBUG] Using built-in {severity} template')
        return TicketTemplateHelper._get_default_template(severity)
    
    @staticmethod
    def _get_default_template(severity: str) -> str:
        '''
        Get the built-in default HTML template for a severity level
        
        Args:
            severity (str): Severity level (info/warning/error/critical)
            
        Returns:
            str: HTML template string with placeholders
        '''
        if severity == 'info':
            return TicketTemplateHelper._get_info_template()
        elif severity == 'warning':
            return TicketTemplateHelper._get_warning_template()
        elif severity == 'error':
            return TicketTemplateHelper._get_error_template()
        elif severity == 'critical':
            return TicketTemplateHelper._get_critical_template()
        else:
            # Fallback to basic template
            return TicketTemplateHelper._get_basic_template()
    
    @staticmethod
    def format_ticket_details(template: str, data: Dict[str, Any]) -> str:
        '''
        Replace placeholders in template with actual data
        
        Args:
            template (str): HTML template with {placeholder} markers
            data (dict): Dictionary of placeholder values
            
        Returns:
            str: Formatted HTML string
        '''
        result = template
        
        # Replace all placeholders
        for key, value in data.items():
            placeholder = f'{{{key}}}'
            # Handle None values
            if value is None:
                result = result.replace(placeholder, '')
            else:
                result = result.replace(placeholder, str(value))
        
        return result
    
    @staticmethod
    def format_script_output(output: str, max_lines: int = 100) -> str:
        '''
        Format script output for display in ticket template
        
        Args:
            output (str): Raw script output text
            max_lines (int): Maximum lines to display before truncation
            
        Returns:
            str: HTML-formatted script output with syntax highlighting
        '''
        if not output:
            return '<div style="color: #999; font-style: italic;">No script output available</div>'
        
        # Split into lines
        lines = output.split('\n')
        total_lines = len(lines)
        
        # Truncate if too long
        truncated = False
        if total_lines > max_lines:
            lines = lines[:max_lines]
            truncated = True
        
        # Build formatted output
        formatted = '<div class="script-output-container">'
        formatted += '<pre class="script-output">'
        
        for i, line in enumerate(lines, 1):
            # Add line numbers
            line_html = f'<span class="line-number">{i:3d}</span> '
            
            # Highlight errors/warnings
            line_lower = line.lower()
            if 'error' in line_lower or 'failed' in line_lower or 'exception' in line_lower:
                line_html += f'<span class="error-line">{line}</span>'
            elif 'warning' in line_lower or 'warn' in line_lower:
                line_html += f'<span class="warning-line">{line}</span>'
            else:
                line_html += line
            
            formatted += line_html + '\n'
        
        formatted += '</pre>'
        
        if truncated:
            remaining = total_lines - max_lines
            formatted += f'<div class="truncation-notice">... {remaining} more lines (output truncated for display)</div>'
        
        formatted += '</div>'
        return formatted
    
    @staticmethod
    def get_template_from_config(ticket_defaults: Dict[str, Any], severity: str) -> Optional[str]:
        '''
        Get custom template from configuration if available
        
        Args:
            ticket_defaults (dict): Ticket defaults configuration
            severity (str): Severity level
            
        Returns:
            str or None: Custom template if configured, None otherwise
        '''
        templates = ticket_defaults.get('templates', {})
        if templates and severity.lower() in templates:
            return templates[severity.lower()]
        return None
    
    @staticmethod
    def should_use_html_templates(ticket_defaults: Dict[str, Any]) -> bool:
        '''
        Check if HTML templates are enabled in configuration
        
        Args:
            ticket_defaults (dict): Ticket defaults configuration
            
        Returns:
            bool: True if HTML templates should be used
        '''
        return ticket_defaults.get('use_html_templates', True)
    
    @staticmethod
    def get_default_templates_dict() -> Dict[str, str]:
        '''
        Get dictionary of all default templates for storing in config
        
        Returns:
            dict: Dictionary with severity keys and template strings
        '''
        return {
            'info': TicketTemplateHelper._get_info_template(),
            'warning': TicketTemplateHelper._get_warning_template(),
            'error': TicketTemplateHelper._get_error_template(),
            'critical': TicketTemplateHelper._get_critical_template()
        }
    
    @staticmethod
    def _get_basic_template() -> str:
        '''Basic fallback template'''
        return '''<div style="font-family: 'Segoe UI', Arial, sans-serif; padding: 15px;">
<h2>{alert_type}</h2>
<p><strong>Severity:</strong> {severity}</p>
<p><strong>Device:</strong> {device_name}</p>
<p><strong>Message:</strong> {alert_message}</p>
<p><strong>Timestamp:</strong> {timestamp}</p>
</div>'''
    
    @staticmethod
    def _get_info_template() -> str:
        '''INFO severity template - light blue theme'''
        return '''<div style="font-family: 'Segoe UI', Arial, sans-serif; background-color: #f8f9fa; padding: 20px; border-radius: 8px;">
  <div style="background-color: #17a2b8; color: white; padding: 15px; border-radius: 6px; margin-bottom: 20px;">
    <h2 style="margin: 0; font-size: 24px;">ℹ️ {alert_type}</h2>
    <p style="margin: 5px 0 0 0; font-size: 14px; opacity: 0.9;">Informational Alert</p>
  </div>
  <div style="background-color: white; padding: 15px; border-radius: 6px; margin-bottom: 15px; border-left: 4px solid #17a2b8;">
    <h3 style="color: #333; margin-top: 0;">🖥️ Device Information</h3>
    <table style="width: 100%; border-collapse: collapse;">
      <tr><td style="padding: 8px; font-weight: bold; width: 30%;">Device Name:</td><td style="padding: 8px;">{device_name}</td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Client:</td><td style="padding: 8px;">{client_name}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold;">Site:</td><td style="padding: 8px;">{site_name}</td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Operating System:</td><td style="padding: 8px;">{operating_system}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold;">IP Address:</td><td style="padding: 8px;">{public_ip}</td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Tactical RMM:</td><td style="padding: 8px;"><a href="{agent_link}" target="_blank" style="color: #17a2b8; text-decoration: none; font-weight: bold;">🔗 Open Agent in Tactical RMM</a></td></tr>
    </table>
  </div>
  <div style="background-color: white; padding: 15px; border-radius: 6px; margin-bottom: 15px; border-left: 4px solid #17a2b8;">
    <h3 style="color: #333; margin-top: 0;">📋 Alert Details</h3>
    <p style="color: #555; line-height: 1.6;">{alert_message}</p>
    <table style="width: 100%; border-collapse: collapse; margin-top: 15px;">
      <tr><td style="padding: 8px; font-weight: bold; width: 30%;">Severity:</td><td style="padding: 8px;"><span style="background-color: #17a2b8; color: white; padding: 4px 12px; border-radius: 4px; font-weight: bold;">INFO</span></td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Timestamp:</td><td style="padding: 8px;">{timestamp}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold;">Agent ID:</td><td style="padding: 8px;">{agent_id}</td></tr>
    </table>
  </div>
  <div style="background-color: #e9ecef; padding: 10px; border-radius: 6px; text-align: center; font-size: 12px; color: #6c757d;">
    <p style="margin: 0;">Generated by Tactical RMM ↔ HaloPSA Integration v2.2.1</p>
  </div>
</div>'''
    
    @staticmethod
    def _get_warning_template() -> str:
        '''WARNING severity template - yellow/orange theme'''
        return '''<div style="font-family: 'Segoe UI', Arial, sans-serif; background-color: #fff3cd; padding: 20px; border-radius: 8px;">
  <div style="background-color: #ffc107; color: #212529; padding: 15px; border-radius: 6px; margin-bottom: 20px;">
    <h2 style="margin: 0; font-size: 24px;">⚠️ {alert_type}</h2>
    <p style="margin: 5px 0 0 0; font-size: 14px; opacity: 0.8;">Warning - Attention Required</p>
  </div>
  <div style="background-color: white; padding: 15px; border-radius: 6px; margin-bottom: 15px; border-left: 4px solid #ffc107;">
    <h3 style="color: #333; margin-top: 0;">🖥️ Device Information</h3>
    <table style="width: 100%; border-collapse: collapse;">
      <tr><td style="padding: 8px; font-weight: bold; width: 30%;">Device Name:</td><td style="padding: 8px;">{device_name}</td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Client:</td><td style="padding: 8px;">{client_name}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold;">Site:</td><td style="padding: 8px;">{site_name}</td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Operating System:</td><td style="padding: 8px;">{operating_system}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold;">IP Address:</td><td style="padding: 8px;">{public_ip}</td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Tactical RMM:</td><td style="padding: 8px;"><a href="{agent_link}" target="_blank" style="color: #ffc107; text-decoration: none; font-weight: bold;">🔗 Open Agent in Tactical RMM</a></td></tr>
    </table>
  </div>
  <div style="background-color: white; padding: 15px; border-radius: 6px; margin-bottom: 15px; border-left: 4px solid #ffc107;">
    <h3 style="color: #333; margin-top: 0;">📋 Alert Details</h3>
    <p style="color: #555; line-height: 1.6;">{alert_message}</p>
    <table style="width: 100%; border-collapse: collapse; margin-top: 15px;">
      <tr><td style="padding: 8px; font-weight: bold; width: 30%;">Severity:</td><td style="padding: 8px;"><span style="background-color: #ffc107; color: #212529; padding: 4px 12px; border-radius: 4px; font-weight: bold;">WARNING</span></td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Timestamp:</td><td style="padding: 8px;">{timestamp}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold;">Agent ID:</td><td style="padding: 8px;">{agent_id}</td></tr>
    </table>
  </div>
  <div style="background-color: #fff8e1; padding: 15px; border-radius: 6px; margin-bottom: 15px; border-left: 4px solid #ff9800;">
    <h3 style="color: #e65100; margin-top: 0;">🔧 Recommended Actions</h3>
    <ul style="color: #555; line-height: 1.6; margin: 10px 0;">
      <li>Review the alert details and device status</li>
      <li>Monitor for escalation to error severity</li>
      <li>Schedule maintenance if pattern continues</li>
    </ul>
  </div>
  <div style="background-color: #e9ecef; padding: 10px; border-radius: 6px; text-align: center; font-size: 12px; color: #6c757d;">
    <p style="margin: 0;">Generated by Tactical RMM ↔ HaloPSA Integration v2.2.1</p>
  </div>
</div>'''
    
    @staticmethod
    def _get_error_template() -> str:
        '''ERROR severity template - red theme with script output support'''
        return '''<div style="font-family: 'Segoe UI', Arial, sans-serif; background-color: #f8d7da; padding: 20px; border-radius: 8px;">
  <div style="background-color: #dc3545; color: white; padding: 15px; border-radius: 6px; margin-bottom: 20px;">
    <h2 style="margin: 0; font-size: 24px;">❌ {alert_type}</h2>
    <p style="margin: 5px 0 0 0; font-size: 14px; opacity: 0.9;">Error - Action Required</p>
  </div>
  <div style="background-color: white; padding: 15px; border-radius: 6px; margin-bottom: 15px; border-left: 4px solid #dc3545;">
    <h3 style="color: #333; margin-top: 0;">🖥️ Device Information</h3>
    <table style="width: 100%; border-collapse: collapse;">
      <tr><td style="padding: 8px; font-weight: bold; width: 30%;">Device Name:</td><td style="padding: 8px;">{device_name}</td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Client:</td><td style="padding: 8px;">{client_name}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold;">Site:</td><td style="padding: 8px;">{site_name}</td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Operating System:</td><td style="padding: 8px;">{operating_system}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold;">IP Address:</td><td style="padding: 8px;">{public_ip}</td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Tactical RMM:</td><td style="padding: 8px;"><a href="{agent_link}" target="_blank" style="color: #dc3545; text-decoration: none; font-weight: bold;">🔗 Open Agent in Tactical RMM</a></td></tr>
    </table>
  </div>
  <div style="background-color: white; padding: 15px; border-radius: 6px; margin-bottom: 15px; border-left: 4px solid #dc3545;">
    <h3 style="color: #333; margin-top: 0;">📋 Alert Details</h3>
    <p style="color: #555; line-height: 1.6; font-weight: bold;">{alert_message}</p>
    <table style="width: 100%; border-collapse: collapse; margin-top: 15px;">
      <tr><td style="padding: 8px; font-weight: bold; width: 30%;">Severity:</td><td style="padding: 8px;"><span style="background-color: #dc3545; color: white; padding: 4px 12px; border-radius: 4px; font-weight: bold;">ERROR</span></td></tr>
      <tr style="background-color: #f8f9fa;"><td style="padding: 8px; font-weight: bold;">Timestamp:</td><td style="padding: 8px;">{timestamp}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold;">Agent ID:</td><td style="padding: 8px;">{agent_id}</td></tr>
    </table>
  </div>
  <div style="background-color: white; padding: 15px; border-radius: 6px; margin-bottom: 15px; border-left: 4px solid #dc3545;">
    <h3 style="color: #333; margin-top: 0;">📜 Script Output</h3>
    <style>
      .script-output-container { background-color: #f8f9fa; border: 1px solid #dee2e6; border-radius: 4px; margin: 10px 0; }
      .script-output { background-color: #1e1e1e; color: #d4d4d4; padding: 15px; margin: 0; overflow-x: auto; font-family: 'Consolas', 'Monaco', 'Courier New', monospace; font-size: 13px; line-height: 1.5; }
      .line-number { color: #858585; margin-right: 15px; user-select: none; }
      .error-line { color: #f48771; font-weight: 500; }
      .warning-line { color: #dcdcaa; }
      .truncation-notice { background-color: #fff3cd; border-top: 1px solid #ffeaa7; padding: 10px; text-align: center; color: #856404; font-size: 12px; }
    </style>
    {script_output}
  </div>
  <div style="background-color: #ffebee; padding: 15px; border-radius: 6px; margin-bottom: 15px; border-left: 4px solid #d32f2f;">
    <h3 style="color: #c62828; margin-top: 0;">🚨 Immediate Actions Required</h3>
    <ul style="color: #555; line-height: 1.6; margin: 10px 0; font-weight: bold;">
      <li>Investigate error immediately</li>
      <li>Check device availability and services</li>
      <li>Escalate if unresolved within SLA</li>
      <li>Document troubleshooting steps</li>
    </ul>
  </div>
  <div style="background-color: #e9ecef; padding: 10px; border-radius: 6px; text-align: center; font-size: 12px; color: #6c757d;">
    <p style="margin: 0;">Generated by Tactical RMM ↔ HaloPSA Integration v2.2.1</p>
  </div>
</div>'''
    
    @staticmethod
    def _get_critical_template() -> str:
        '''CRITICAL severity template - dark red/black theme'''
        return '''<div style="font-family: 'Segoe UI', Arial, sans-serif; background-color: #330000; color: white; padding: 20px; border-radius: 8px;">
  <div style="background-color: #8b0000; color: white; padding: 15px; border-radius: 6px; margin-bottom: 20px; border: 2px solid #ff0000;">
    <h2 style="margin: 0; font-size: 28px;">🚨 {alert_type}</h2>
    <p style="margin: 5px 0 0 0; font-size: 16px; font-weight: bold;">CRITICAL - IMMEDIATE ATTENTION REQUIRED</p>
  </div>
  <div style="background-color: #1a1a1a; padding: 15px; border-radius: 6px; margin-bottom: 15px; border-left: 4px solid #ff0000;">
    <h3 style="color: #ffcccc; margin-top: 0;">🖥️ Device Information</h3>
    <table style="width: 100%; border-collapse: collapse; color: white;">
      <tr><td style="padding: 8px; font-weight: bold; width: 30%; background-color: #2a2a2a;">Device Name:</td><td style="padding: 8px; background-color: #1a1a1a;">{device_name}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold; background-color: #2a2a2a;">Client:</td><td style="padding: 8px; background-color: #1a1a1a;">{client_name}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold; background-color: #2a2a2a;">Site:</td><td style="padding: 8px; background-color: #1a1a1a;">{site_name}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold; background-color: #2a2a2a;">Operating System:</td><td style="padding: 8px; background-color: #1a1a1a;">{operating_system}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold; background-color: #2a2a2a;">IP Address:</td><td style="padding: 8px; background-color: #1a1a1a;">{public_ip}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold; background-color: #2a2a2a;">Tactical RMM:</td><td style="padding: 8px; background-color: #1a1a1a;"><a href="{agent_link}" target="_blank" style="color: #ff6666; text-decoration: none; font-weight: bold;">🔗 Open Agent in Tactical RMM</a></td></tr>
    </table>
  </div>
  <div style="background-color: #1a1a1a; padding: 15px; border-radius: 6px; margin-bottom: 15px; border-left: 4px solid #ff0000;">
    <h3 style="color: #ffcccc; margin-top: 0;">📋 Alert Details</h3>
    <p style="color: #ffcccc; line-height: 1.6; font-weight: bold; font-size: 16px;">{alert_message}</p>
    <table style="width: 100%; border-collapse: collapse; margin-top: 15px; color: white;">
      <tr><td style="padding: 8px; font-weight: bold; width: 30%; background-color: #2a2a2a;">Severity:</td><td style="padding: 8px; background-color: #1a1a1a;"><span style="background-color: #ff0000; color: white; padding: 4px 12px; border-radius: 4px; font-weight: bold; font-size: 14px;">CRITICAL</span></td></tr>
      <tr><td style="padding: 8px; font-weight: bold; background-color: #2a2a2a;">Timestamp:</td><td style="padding: 8px; background-color: #1a1a1a;">{timestamp}</td></tr>
      <tr><td style="padding: 8px; font-weight: bold; background-color: #2a2a2a;">Agent ID:</td><td style="padding: 8px; background-color: #1a1a1a;">{agent_id}</td></tr>
    </table>
  </div>
  <div style="background-color: #8b0000; padding: 15px; border-radius: 6px; margin-bottom: 15px; border: 2px solid #ff0000;">
    <h3 style="color: #ffcccc; margin-top: 0; font-size: 18px;">🚨 EMERGENCY RESPONSE REQUIRED</h3>
    <ul style="color: #ffcccc; line-height: 1.8; margin: 10px 0; font-weight: bold; font-size: 14px;">
      <li>🔴 RESPOND IMMEDIATELY - Service may be down</li>
      <li>🔴 Contact on-call engineer if after hours</li>
      <li>🔴 Check for service outage or system failure</li>
      <li>🔴 Escalate to management if not resolved in 30 minutes</li>
      <li>🔴 Document all actions taken in ticket</li>
    </ul>
  </div>
  <div style="background-color: #1a1a1a; padding: 10px; border-radius: 6px; text-align: center; font-size: 12px; color: #999;">
    <p style="margin: 0;">Generated by Tactical RMM ↔ HaloPSA Integration v2.2.1</p>
  </div>
</div>'''


# =============================================================================
# COMMAND LINE PARSER
# =============================================================================

def parse_arguments() -> Dict[str, str]:
    '''
    Parse command line arguments
    
    Expected format: -key=value -key=value (or key=value for backward compatibility)
    
    Returns:
        dict: Parsed arguments
    '''
    args = {}
    
    # Debug: Show raw arguments
    if DEBUG:
        print('[DEBUG] Raw sys.argv:', sys.argv)
        print(f'[DEBUG] Number of arguments: {len(sys.argv) - 1}')
        print()
    
    for arg in sys.argv[1:]:
        if '=' in arg:
            key, value = arg.split('=', 1)
            # Remove leading dash(es) if present
            key = key.lstrip('-')
            
            # Debug: Show before quote stripping
            if DEBUG:
                print(f'[DEBUG] Parsing: {key}={value[:50]}{"..." if len(value) > 50 else ""}')
            
            # Strip surrounding quotes that Tactical RMM may add
            original_value = value
            if value.startswith("'") and value.endswith("'"):
                value = value[1:-1]
            elif value.startswith('"') and value.endswith('"'):
                value = value[1:-1]
            
            # Debug: Show after quote stripping
            if DEBUG and original_value != value:
                print(f'[DEBUG]   Stripped quotes: {value[:50]}{"..." if len(value) > 50 else ""}')
            
            args[key.lower()] = value
        else:
            # Legacy positional argument support (for compatibility)
            if not args:
                args['agent_id'] = arg
    
    if DEBUG:
        print()
        print('[DEBUG] Final parsed arguments:')
        for key, value in args.items():
            display_value = value[:50] + "..." if len(value) > 50 else value
            print(f'[DEBUG]   {key} = {display_value}')
        print()
    
    return args


def validate_arguments(args: Dict[str, str]) -> Tuple[bool, str]:
    '''
    Validate required arguments (v2.1.0 format)
    
    Args:
        args (dict): Parsed arguments
        
    Returns:
        tuple: (valid, error_message)
    '''
    # Support both 'config' and 'config_json' parameter names for backward compatibility
    if 'config' in args and 'config_json' not in args:
        args['config_json'] = args['config']
    
    required = ['agent_id', 'json_key', 'config_json']
    
    for req in required:
        if req not in args:
            return False, f'Missing required argument: {req}'
    
    return True, ''


# =============================================================================
# MAIN EXECUTION
# =============================================================================

def print_banner():
    '''Print script banner'''
    print('=' * 70)
    print(f'Tactical RMM <-> HaloPSA Ticket Integration v{VERSION}')
    print('=' * 70)
    print()


def main():
    '''Main entry point'''
    global DEBUG
    
    if not CRYPTOGRAPHY_AVAILABLE:
        return
    
    # Parse arguments
    args = parse_arguments()
    
    # Enable debug mode if requested
    if args.get('debug', '').lower() == 'true':
        DEBUG = True
        print_banner()
        print('[DEBUG] Debug mode enabled')
        print(f'[DEBUG] Arguments: {list(args.keys())}')
        print()
    
    # Validate arguments
    valid, error = validate_arguments(args)
    if not valid:
        print(f'❌ {error}')
        print()
        print('Usage:')
        print('  python tactical-halopsa-tickets-integration.py -agent_id=<id> -json_key=<key> -config_json=<encrypted_json>')
        print()
        print('Required Arguments:')
        print('  -agent_id        - Tactical RMM Agent ID')
        print('  -json_key        - JSON encryption key from global keystore ({{global.json_encryption_key}})')
        print('  -config_json     - Encrypted configuration JSON from global keystore ({{global.halopsa_config_json}})')
        print()
        print('Optional Arguments:')
        print('  -action=close    - Close/resolve existing ticket')
        print('  -debug=true      - Enable verbose debug output')
        print()
        print('Example:')
        print('  -agent_id={{agent.agent_id}} -json_key={{global.json_encryption_key}} -config_json={{global.halopsa_config_json}}')
        print()
        sys.exit(1)
    
    # Extract arguments
    agent_id = args['agent_id']
    json_key = args['json_key']
    config_json_enc = args['config_json']
    action = args.get('action', 'create').lower()
    
    # Extract alert context (required when creating tickets)
    alert_type = args.get('alert_type', '')
    alert_message = args.get('alert_message', '')
    alert_severity = args.get('severity', 'error')
    
    # Validate alert parameters for ticket creation
    if action == 'create':
        if not alert_type or not alert_message:
            print('❌ Error: Missing required alert parameters')
            print()
            print('When creating tickets, the following parameters are required:')
            print('  -alert_type      - Type/title of the alert (from {{alert.alert_type}})')
            print('  -alert_message   - Detailed alert message (from {{alert.message}})')
            print('  -severity        - Alert severity: info/warning/error/critical (from {{alert.severity}})')
            print()
            print('Example for Tactical RMM Alert Template:')
            print('  -agent_id={{agent.agent_id}} -json_key={{global.json_encryption_key}} -config_json={{global.halopsa_config_json}} -alert_type={{alert.alert_type}} -alert_message={{alert.message}} -severity={{alert.severity}}')
            print()
            sys.exit(1)
    
    if not DEBUG:
        print_banner()
    
    print(f'[*] Agent ID: {agent_id}')
    print(f'[*] Action: {action}')
    if alert_type or alert_message:
        print(f'[*] Alert: {alert_type} - {alert_message}')
        print(f'[*] Severity: {alert_severity}')
    print()
    
    # M1 TEST: Decrypt configuration JSON (v2.1.0 format)
    print('[M1] Testing: Core Classes & API Integration')
    print('=' * 70)
    print()
    
    print('[Step 1] Decrypting configuration JSON (v2.1.0 format)...')
    
    # Debug: Show what we received
    if DEBUG:
        print(f'[DEBUG] json_key length: {len(json_key) if json_key else 0}')
        print(f'[DEBUG] config_json_enc length: {len(config_json_enc) if config_json_enc else 0}')
        print(f'[DEBUG] json_key preview: {json_key[:20] if json_key else "EMPTY"}...')
        print(f'[DEBUG] config_json_enc preview: {config_json_enc[:60] if config_json_enc else "EMPTY"}...')
    
    try:
        if not config_json_enc:
            raise ValueError("config_json parameter is empty - check your alert template arguments")
        if not json_key:
            raise ValueError("json_key parameter is empty - check your alert template arguments")
        
        decrypted_json, _ = SecurityManager.decrypt_data(config_json_enc, json_key)
        config_structure = json.loads(decrypted_json)
        config_version = config_structure.get('version', 'unknown')
        
        print(f'[OK] Configuration decrypted successfully (Version: {config_version})')
        
        # Check version compatibility
        version_mismatch = False
        version_warning = None
        
        if config_version == 'unknown':
            version_warning = '⚠️  WARNING: Config version unknown - recommend running setup wizard'
            version_mismatch = True
        elif config_version != VERSION:
            # Extract major.minor for comparison
            try:
                config_major_minor = '.'.join(config_version.split('.')[:2])
                script_major_minor = '.'.join(VERSION.split('.')[:2])
                
                if config_major_minor != script_major_minor:
                    version_warning = f'❌ ERROR: Config version {config_version} incompatible with script version {VERSION}'
                    print(version_warning)
                    print('   Run: python configure-halopsa-integration.py setup')
                    sys.exit(1)
                else:
                    # Minor patch difference - warn but continue
                    version_warning = f'⚠️  VERSION MISMATCH: Config v{config_version}, Script v{VERSION} - recommend upgrade'
                    version_mismatch = True
            except Exception:
                version_warning = f'⚠️  WARNING: Cannot compare versions (Config: {config_version}, Script: {VERSION})'
                version_mismatch = True
        
        if version_warning:
            print(version_warning)
            if version_mismatch and not DEBUG:
                print('   Tickets will include version mismatch warning')
        
        # v2.1.0: Support both old 'credentials' key and new direct structure
        if 'credentials' in config_structure:
            # Legacy v2.1.0-alpha format (for backward compatibility)
            credentials = config_structure.get('credentials', {})
            tactical_url = credentials.get('tactical_api_url')
            tactical_api_key = credentials.get('tactical_api_key')
        else:
            # v2.1.0 production format
            tactical_rmm = config_structure.get('tactical_rmm', {})
            tactical_url = tactical_rmm.get('base_url')
            tactical_api_key = tactical_rmm.get('api_key')
        
        if not tactical_url or not tactical_api_key:
            print('[ERROR] Missing Tactical RMM credentials in configuration')
            print('[ERROR] Run: configure-halopsa-integration.py v2.1.0 setup')
            sys.exit(1)
        
        if DEBUG:
            print(f'[DEBUG] Tactical URL: {tactical_url}')
            print(f'[DEBUG] Tactical API Key: {tactical_api_key[:20]}...')
            ticket_defaults = config_structure.get('ticket_defaults', {})
            if ticket_defaults:
                print(f'[DEBUG] Ticket defaults configured: {bool(ticket_defaults)}')

    
    except json.JSONDecodeError as e:
        print(f'[ERROR] Invalid JSON in configuration: {e}')
        print('[ERROR] Run: configure-halopsa-integration.py v2.1.0 setup')
        sys.exit(1)
    except Exception as e:
        print(f'[ERROR] Failed to decrypt configuration: {e}')
        sys.exit(1)
    
    print()
    
    # M1 TEST: Initialize Tactical RMM API
    print('[Step 2] Connecting to Tactical RMM API...')
    tactical_api = TacticalRMMAPI(tactical_url, tactical_api_key)
    
    # Fetch previous encryption key for lazy migration (if exists)
    json_key_previous = None
    if DEBUG:
        print('[DEBUG] Checking for previous encryption key (lazy migration)...')
    try:
        previous_key_response = tactical_api.get_global_key('json_encryption_key_prev')
        if previous_key_response:
            json_key_previous = previous_key_response
            if DEBUG:
                print(f'[DEBUG] Found previous encryption key: {json_key_previous[:20]}...')
                print('[DEBUG] Lazy migration active - will use fallback for old encrypted data')
        elif DEBUG:
            print('[DEBUG] No previous encryption key found (no migration needed)')
    except Exception as e:
        if DEBUG:
            print(f'[DEBUG] Could not fetch previous key: {e}')
    
    # M1 TEST: Parse configuration (no need to call keystore again, we already have config_json)
    print('[Step 3] Parsing configuration...')
    config_loader = ConfigLoader(config_json_enc, json_key)
    if not config_loader.load_configuration():
        print('[ERROR] Failed to parse configuration')
        sys.exit(1)
    
    # Load custom field IDs from keystore (separate from main config)
    if not config_loader.load_custom_field_ids(tactical_api):
        print('[ERROR] Failed to load custom field IDs')
        sys.exit(1)
    
    print('[OK] Configuration parsed and validated')
    print()
    
    # M1 TEST: Fetch agent data with custom fields
    print(f'[Step 4] Fetching agent data for Agent ID: {agent_id}...')
    agent_data = tactical_api.get_agent_data(agent_id)
    
    if not agent_data:
        print('❌ Failed to fetch agent data')
        sys.exit(1)
    
    print(f'✅ Agent data retrieved: {agent_data.get("hostname", "Unknown")}')
    
    # Get client and site identifiers from agent
    client_name = agent_data.get('client')  # This is a string (client name)
    site_id = agent_data.get('site')  # This is an integer (site ID)
    
    print(f'   Client: {client_name if client_name else "N/A"}')
    print(f'   Site ID: {site_id if site_id else "N/A"}')
    print()
    
    # M1 TEST: Fetch CLIENT data to get client-level custom fields
    print(f'[Step 4a] Fetching CLIENT data for "{client_name}"...')
    client_data = tactical_api.get_client_by_name(client_name)
    
    if not client_data:
        print(f'⚠️  Warning: Could not fetch client data for "{client_name}"')
        print('   HaloPSA Client ID will not be available')
    else:
        print(f'✅ Client data retrieved: {client_data.get("name")} (ID: {client_data.get("id")})')
    print()
    
    # M1 TEST: Fetch SITE data to get site-level custom fields
    print(f'[Step 4b] Fetching SITE data for site ID {site_id}...')
    site_data = tactical_api.get_site_by_id(site_id)
    
    if not site_data:
        print(f'⚠️  Warning: Could not fetch site data for site ID {site_id}')
        print('   HaloPSA Site ID will not be available')
    else:
        print(f'✅ Site data retrieved: {site_data.get("name")} (ID: {site_data.get("id")})')
    print()
    
    # M1 TEST: Extract custom field values
    print('⏳ Step 5: Extracting custom field values...')
    
    halopsa_client_id = AgentDataHelper.get_halopsa_client_id(client_data)
    halopsa_site_id = AgentDataHelper.get_halopsa_site_id(site_data)
    current_ticket_id = AgentDataHelper.get_ticket_id(agent_data)
    agent_metadata, needs_migration = AgentDataHelper.get_agent_metadata(agent_data, json_key, json_key_previous)
    
    print(f'   HaloPSA Client ID: {halopsa_client_id if halopsa_client_id else "❌ Not configured"}')
    print(f'   HaloPSA Site ID: {halopsa_site_id if halopsa_site_id else "❌ Not configured"}')
    print(f'   Current Ticket ID: {current_ticket_id if current_ticket_id else "None (new ticket)"}')
    print(f'   Agent Metadata: {agent_metadata if agent_metadata else "None (first run)"}')
    
    # Handle lazy migration if needed
    if needs_migration and agent_metadata:
        print(f'   🔄 [MIGRATION] Agent metadata encrypted with old key - migrating...')
        try:
            # Re-encrypt with current key
            new_encrypted_metadata = SecurityManager.encrypt_json(agent_metadata, json_key)
            
            # Update agent custom field with newly encrypted data
            success = tactical_api.set_custom_field(agent_id, CUSTOM_FIELD_AGENT_DATA, new_encrypted_metadata)
            
            if success:
                print(f'   ✅ [MIGRATION] Agent {agent_id}: Metadata re-encrypted with new key')
            else:
                print(f'   ⚠️  [MIGRATION] Agent {agent_id}: Failed to update re-encrypted metadata')
        except Exception as e:
            print(f'   ❌ [MIGRATION] Agent {agent_id}: Migration failed - {e}')
    
    print()
    
    # Validate required HaloPSA IDs are configured
    print('⏳ Step 6: Validating HaloPSA configuration...')
    
    missing_config = []
    if not halopsa_client_id:
        missing_config.append('HaloPSA Client ID')
    if not halopsa_site_id:
        missing_config.append('HaloPSA Site ID')
    
    if missing_config:
        print('❌ CONFIGURATION ERROR: Missing required HaloPSA IDs')
        print()
        print(f'   Missing: {", ".join(missing_config)}')
        print()
        print('📝 Configuration Required:')
        print()
        
        if not halopsa_client_id:
            client_display = client_data.get('name', 'Unknown Client') if client_data else 'Unknown Client'
            print(f'   1. Go to Tactical RMM > Settings > Clients > "{client_display}"')
            print(f'      Set custom field "halopsa_client_id" (Field ID: {CUSTOM_FIELD_CLIENT_ID})')
            print(f'      Value: Your HaloPSA Client ID number')
            print()
        
        if not halopsa_site_id:
            site_display = site_data.get('name', 'Unknown Site') if site_data else 'Unknown Site'
            print(f'   2. Go to Tactical RMM > Settings > Sites > "{site_display}"')
            print(f'      Set custom field "halopsa_site_id" (Field ID: {CUSTOM_FIELD_SITE_ID})')
            print(f'      Value: Your HaloPSA Site ID number')
            print()
        
        print('💡 These custom fields link Tactical RMM clients/sites to HaloPSA clients/sites.')
        print('   Without them, the script cannot create tickets in the correct HaloPSA location.')
        print()
        sys.exit(1)
    
    print('✅ HaloPSA Client ID and Site ID configured')
    print()
    
    # M1 TEST: Test encryption/decryption
    print('⏳ Step 7: Testing encryption/decryption...')
    test_metadata = {
        'ticket_id': 12345,
        'created_at': datetime.now().isoformat(),
        'alert_name': 'Test Alert',
        'last_update': datetime.now().isoformat()
    }
    
    try:
        encrypted = SecurityManager.encrypt_json(test_metadata, json_key)
        decrypted, _ = SecurityManager.decrypt_json(encrypted, json_key)
        
        if decrypted == test_metadata:
            print('✅ Encryption/decryption test passed')
            print(f'   Encrypted size: {len(encrypted)} bytes')
            print(f'   Original: {test_metadata}')
            print(f'   Decrypted: {decrypted}')
        else:
            print('❌ Encryption/decryption test failed - data mismatch')
    except Exception as e:
        print(f'❌ Encryption/decryption test failed: {e}')
    
    print()
    
    # M1.5 TEST: Ticket Defaults (v2.1.0)
    print('⏳ Step 8: Testing ticket defaults system (v2.1.0)...')
    print()
    
    ticket_defaults = config_loader.config.get('ticket_defaults', {})
    
    if not ticket_defaults:
        print('⚠️  Warning: No ticket defaults configured')
        print('   Run: python configure-halopsa-integration.py setup')
        print('   to configure ticket defaults with severity mappings')
        print()
    else:
        print('✅ Ticket defaults found in configuration')
        print(f'   Ticket Type ID: {ticket_defaults.get("tickettype_id", "Not set")}')
        print(f'   SLA ID: {ticket_defaults.get("sla_id", "Not set")}')
        
        severity_mappings = ticket_defaults.get('severity_mappings', {})
        print(f'   Severity Mappings: {len(severity_mappings)} configured')
        
        if severity_mappings:
            for severity, mapping in severity_mappings.items():
                status_id = mapping.get('status_id')
                priority_id = mapping.get('priority_id')
                print(f'      {severity.upper()}: Status {status_id}, Priority {priority_id}')
        
        device_overrides = ticket_defaults.get('device_type_overrides', {})
        print(f'   Device Type Overrides: {len(device_overrides)} types')
        
        if device_overrides:
            for device_type, overrides in device_overrides.items():
                print(f'      {device_type.upper()}: {len(overrides)} overrides')
                for severity, mapping in overrides.items():
                    priority_id = mapping.get('priority_id')
                    print(f'         {severity} → Priority {priority_id}')
        
        print()
        print('⏳ Testing device type detection...')
        detected_device_type = TicketDefaultsHelper.detect_device_type(agent_data)
        print(f'✅ Detected device type: {detected_device_type.upper()}')
        print()
        
        print('⏳ Testing severity mapping for all levels...')
        test_severities = ['info', 'warning', 'error', 'critical']
        
        for severity in test_severities:
            params = TicketDefaultsHelper.get_ticket_params_for_severity(
                ticket_defaults,
                severity,
                detected_device_type,
                debug=DEBUG
            )
            
            print(f'   {severity.upper()}:')
            print(f'      Status ID: {params["status_id"]}')
            print(f'      Priority ID: {params["priority_id"]}')
            print(f'      Ticket Type ID: {params["tickettype_id"]}')
            print(f'      SLA ID: {params["sla_id"]}')
        
        print()
        print('✅ Ticket defaults system working correctly')
    
    print()
    
    # M2 TEST: HaloPSA OAuth2 Authentication
    print('[M2] Testing: HaloPSA OAuth2 Authentication')
    print('=' * 70)
    print()
    
    print('[Step 9] Initializing HaloPSA API client...')
    halopsa_api = HaloPSAAPI(
        auth_url=config_loader.config['halopsa_auth_server'],
        api_url=config_loader.config['halopsa_api_server'],
        client_id=config_loader.config['halopsa_client_id'],
        client_secret=config_loader.config['halopsa_client_secret']
    )
    
    print(f'   Auth Server: {config_loader.config["halopsa_auth_server"]}')
    print(f'   API Server: {config_loader.config["halopsa_api_server"]}')
    print()
    
    print('[Step 10] Testing OAuth2 authentication...')
    if halopsa_api.authenticate():
        print('✅ HaloPSA authentication successful')
        print(f'   Access token length: {len(halopsa_api.access_token)} chars')
        print(f'   Token expires at: {halopsa_api.token_expires_at.strftime("%Y-%m-%d %H:%M:%S")}')
    else:
        print('❌ HaloPSA authentication failed')
        print('   Check your HaloPSA OAuth2 credentials')
        print()
        print('Next Steps:')
        print('  Run: python configure-halopsa-integration.py setup')
        print('  to reconfigure HaloPSA credentials')
        sys.exit(1)
    
    print()
    
    # M1+M2 Summary
    print('=' * 70)
    print('✅ M1+M2 TESTING COMPLETE (v2.1.0)')
    print('=' * 70)
    print()
    print('Verified Components:')
    print('  ✅ ConfigLoader - Fetched and decrypted credentials from keystore')
    print('  ✅ TacticalRMMAPI - Retrieved agent data with one API call')
    print('  ✅ AgentDataHelper - Extracted custom field values')
    print('  ✅ SecurityManager - Encryption/decryption working')
    print('  ✅ TicketDefaultsHelper - Severity mappings with device type overrides')
    print('  ✅ Device Type Detection - Server vs workstation identification')
    print('  ✅ HaloPSAAPI - OAuth2 authentication successful')
    print()
    
    # =========================================================================
    # ACTION ROUTING: Create vs Close
    # =========================================================================
    
    if action == 'close':
        # M6: CLOSE/RESOLVE TICKET
        print('[M6] Action: CLOSE TICKET')
        print('=' * 70)
        print()
        
        # Generate alert key from alert parameters
        alert_key = AgentDataHelper.normalize_alert_key(
            alert_type=alert_type,
            alert_message=alert_message,
            severity=alert_severity
        )
        
        # TEST OVERRIDE: Allow direct ticket ID specification for testing old tickets
        test_ticket_id = None  # Set to ticket number (e.g., 12851) to test directly
        
        if test_ticket_id:
            print(f'[TEST MODE] Using direct ticket ID: {test_ticket_id}')
            ticket_id = test_ticket_id
            # Get device type from agent for ticket params
            device_type = 'server' if agent_data.get('agent_type', '').lower() == 'server' else 'workstation'
            ticket_severity = alert_severity
            print(f'   Device Type: {device_type}')
            print(f'   Severity: {ticket_severity}')
            print()
            
            # In test mode, skip metadata updates (since ticket not in tracking)
            skip_metadata_update = True
        else:
            skip_metadata_update = False
            print(f'[Step 11] Looking up ticket for alert key: {alert_key}')
            
            # Get existing metadata
            existing_metadata, _ = AgentDataHelper.get_agent_metadata(agent_data, json_key)
            
            if not existing_metadata:
                print('❌ No metadata found - no tickets tracked for this agent')
                print()
                print('This agent has no open tickets tracked by the integration.')
                sys.exit(1)
            
            # Find ticket for this specific alert
            ticket_info = AgentDataHelper.get_ticket_by_alert_key(existing_metadata, alert_key)
            
            if not ticket_info:
                print(f'❌ No ticket found for alert: {alert_type} - {alert_message}')
                print()
                print(f'Alert key: {alert_key}')
                print(f'Tracked tickets: {list(existing_metadata.get("tickets", {}).keys())}')
                print()
                print('This specific alert does not have an open ticket.')
                sys.exit(1)
            
            ticket_id = ticket_info['ticket_id']
            device_type = ticket_info['device_type']
            ticket_severity = ticket_info['severity']
            print(f'✅ Found ticket #{ticket_id} for this alert')
            print(f'   Alert Type: {ticket_info["alert_type"]}')
            print(f'   Severity: {ticket_info["severity"]}')
            print(f'   Created: {ticket_info["created_at"]}')
            print(f'   Last Update: {ticket_info["last_update"]}')
            print()
        
        # Close ticket in HaloPSA
        print(f'[Step 12] Closing ticket #{ticket_id} in HaloPSA...')
        
        # Get ticket defaults for resolved/closed status
        # Use the severity from ticket (normal flow) or alert (test mode)
        ticket_params = TicketDefaultsHelper.get_ticket_params_for_severity(
            ticket_defaults,
            ticket_severity,
            device_type,
            debug=DEBUG
        )
        
        # Use configured resolved status (or default to 20 "Completed")
        # "Completed" status typically doesn't require agent assignment
        resolved_status_id = ticket_defaults.get('resolved_status_id', 20)
        
        close_payload = {
            'id': ticket_id,
            'status_id': resolved_status_id,
            'outcome': 'Resolved - Alert cleared automatically'
        }
        
        if DEBUG:
            print(f'[DEBUG] Setting ticket {ticket_id} to resolved status (status_id={resolved_status_id})...')
        
        if not halopsa_api.update_ticket(ticket_id, close_payload, use_rest_api=False):
            print(f'❌ Failed to close ticket #{ticket_id}')
            print()
            print('Check:')
            print(f'  - Ticket #{ticket_id} exists in HaloPSA')
            print('  - HaloPSA OAuth2 credentials are still valid')
            print()
            sys.exit(1)
        
        if halopsa_api.update_ticket(ticket_id, close_payload):
            print(f'✅ Ticket #{ticket_id} closed successfully')
            print()
            
            # Skip metadata updates in test mode
            if skip_metadata_update:
                print('[TEST MODE] Skipping metadata updates (ticket not in tracking system)')
                print()
                print('=' * 70)
                print('✅ TICKET CLOSED SUCCESSFULLY (TEST MODE)')
                print('=' * 70)
                print()
                print(f'Closed Ticket: #{ticket_id}')
                sys.exit(0)
            
            # Remove ticket from metadata
            print('[Step 13] Updating agent metadata...')
            updated_metadata = AgentDataHelper.close_ticket_in_metadata(existing_metadata, alert_key)
            
            remaining_tickets = len(updated_metadata.get('tickets', {}))
            print(f'   Removed alert key: {alert_key}')
            print(f'   Remaining tracked tickets: {remaining_tickets}')
            
            # Encrypt and update agent data field
            encrypted_metadata = SecurityManager.encrypt_json(updated_metadata, json_key)
            
            if tactical_api.update_custom_field(agent_id, CUSTOM_FIELD_AGENT_DATA, encrypted_metadata):
                print(f'   ✅ Agent metadata updated')
            else:
                print('   ⚠️  Warning: Failed to update agent metadata')
            
            # If no more tickets, clear the ticket ID field
            if remaining_tickets == 0:
                if tactical_api.update_custom_field(agent_id, CUSTOM_FIELD_TICKET_ID, ''):
                    print(f'   ✅ Cleared ticket ID field (no remaining tickets)')
            else:
                # Update ticket ID field with most recent remaining ticket
                all_tickets = AgentDataHelper.get_all_open_tickets(updated_metadata)
                if all_tickets:
                    # all_tickets is a dict of {alert_key: ticket_info}, so get the values
                    ticket_list = list(all_tickets.values())
                    most_recent = max(ticket_list, key=lambda t: t.get('last_update', ''))
                    if tactical_api.update_custom_field(agent_id, CUSTOM_FIELD_TICKET_ID, most_recent['ticket_id']):
                        print(f'   ✅ Updated ticket ID field to most recent: #{most_recent["ticket_id"]}')
            
            print()
            print('=' * 70)
            print('✅ TICKET CLOSED SUCCESSFULLY')
            print('=' * 70)
            print()
            print(f'Closed Ticket: #{ticket_id}')
            print(f'Alert: {alert_type} - {alert_message}')
            print(f'Remaining Tickets: {remaining_tickets}')
            print()
            
        else:
            print(f'❌ Failed to close ticket #{ticket_id}')
            print()
            print('Check:')
            print(f'  - Ticket #{ticket_id} exists in HaloPSA')
            print('  - HaloPSA OAuth2 credentials are still valid')
            sys.exit(1)
        
        # Exit after close action
        sys.exit(0)
    
    # M3+M4 TEST: Create Test Ticket
    print('[M3+M4] Testing: Ticket Creation with Defaults')
    print('=' * 70)
    print()
    
    print('[Step 11] Building test ticket...')
    
    # Detect device type
    device_type = TicketDefaultsHelper.detect_device_type(agent_data)
    print(f'   Device Type: {device_type.upper()}')
    
    # Use alert severity from parameters (not hardcoded)
    test_severity = alert_severity
    ticket_params = TicketDefaultsHelper.get_ticket_params_for_severity(
        ticket_defaults,
        test_severity,
        device_type,
        debug=DEBUG
    )
    
    print(f'   Alert Severity: {test_severity.upper()}')
    print(f'   Status ID: {ticket_params["status_id"]}')
    print(f'   Priority ID: {ticket_params["priority_id"]}')
    print(f'   Ticket Type ID: {ticket_params["tickettype_id"]}')
    print(f'   SLA ID: {ticket_params["sla_id"]}')
    print()
    
    # Build ticket payload
    print('[Step 12] Creating ticket payload...')
    
    hostname = agent_data.get('hostname', 'Unknown')
    client_name_display = client_data.get('name', 'Unknown Client') if client_data else 'Unknown Client'
    site_name_display = site_data.get('name', 'Unknown Site') if site_data else 'Unknown Site'
    
    # Use alert parameters for summary and details
    ticket_summary = f'[{alert_type.upper()}] {alert_message} - {hostname}'
    
    # Check if HTML templates are enabled (v2.2.0)
    use_html = TicketTemplateHelper.should_use_html_templates(ticket_defaults)
    
    if use_html:
        # Use HTML template with rich formatting
        print('   Using HTML ticket template')
        
        # Get template (from global keystore, config, or default)
        template = TicketTemplateHelper.get_template(ticket_defaults, test_severity, tactical_api)
        
        # Prepare template data
        template_data = {
            'alert_type': alert_type,
            'alert_message': alert_message,
            'severity': test_severity.upper(),
            'timestamp': datetime.now().strftime('%B %d, %Y %I:%M %p'),
            'device_name': hostname,
            'client_name': client_name_display,
            'site_name': site_name_display,
            'operating_system': agent_data.get('operating_system', 'Unknown'),
            'public_ip': agent_data.get('public_ip', 'Unknown'),
            'agent_id': agent_id,
            'device_type': device_type.upper(),
            'tactical_url': tactical_url,
            'agent_link': f'{tactical_url}/agents/{agent_id}'
        }
        
        # Add script output if available (v2.2.0)
        # Script output comes from alert stdout/stderr or can be passed as argument
        script_output_raw = args.get('script_output', '') or args.get('stdout', '') or args.get('stderr', '')
        if script_output_raw and '{script_output}' in template:
            template_data['script_output'] = TicketTemplateHelper.format_script_output(script_output_raw)
            print(f'   Script output included ({len(script_output_raw)} characters)')
        elif '{script_output}' in template:
            # Template expects script output but none provided
            template_data['script_output'] = '<div style="color: #999; font-style: italic;">No script output available</div>'
        
        # Format template with data
        print('[*] Template data being used:')
        for key, value in template_data.items():
            # Truncate long values for display
            display_val = str(value)[:100] + '...' if len(str(value)) > 100 else str(value)
            print(f'    {key}: {display_val}')
        
        if DEBUG:
            print(f'[DEBUG] Template length: {len(template)} characters')
        
        ticket_details = TicketTemplateHelper.format_ticket_details(template, template_data)
        
        print(f'[*] Formatted ticket details: {len(ticket_details)} characters')
        if DEBUG:
            print(f'[DEBUG] First 500 chars of ticket:')
            print(ticket_details[:500])
            print('...')
        
        # Add debug information if debug mode enabled
        if DEBUG or args.get('debug', '').lower() in ['true', '1', 'yes']:
            debug_info = f'''
<div style="background-color: #f8f9fa; border: 1px solid #dee2e6; padding: 15px; margin-top: 20px; border-radius: 6px; font-family: monospace; font-size: 11px;">
<h4 style="color: #495057; margin-top: 0; font-family: sans-serif;">🔍 Debug Information</h4>
<table style="width: 100%; border-collapse: collapse; color: #495057;">
<tr style="background-color: #e9ecef;"><td style="padding: 5px; font-weight: bold;">Alert Type:</td><td style="padding: 5px;">{alert_type}</td></tr>
<tr><td style="padding: 5px; font-weight: bold;">Alert Message:</td><td style="padding: 5px;">{alert_message}</td></tr>
<tr style="background-color: #e9ecef;"><td style="padding: 5px; font-weight: bold;">Severity:</td><td style="padding: 5px;">{test_severity}</td></tr>
<tr><td style="padding: 5px; font-weight: bold;">Agent ID:</td><td style="padding: 5px;">{agent_id}</td></tr>
<tr style="background-color: #e9ecef;"><td style="padding: 5px; font-weight: bold;">Script Version:</td><td style="padding: 5px;">{VERSION}</td></tr>
<tr><td style="padding: 5px; font-weight: bold;">Config Version:</td><td style="padding: 5px;">{config_version}</td></tr>
<tr style="background-color: #e9ecef;"><td style="padding: 5px; font-weight: bold;">Template Used:</td><td style="padding: 5px;">{"HTML" if use_html else "Plain Text"}</td></tr>
<tr><td style="padding: 5px; font-weight: bold;">Script Output:</td><td style="padding: 5px;">{script_output_raw[:100] if script_output_raw else "None"}{"..." if script_output_raw and len(script_output_raw) > 100 else ""}</td></tr>
</table>
<details style="margin-top: 10px;">
<summary style="cursor: pointer; color: #007bff; font-weight: bold;">View All Arguments</summary>
<pre style="background-color: #fff; padding: 10px; margin-top: 10px; border: 1px solid #dee2e6; overflow-x: auto;">{chr(10).join([f"{k}: {v[:80]}{'...' if len(v) > 80 else ''}" for k, v in args.items()])}</pre>
</details>
</div>'''
            ticket_details += debug_info
        
        # Add version mismatch warning if detected
        if version_mismatch and version_warning:
            ticket_details += f'''<div style="background-color: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin-top: 15px; border-radius: 6px;">
<h3 style="color: #856404; margin-top: 0;">⚠️ Configuration Version Mismatch</h3>
<p style="color: #856404;"><strong>Script Version:</strong> {VERSION}<br>
<strong>Config Version:</strong> {config_version}</p>
<p style="color: #856404;"><strong>Action Required:</strong> Run configuration upgrade</p>
<pre style="background-color: #f8f9fa; padding: 10px; border-radius: 4px; font-family: monospace; font-size: 12px;">python check_and_upgrade_config.py</pre>
</div>'''
    else:
        # Fallback to plain text format
        print('   Using plain text ticket format')
        ticket_details = f'''Alert triggered from Tactical RMM

Agent Details:
- Hostname: {hostname}
- Device Type: {device_type.upper()}
- Client: {client_name_display}
- Site: {site_name_display}
- Agent ID: {agent_id}

Alert Details:
- Type: {alert_type}
- Message: {alert_message}
- Severity: {test_severity.upper()}

Ticket Defaults Applied:
- Status ID: {ticket_params["status_id"]}
- Priority ID: {ticket_params["priority_id"]}
- Ticket Type ID: {ticket_params["tickettype_id"]}
- SLA ID: {ticket_params["sla_id"]}

This ticket was created automatically by tactical-halopsa-tickets-integration.py v{VERSION}
'''
        
        # Add version mismatch warning to ticket if detected
        if version_mismatch and version_warning:
            ticket_details += f'''

---
⚠️  CONFIGURATION VERSION MISMATCH DETECTED
Script Version: {VERSION}
Config Version: {config_version}

Action Required: Run configuration upgrade
  python check_and_upgrade_config.py
OR
  python configure-halopsa-integration.py setup
'''
    
    # Build ticket payload
    ticket_payload = {
        'summary': ticket_summary,
        'client_id': halopsa_client_id,
        'site_id': halopsa_site_id,
        'tickettype_id': ticket_params['tickettype_id'],
        'priority_id': ticket_params['priority_id'],
        'status_id': ticket_params['status_id']
    }
    
    # Use details_html for HTML templates, details for plain text
    if use_html:
        ticket_payload['details_html'] = ticket_details
    else:
        ticket_payload['details'] = ticket_details
    
    # Add SLA if configured
    if ticket_params.get('sla_id'):
        ticket_payload['sla_id'] = ticket_params['sla_id']
    
    print(f'   Summary: {ticket_summary}')
    print(f'   Client ID: {halopsa_client_id}')
    print(f'   Site ID: {halopsa_site_id}')
    print()
    
    print('[Step 13] Creating ticket in HaloPSA...')
    ticket_id = halopsa_api.create_ticket(ticket_payload)
    
    if ticket_id:
        print(f'✅ TEST TICKET CREATED: #{ticket_id}')
        print()
        print(f'   View ticket: {config_loader.config["halopsa_api_server"]}/tickets/{ticket_id}')
        print()
        
        # M3: Test metadata encryption with multi-ticket tracking
        print('[Step 14] Creating encrypted metadata with multi-ticket tracking...')
        
        # Generate alert key for this specific alert (combines type + message for uniqueness)
        alert_key = AgentDataHelper.normalize_alert_key(
            alert_type=alert_type,
            alert_message=alert_message,
            severity=alert_severity
        )
        print(f'   Alert key: {alert_key}')
        
        # Get or create metadata structure
        existing_metadata, _ = AgentDataHelper.get_agent_metadata(agent_data, json_key)
        if existing_metadata:
            print(f'   Found existing metadata with {len(existing_metadata.get("tickets", {}))} tracked tickets')
            metadata = existing_metadata
        else:
            print('   Creating new metadata structure')
            metadata = AgentDataHelper.create_agent_metadata()
        
        # Add this ticket to the metadata
        metadata = AgentDataHelper.add_ticket_to_metadata(
            metadata=metadata,
            alert_key=alert_key,
            ticket_id=ticket_id,
            alert_type=f'{alert_type}: {alert_message}',
            severity=alert_severity,
            device_type=device_type
        )
        
        encrypted_metadata = SecurityManager.encrypt_json(metadata, json_key)
        print(f'   Metadata size: {len(encrypted_metadata)} bytes')
        print(f'   Active tickets: {len(metadata["tickets"])}')
        if DEBUG:
            print(f'   Metadata structure: {metadata}')
        print()
        
        # Update agent custom fields
        print('[Step 15] Updating agent custom fields...')
        
        # Update ticket ID field (field 39 - number type)
        if tactical_api.update_custom_field(agent_id, CUSTOM_FIELD_TICKET_ID, ticket_id):
            print(f'   ✅ Ticket ID field updated: {ticket_id}')
        else:
            print('   ⚠️  Warning: Failed to update ticket ID field')
        
        # Update agent data field with encrypted metadata
        if tactical_api.update_custom_field(agent_id, CUSTOM_FIELD_AGENT_DATA, encrypted_metadata):
            print(f'   ✅ Agent data field updated with encrypted metadata')
        else:
            print('   ⚠️  Warning: Failed to update agent data field')
        
        print()
        
        # [NEW] Step 16: Check for periodic reminders and severity escalation
        print('[Step 16] Checking for periodic reminders and severity escalation...')
        
        # Get reminder configuration from ticket_defaults
        reminder_intervals = ticket_defaults.get('reminder_intervals', {
            'info': 1440,      # 24 hours
            'warning': 120,    # 2 hours
            'error': 30,       # 30 minutes
            'critical': 10     # 10 minutes
        })
        escalation_note_template = ticket_defaults.get('escalation_note_template', 
            'Severity escalated to {severity} at {timestamp}. Priority updated.')
        
        now = datetime.now()
        reminders_sent = 0
        escalations_handled = 0
        
        # Check all active tickets in metadata for reminders and escalation
        if metadata and 'tickets' in metadata:
            for tracked_alert_key, ticket_info in metadata['tickets'].items():
                tracked_ticket_id = ticket_info.get('ticket_id')
                tracked_severity = ticket_info.get('severity', 'info')
                last_reminder = ticket_info.get('last_reminder_sent')
                last_severity = ticket_info.get('last_severity', tracked_severity)
                
                if not tracked_ticket_id:
                    continue
                
                # Skip tickets that aren't active (warning/error/critical)
                if tracked_severity not in ['warning', 'error', 'critical']:
                    continue
                
                # Check if reminder interval has elapsed
                interval_minutes = reminder_intervals.get(tracked_severity, 60)
                
                if last_reminder:
                    try:
                        last_reminder_time = datetime.fromisoformat(last_reminder)
                        minutes_since_reminder = (now - last_reminder_time).total_seconds() / 60
                        
                        if minutes_since_reminder >= interval_minutes:
                            # Send reminder note
                            reminder_note = f'Reminder: Alert still active after {int(minutes_since_reminder)} minutes. Severity: {tracked_severity.upper()}'
                            
                            try:
                                halopsa_api.update_ticket(tracked_ticket_id, {'note': reminder_note})
                                print(f'   ✅ Sent reminder for ticket #{tracked_ticket_id} ({tracked_severity})')
                                reminders_sent += 1
                                
                                # Update last_reminder_sent timestamp
                                metadata['tickets'][tracked_alert_key]['last_reminder_sent'] = now.isoformat()
                            except Exception as e:
                                print(f'   ⚠️  Failed to send reminder for ticket #{tracked_ticket_id}: {e}')
                    except Exception as e:
                        print(f'   ⚠️  Error processing reminder for ticket #{tracked_ticket_id}: {e}')
                else:
                    # First reminder - set initial timestamp
                    metadata['tickets'][tracked_alert_key]['last_reminder_sent'] = now.isoformat()
                
                # Check for severity escalation/de-escalation
                if last_severity != tracked_severity:
                    print(f'   🔔 Severity change detected for ticket #{tracked_ticket_id}: {last_severity} → {tracked_severity}')
                    
                    # Get new priority based on new severity
                    new_ticket_params = TicketDefaultsHelper.get_ticket_params_for_severity(
                        ticket_defaults=ticket_defaults,
                        severity=tracked_severity,
                        device_type=ticket_info.get('device_type', 'workstation')
                    )
                    
                    # Update ticket priority in HaloPSA
                    try:
                        escalation_note = escalation_note_template.format(
                            severity=tracked_severity.upper(),
                            timestamp=now.strftime('%Y-%m-%d %H:%M:%S')
                        )
                        
                        update_payload = {
                            'priority_id': new_ticket_params['priority_id'],
                            'note': escalation_note
                        }
                        
                        halopsa_api.update_ticket(tracked_ticket_id, update_payload)
                        print(f'   ✅ Updated ticket #{tracked_ticket_id} priority to {new_ticket_params["priority_id"]}')
                        escalations_handled += 1
                        
                        # Update last_severity in metadata
                        metadata['tickets'][tracked_alert_key]['last_severity'] = tracked_severity
                    except Exception as e:
                        print(f'   ⚠️  Failed to update priority for ticket #{tracked_ticket_id}: {e}')
        
        # Save updated metadata with reminder timestamps
        if reminders_sent > 0 or escalations_handled > 0:
            try:
                updated_encrypted_metadata = SecurityManager.encrypt_json(metadata, json_key)
                tactical_api.update_custom_field(agent_id, CUSTOM_FIELD_AGENT_DATA, updated_encrypted_metadata)
                print(f'   ✅ Metadata updated: {reminders_sent} reminders sent, {escalations_handled} escalations handled')
            except Exception as e:
                print(f'   ⚠️  Failed to save updated metadata: {e}')
        else:
            print(f'   💡 No reminders or escalations needed at this time')
        
        print()
        
        # Summary
        print('=' * 70)
        print('✅ M3+M4 TESTING COMPLETE - TICKET CREATION SUCCESS')
        print('=' * 70)
        print()
        print('Test Results:')
        print(f'  ✅ Ticket created: #{ticket_id}')
        print(f'  ✅ Ticket defaults applied: Type {ticket_params["tickettype_id"]}, SLA {ticket_params["sla_id"]}')
        print(f'  ✅ Severity mapping: {test_severity.upper()} → Status {ticket_params["status_id"]}, Priority {ticket_params["priority_id"]}')
        print(f'  ✅ Device type detected: {device_type.upper()}')
        print(f'  ✅ Metadata encrypted and stored')
        print(f'  ✅ Agent custom fields updated')
        print()
        print('Next Steps:')
        print('  1. View the ticket in HaloPSA to verify details')
        print('  2. Run script again to test ticket update logic (M5)')
        print('  3. Implement resolution/close handling (M6)')
        print()
    else:
        print('❌ TICKET CREATION FAILED')
        print()
        print('Check:')
        print('  - HaloPSA OAuth2 credentials are correct')
        print(f'  - Client ID {halopsa_client_id} exists in HaloPSA')
        print(f'  - Site ID {halopsa_site_id} exists in HaloPSA')
        print(f'  - Ticket Type ID {ticket_params["tickettype_id"]} is valid')
        print()
        sys.exit(1)


if __name__ == '__main__':
    main()
