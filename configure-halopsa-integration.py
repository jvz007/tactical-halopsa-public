#!/usr/bin/env python3
'''
HaloPSA Integration v2.1.0 - Configuration Wizard
==================================================

This script configures and manages encryption keys and API credentials for
the HaloPSA Integration with Tactical RMM using a secure single-JSON design.

ARCHITECTURE (v2.1.0):
======================
- 2 Global Keys in Tactical RMM:
  1. json_encryption_key: 44-char base64 encryption key
  2. halopsa_config_json: Encrypted JSON blob containing all credentials + ticket defaults
  
- Single JSON Structure:
  {
    "version": "2.1.0",
    "created": "ISO timestamp",
    "credentials": {
      "halopsa_client_id": "...",
      "halopsa_client_secret": "...",
      "halopsa_auth_server": "...",
      "halopsa_api_server": "...",
      "tactical_api_key": "...",
      "tactical_api_url": "..."
    },
    "ticket_defaults": {
      "tickettype_id": 21,
      "sla_id": 1,
      "resolved_status_id": 20,
      "severity_mappings": {
        "info": {"status_id": 1, "priority_id": 4},
        "warning": {"status_id": 1, "priority_id": 3},
        "error": {"status_id": 1, "priority_id": 2},
        "critical": {"status_id": 1, "priority_id": 1}
      },
      "device_type_overrides": {
        "server": {
          "warning": {"priority_id": 2},
          "error": {"priority_id": 1},
          "critical": {"priority_id": 1}
        }
      }
    }
  }

QUICK START (INTERACTIVE):
===========================
1. Edit the CONFIGURATION section below with your credentials
2. Run: python configure-halopsa-integration.py setup
   - Step-by-step wizard walks you through configuration
   - Select ticket type, SLA, and severity mappings interactively
3. Script encrypts and uploads to Tactical RMM Global Keystore
4. Verify: python configure-halopsa-integration.py list
5. Optional: Clear credentials from this file after setup

QUICK START (NON-INTERACTIVE FOR TACTICAL RMM):
================================================
1. Edit the CONFIGURATION section below with your credentials
2. Run locally: python configure-halopsa-integration.py generate-config
   - Displays all available ticket types, SLAs, statuses, and priorities
   - Shows ready-to-use auto-setup command with recommended values
3. Copy the auto-setup command and adjust IDs as needed
4. Run in Tactical RMM Script Manager:
   python configure-halopsa-integration.py auto-setup \
     --ticket-type 21 \
     --sla 1 \
     --severities 1,4,1,3,1,2,1,1 \
     --server-overrides 2,1,1
5. Done! No interaction required.

INTERACTIVE COMMANDS:
=====================
generate-config - Display all HaloPSA options and generate auto-setup command
setup           - Run complete setup wizard with step-by-step guidance
setup-fields    - Create custom fields in Tactical RMM
verify-fields   - Verify custom fields exist
test-halopsa    - Test HaloPSA API connection and display all options
                  Add --save-local to save results to JSON file
list            - List all global keys in Tactical RMM
check-key       - Check if a specific key exists
update-key      - Update an existing key value directly
update-cred     - Update credential in encrypted JSON config (interactive)
sync            - Sync keys from local backup to Tactical RMM
rotate-keys     - Generate new encryption key and re-encrypt config
delete          - Delete HaloPSA integration keys from Tactical RMM
validate        - Validate local configuration file
test            - Test encryption/decryption

AUTOMATED COMMANDS (for Tactical RMM script manager - no interaction):
=======================================================================
auto-setup            - Complete automated setup from command-line arguments
  --ticket-type ID    - Ticket type ID (required)
  --sla ID            - SLA ID (required)
  --severities VALUES - 8 comma-separated values (required):
                        info_status,info_priority,warning_status,warning_priority,
                        error_status,error_priority,critical_status,critical_priority
  --server-overrides VALUES     - Optional: 3 comma-separated priority IDs:
                                  warning_priority,error_priority,critical_priority
  --workstation-overrides VALUES - Optional: 3 comma-separated priority IDs
  --tactical-url URL  - Tactical API URL (default: hardcoded)
  --tactical-key KEY  - Tactical API Key (default: hardcoded)
  
  Example:
    python configure-halopsa-integration.py auto-setup \
      --ticket-type 21 \
      --sla 1 \
      --severities 1,4,1,3,1,2,1,1 \
      --server-overrides 2,1,1

auto-update-cred      - Update credential non-interactively
  --credential NAME   - Credential to update (required)
  --value VALUE       - New value (required)
  --config PATH       - Config file (default: halopsa-config.json)
  --tactical-url URL  - Tactical API URL (default: hardcoded)
  --tactical-key KEY  - Tactical API Key (default: hardcoded)
  --no-upload         - Skip upload to Tactical RMM

auto-sync             - Sync config to Tactical RMM non-interactively
  --config PATH       - Config file (default: halopsa-config.json)
  --tactical-url URL  - Tactical API URL (default: hardcoded)
  --tactical-key KEY  - Tactical API Key (default: hardcoded)

auto-validate         - Validate local config file non-interactively
  --config PATH       - Config file (default: halopsa-config.json)
  --test-connections  - Test HaloPSA and Tactical connections

auto-validate-remote  - Validate config from Tactical RMM (no local file)
  --tactical-url URL  - Tactical API URL (default: hardcoded)
  --tactical-key KEY  - Tactical API Key (default: hardcoded)
  --test-connections  - Test HaloPSA and Tactical connections

auto-show-config      - Display decrypted credentials from Tactical RMM
  --tactical-url URL  - Tactical API URL (default: hardcoded)
  --tactical-key KEY  - Tactical API Key (default: hardcoded)
  --mask-secrets      - Mask sensitive values (first 10 chars only)

WORKFLOW (INTERACTIVE):
=======================
1. Initial Setup:
   - Edit configuration below
   - Run: python configure-halopsa-integration.py setup
   - Follow step-by-step wizard:
     • Step 1: Select ticket type (grouped by team)
     • Step 2: Select SLA
     • Step 3: Map severities to status & priority
     • Step 4: Optional device type overrides
   - Backup created: halopsa-config.json
   - Keys uploaded to Tactical RMM Global Keystore

2. Verification:
   - Run: python configure-halopsa-integration.py list
   - Should see: json_encryption_key and halopsa_config_json

3. Integration Script Usage:
   - Fetch keys: {{global.json_encryption_key}} and {{global.halopsa_config_json}}
   - Decrypt JSON to get credentials and ticket defaults
   - Use ticket defaults for automated ticket creation

4. Maintenance:
   - Update credentials: python configure-halopsa-integration.py update-cred
   - Rotate keys: python configure-halopsa-integration.py rotate-keys

WORKFLOW (NON-INTERACTIVE FOR TACTICAL RMM):
=============================================
1. Generate Configuration Command:
   - Edit configuration below
   - Run locally: python configure-halopsa-integration.py generate-config
   - Review displayed options:
     • Ticket types grouped by team
     • SLAs with their associated priorities
     • All statuses
   - Copy the generated auto-setup command

2. Customize Command:
   - Adjust ticket-type, sla, and severity IDs as needed
   - Add server/workstation overrides if desired

3. Run in Tactical RMM Script Manager:
   - Paste the auto-setup command
   - No interaction required - completes automatically
   - Keys uploaded to Tactical RMM Global Keystore

4. Setup Custom Fields:
   - Run: python configure-halopsa-integration.py setup-fields
   - Creates 4 custom fields in Tactical RMM

5. Deploy Integration Script:
   - Deploy tactical-halopsa-tickets-integration.py v2.1
   - Use global keys in alert template

TICKET DEFAULTS CONFIGURATION:
===============================
Ticket defaults control how tickets are created based on alert severity
and device type:

- Severities: info, warning, error, critical
- Device Types: server, workstation
- Each severity maps to: status_id + priority_id
- Optional: Override priorities for specific device types
  (e.g., escalate server errors to higher priority)

Example Configuration:
  Info alerts → Status: New, Priority: Normal
  Warning alerts → Status: New, Priority: Normal
  Error alerts → Status: New, Priority: Critical
  Critical alerts → Status: New, Priority: Emergency
  
  Server overrides:
    Warning → Priority: Critical (escalated)
    Error → Priority: Emergency (escalated)
    Critical → Priority: Emergency

SECURITY NOTES:
===============
   - Validate: python configure-halopsa-integration.py auto-validate-remote

5. Cleanup:
   - Delete this script after successful setup
   - Keep halopsa-config.json backup in secure location

SECURITY NOTES:
===============
- Uses Fernet encryption (AES 128-bit CBC + HMAC SHA256)
- Encryption key is 44-character base64 URL-safe string
- All credentials encrypted in single JSON blob
- Backup file contains encryption key (keep secure!)
- This is a "run once and delete" script
- Hardcoded credentials should be cleared after setup

DEPENDENCIES:
=============
pip install cryptography requests

API REFERENCES:
===============
- Tactical RMM API: /core/globalkeystore/
- HaloPSA OAuth2: https://[domain].halopsa.com/auth/token
- Encryption: cryptography.fernet.Fernet

MIGRATION FROM v2.0:
====================
v2.0 used 8+ separate global keys (one per credential)
v2.1.0 uses 2 global keys (encryption key + encrypted JSON)
Run setup to create v2.1.0 config, then delete old v2.0 keys

Author: GitHub Copilot Assistant
Version: 2.2.1
Date: November 8, 2025
License: MIT
'''

# ============================================================================
# CONFIGURATION - Edit these values before running setup
# ============================================================================

# HaloPSA OAuth2 Credentials
# Get these from HaloPSA: Settings > Integrations > OAuth2 Applications
HALOPSA_CLIENT_ID = 'your-halopsa-client-id-here'
HALOPSA_CLIENT_SECRET = 'your-halopsa-client-secret-here'

# HaloPSA Server URLs
# Replace 'yourdomain' with your actual HaloPSA domain
HALOPSA_AUTH_SERVER = 'https://yourdomain.halopsa.com/auth'
HALOPSA_API_SERVER = 'https://yourdomain.halopsa.com'

# Tactical RMM API Credentials
# Get API key from Tactical RMM: Settings > Global Settings > API Keys
TACTICAL_API_URL = 'https://your-tactical-rmm-url.com'
TACTICAL_API_KEY = 'your-tactical-rmm-api-key-here'

# ============================================================================
# DO NOT EDIT BELOW THIS LINE
# ============================================================================

import sys
import secrets
import getpass
import json
import requests
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
import base64
import hashlib

# Try to import cryptography
try:
    from cryptography.fernet import Fernet
    CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    CRYPTOGRAPHY_AVAILABLE = False
    print('❌ ERROR: cryptography module not found!')
    print('   Install with: pip install cryptography')
    sys.exit(1)

# Configuration version tracking
CONFIG_VERSION = '2.2.1'  # Current version with global keystore template management
CONFIG_VERSION_HISTORY = {
    '2.1.0': 'Initial v2.1.0 - Single JSON config with ticket defaults',
    '2.1.1': 'Added json_encryption_key_prev for lazy migration support',
    '2.1.2': 'Added reminder_intervals and escalation_note_template for periodic reminders',
    '2.2.0': 'Added HTML ticket templates with severity-based formatting',
    '2.2.1': 'Templates moved to global keystore (halopsa_template_*) with agent links'
}


# =============================================================================
# ENCRYPTION UTILITIES
# =============================================================================

class SecurityManager:
    '''
    Security Manager for Encryption Operations
    ==========================================
    
    Handles all encryption/decryption operations using Fernet
    (authenticated encryption with timestamps).
    '''
    
    @staticmethod
    def generate_encryption_key() -> str:
        '''
        Generate a secure random encryption key suitable for Fernet
        
        Returns:
            str: Base64-encoded 32-byte key
        '''
        return Fernet.generate_key().decode()
    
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
    def encrypt_credential(value: str, encryption_key: str) -> str:
        '''
        Encrypt a credential value
        
        Args:
            value (str): The credential to encrypt
            encryption_key (str): The encryption key
            
        Returns:
            str: Encrypted credential (base64 encoded)
        '''
        try:
            key = SecurityManager.derive_key_from_passphrase(encryption_key)
            fernet = Fernet(key)
            encrypted = fernet.encrypt(value.encode())
            return encrypted.decode()
        except Exception as e:
            raise Exception(f'Encryption failed: {e}')
    
    @staticmethod
    def decrypt_credential(encrypted_value: str, encryption_key: str, fallback_key: Optional[str] = None) -> tuple[str, bool]:
        '''
        Decrypt a credential value with optional fallback key support
        
        This method implements lazy migration for encryption key rotation:
        1. Try decrypting with current key
        2. If fails and fallback_key provided, try fallback key
        3. If fallback succeeds, return decrypted value with needs_migration=True
        
        Args:
            encrypted_value (str): The encrypted credential
            encryption_key (str): The current encryption key
            fallback_key (str, optional): Previous encryption key for migration
            
        Returns:
            tuple[str, bool]: (decrypted_value, needs_migration)
                - decrypted_value: The decrypted credential
                - needs_migration: True if decrypted with fallback key (needs re-encryption)
        '''
        # Try current key first
        try:
            key = SecurityManager.derive_key_from_passphrase(encryption_key)
            fernet = Fernet(key)
            decrypted = fernet.decrypt(encrypted_value.encode())
            return decrypted.decode(), False  # Successfully decrypted with current key
        except Exception as current_error:
            # Current key failed, try fallback if available
            if fallback_key:
                try:
                    fallback_key_derived = SecurityManager.derive_key_from_passphrase(fallback_key)
                    fallback_fernet = Fernet(fallback_key_derived)
                    decrypted = fallback_fernet.decrypt(encrypted_value.encode())
                    # Successfully decrypted with old key - needs migration
                    return decrypted.decode(), True
                except Exception:
                    # Both keys failed
                    raise Exception(f'Decryption failed with both current and previous keys')
            
            # No fallback key available, raise original error
            raise Exception(f'Decryption failed: {current_error}')
    
    @staticmethod
    def decrypt_credential_simple(encrypted_value: str, encryption_key: str) -> str:
        '''
        Decrypt a credential value (backward compatible - no migration support)
        
        This is a convenience wrapper for code that doesn't need migration handling.
        Returns only the decrypted value, ignoring migration status.
        
        Args:
            encrypted_value (str): The encrypted credential
            encryption_key (str): The encryption key
            
        Returns:
            str: Decrypted credential
        '''
        decrypted, _ = SecurityManager.decrypt_credential(encrypted_value, encryption_key)
        return decrypted
    
    @staticmethod
    def validate_key(key: str) -> bool:
        '''
        Validate that a key is properly formatted for Fernet
        
        Args:
            key (str): The key to validate
            
        Returns:
            bool: True if valid, False otherwise
        '''
        try:
            derived_key = SecurityManager.derive_key_from_passphrase(key)
            Fernet(derived_key)
            return True
        except Exception:
            return False


# =============================================================================
# TACTICAL RMM API CLIENT
# =============================================================================

class TacticalRMMAPI:
    '''
    Tactical RMM API Client for Configuration
    =========================================
    
    Simplified API client for uploading global keys during setup.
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
    
    def validate_connection(self) -> bool:
        '''
        Test connection to Tactical RMM API
        
        Returns:
            bool: True if connection successful
        '''
        try:
            url = f'{self.api_url}/agents/'
            params = {'detail': 'false', 'count': '1'}
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            
            if response.status_code == 200:
                print('✅ Tactical RMM API connection successful')
                return True
            elif response.status_code == 401:
                print('❌ Tactical RMM API authentication failed - check API key')
                return False
            else:
                print(f'❌ Tactical RMM API error: {response.status_code}')
                return False
        except Exception as e:
            print(f'❌ Tactical RMM API connection failed: {e}')
            return False
    
    def get_global_keys(self) -> Optional[list]:
        '''
        Get all global keys from Tactical RMM keystore
        
        Returns:
            list: Global keys data or None if failed
        '''
        try:
            # Try keystore endpoint first (preferred for global keys)
            url = f'{self.api_url}/core/keystore/'
            response = requests.get(url, headers=self.headers, timeout=30)
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f'⚠️  Failed to get global keys: {response.status_code}')
                return None
                
        except Exception as e:
            print(f'❌ Error getting global keys: {e}')
            return None
    
    def check_global_key_exists(self, key_name: str) -> tuple[bool, Optional[dict]]:
        '''
        Check if a global key exists in Tactical RMM keystore
        
        Args:
            key_name (str): Name of the global key to check
            
        Returns:
            tuple[bool, Optional[dict]]: (exists, key_data)
                - exists: True if key exists
                - key_data: Full key object if exists, None otherwise
        '''
        try:
            existing_keys = self.get_global_keys()
            
            if existing_keys is None:
                print(f'⚠️  Could not retrieve keystore to check for {key_name}')
                return False, None
            
            # Find matching key by name
            key_data = next(
                (k for k in existing_keys if k.get('name') == key_name),
                None
            )
            
            if key_data:
                return True, key_data
            else:
                return False, None
                
        except Exception as e:
            print(f'❌ Error checking global key {key_name}: {e}')
            return False, None
    
    def update_global_key(self, key_name: str, new_value: str) -> bool:
        '''
        Update an existing global key value in Tactical RMM keystore
        
        This method will only update if the key already exists.
        Use create_or_update_global_key() to create new keys.
        
        Args:
            key_name (str): Name of the global key to update
            new_value (str): New value to set
            
        Returns:
            bool: True if successful, False if key doesn't exist or update failed
        '''
        try:
            # Check if key exists first
            exists, key_data = self.check_global_key_exists(key_name)
            
            if not exists:
                print(f'❌ Cannot update - global key does not exist: {key_name}')
                return False
            
            # Update the existing key
            key_id = key_data.get('id')
            url = f'{self.api_url}/core/keystore/{key_id}/'
            
            payload = {
                'name': key_name,
                'value': new_value
            }
            
            response = requests.put(url, headers=self.headers, json=payload, timeout=30)
            
            if response.status_code in [200, 201]:
                print(f'✅ Updated global key: {key_name}')
                return True
            else:
                print(f'❌ Update failed for {key_name}: {response.status_code}')
                print(f'   Response: {response.text[:200]}')
                return False
                
        except Exception as e:
            print(f'❌ Error updating global key {key_name}: {e}')
            return False
    
    def create_or_update_global_key(self, key_name: str, key_value: str, description: str = '') -> bool:
        '''
        Create or update a global key in Tactical RMM keystore
        
        Tactical RMM has a dedicated /core/keystore/ endpoint for global keys.
        This method tries to update existing keys first, then creates new ones.
        
        Args:
            key_name (str): Name of the global key
            key_value (str): Value to store
            description (str): Optional description
            
        Returns:
            bool: True if successful
        '''
        try:
            # First, try to get existing keys to see if this one exists
            existing_keys = self.get_global_keys()
            existing_key = None
            
            if existing_keys:
                # Find matching key by name
                existing_key = next(
                    (k for k in existing_keys if k.get('name') == key_name),
                    None
                )
            
            # If key exists, update it
            if existing_key:
                key_id = existing_key.get('id')
                url = f'{self.api_url}/core/keystore/{key_id}/'
                
                payload = {
                    'name': key_name,
                    'value': key_value
                }
                
                response = requests.put(url, headers=self.headers, json=payload, timeout=30)
                
                if response.status_code in [200, 201]:
                    print(f'✅ Updated global key: {key_name}')
                    return True
                else:
                    print(f'⚠️  Update failed for {key_name}: {response.status_code}')
                    print(f'   Response: {response.text[:200]}')
                    return False
            
            # Key doesn't exist, create new one
            url = f'{self.api_url}/core/keystore/'
            
            payload = {
                'name': key_name,
                'value': key_value
            }
            
            response = requests.post(url, headers=self.headers, json=payload, timeout=30)
            
            if response.status_code in [200, 201]:
                print(f'✅ Created global key: {key_name}')
                return True
            elif response.status_code == 400:
                # Key might already exist, try to parse error
                error_text = response.text
                if 'already exists' in error_text.lower() or 'unique' in error_text.lower():
                    print(f'⚠️  Key {key_name} already exists but wasn\'t found in list')
                    print(f'   Try manually checking the keystore')
                    return False
                else:
                    print(f'⚠️  API response for {key_name}: {response.status_code}')
                    print(f'   Response: {error_text[:200]}')
                    return False
            else:
                print(f'⚠️  API response for {key_name}: {response.status_code}')
                print(f'   Response: {response.text[:200]}')
                return False
                
        except Exception as e:
            print(f'❌ Error creating/updating global key {key_name}: {e}')
            return False
    
    def delete_global_key(self, key_name: str) -> bool:
        '''
        Delete a global key from Tactical RMM keystore
        
        Args:
            key_name (str): Name of the global key to delete
            
        Returns:
            bool: True if successful
        '''
        try:
            # Get all keys to find the ID
            keys = self.get_global_keys()
            
            if keys:
                target_key = next(
                    (k for k in keys if k.get('name') == key_name),
                    None
                )
                
                if target_key:
                    key_id = target_key.get('id')
                    delete_url = f'{self.api_url}/core/keystore/{key_id}/'
                    delete_response = requests.delete(
                        delete_url, 
                        headers=self.headers, 
                        timeout=30
                    )
                    
                    if delete_response.status_code in [200, 204]:
                        print(f'✅ Deleted global key: {key_name}')
                        return True
                    else:
                        print(f'❌ Failed to delete {key_name}: {delete_response.status_code}')
                        return False
                else:
                    print(f'⚠️  Global key not found: {key_name}')
                    return False
            else:
                print(f'❌ Failed to get keys for deletion')
                return False
                
        except Exception as e:
            print(f'❌ Error deleting global key {key_name}: {e}')
            return False
    
    def get_custom_fields(self) -> Optional[list]:
        '''
        Get all custom fields from Tactical RMM
        
        Returns:
            list: Custom fields or None if failed
        '''
        try:
            url = f'{self.api_url}/core/customfields/'
            response = requests.get(url, headers=self.headers, timeout=30)
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f'⚠️  Failed to get custom fields: {response.status_code}')
                return None
                
        except Exception as e:
            print(f'❌ Error getting custom fields: {e}')
            return None
    
    def create_custom_field(self, name: str, field_type: str, model: str, 
                           hide_in_ui: bool = False, hide_in_summary: bool = False) -> Optional[int]:
        '''
        Create a custom field in Tactical RMM
        
        Args:
            name (str): Field name
            field_type (str): Field type (text, number, single, multiple, checkbox, datetime)
            model (str): Model (agent, site, client)
            hide_in_ui (bool): Hide field from UI dropdowns (default: False)
            hide_in_summary (bool): Hide field from summary views (default: False)
            
        Returns:
            int: Field ID or None if failed
        '''
        try:
            url = f'{self.api_url}/core/customfields/'
            
            payload = {
                'name': name,
                'model': model,
                'type': field_type,
                'options': [],
                'required': False,
                'default_value_string': '',
                'default_value_bool': False,
                'default_values_multiple': [],
                'hide_in_ui': hide_in_ui,
                'hide_in_summary': hide_in_summary
            }
            
            response = requests.post(url, headers=self.headers, json=payload, timeout=30)
            
            if response.status_code in [200, 201]:
                try:
                    field_data = response.json()
                    
                    # Handle case where API returns just "ok" string instead of object
                    if isinstance(field_data, str):
                        print(f'⚠️  API returned success but no field ID (response: {field_data})')
                        print(f'   Field likely created - fetch all fields to get ID')
                        
                        # Fetch all fields to find the one we just created
                        all_fields = self.get_custom_fields()
                        if all_fields:
                            for field in all_fields:
                                if field.get('name') == name and field.get('model') == model:
                                    field_id = field.get('id')
                                    print(f'✅ Created custom field: {name} (ID: {field_id}, Model: {model})')
                                    return field_id
                        
                        print(f'❌ Could not find newly created field: {name}')
                        return None
                    
                    # Normal case - API returns field object with ID
                    field_id = field_data.get('id')
                    print(f'✅ Created custom field: {name} (ID: {field_id}, Model: {model})')
                    return field_id
                    
                except Exception as json_error:
                    print(f'⚠️  API returned success but JSON parse failed: {json_error}')
                    print(f'   Response: {response.text[:200]}')
                    return None
            else:
                print(f'⚠️  Failed to create custom field {name}: {response.status_code}')
                print(f'   Response: {response.text[:500]}')
                return None
                
        except Exception as e:
            print(f'❌ Error creating custom field {name}: {e}')
            import traceback
            print(f'   Traceback: {traceback.format_exc()[:300]}')
            return None


# =============================================================================
# HALOPSA API CLIENT
# =============================================================================

class HaloPSAAPI:
    '''
    HaloPSA API Client for fetching configuration options
    ======================================================
    
    Provides methods to fetch available statuses, priorities, ticket types,
    and SLAs from HaloPSA to help with configuration setup.
    '''
    
    def __init__(self, client_id: str, client_secret: str, auth_server: str, api_server: str):
        '''
        Initialize HaloPSA API client
        
        Args:
            client_id (str): OAuth2 Client ID
            client_secret (str): OAuth2 Client Secret
            auth_server (str): Auth server URL
            api_server (str): API server URL
        '''
        self.client_id = client_id
        self.client_secret = client_secret
        self.auth_server = auth_server.rstrip('/')
        self.api_server = api_server.rstrip('/')
        self.access_token = None
        self.token_expires = None
    
    def authenticate(self) -> bool:
        '''
        Authenticate with HaloPSA OAuth2 and get access token
        
        Returns:
            bool: True if authentication successful
        '''
        try:
            url = f'{self.auth_server}/token'
            
            headers = {
                'Content-Type': 'application/x-www-form-urlencoded'
            }
            
            data = {
                'grant_type': 'client_credentials',
                'client_id': self.client_id,
                'client_secret': self.client_secret,
                'scope': 'all'
            }
            
            response = requests.post(url, headers=headers, data=data, timeout=30)
            
            if response.status_code == 200:
                token_data = response.json()
                self.access_token = token_data.get('access_token')
                # Token typically expires in 3600 seconds (1 hour)
                expires_in = token_data.get('expires_in', 3600)
                self.token_expires = datetime.now().timestamp() + expires_in
                return True
            else:
                print(f'❌ HaloPSA authentication failed: {response.status_code}')
                return False
                
        except Exception as e:
            print(f'❌ HaloPSA authentication error: {e}')
            return False
    
    def _ensure_authenticated(self) -> bool:
        '''Ensure we have a valid access token'''
        if not self.access_token or (self.token_expires and datetime.now().timestamp() >= self.token_expires):
            return self.authenticate()
        return True
    
    def get_statuses(self) -> Optional[list]:
        '''
        Get all available ticket statuses from HaloPSA
        
        Returns:
            list: List of status objects with id and name, or None if failed
        '''
        if not self._ensure_authenticated():
            return None
        
        try:
            url = f'{self.api_server}/api/Status'
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                statuses = response.json()
                # Return simplified list with just id and name
                return [{'id': s.get('id'), 'name': s.get('name')} for s in statuses if s.get('id') and s.get('name')]
            else:
                print(f'⚠️  Failed to get statuses: {response.status_code}')
                return None
                
        except Exception as e:
            print(f'❌ Error getting statuses: {e}')
            return None
    
    def get_priorities(self, sla_id: Optional[int] = None) -> Optional[list]:
        '''
        Get all available ticket priorities from HaloPSA
        
        NOTE: HaloPSA API returns 'priorityid' (integer) in GET responses,
              but expects 'priority_id' (with underscore) in POST/PUT requests.
              This function returns the integer priorityid for configuration.
        
        Args:
            sla_id (int, optional): Filter priorities by SLA ID
        
        Returns:
            list: List of priority objects with id and name, or None if failed
        '''
        if not self._ensure_authenticated():
            return None
        
        try:
            url = f'{self.api_server}/api/Priority'
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            # Add SLA filter if provided
            params = {}
            if sla_id is not None:
                params['sla_id'] = sla_id
            
            response = requests.get(url, headers=headers, params=params, timeout=30)
            
            if response.status_code == 200:
                priorities = response.json()
                # Use priorityid (integer) instead of id (GUID)
                # Return simplified list with just priorityid as id and name
                result = []
                seen_ids = set()
                
                for p in priorities:
                    priority_id = p.get('priorityid')
                    priority_name = p.get('name')
                    
                    if priority_id and priority_name:
                        # Filter by SLA if specified
                        if sla_id is not None:
                            # Check if priority belongs to the specified SLA
                            priority_sla_id = p.get('slaid') or p.get('sla_id')
                            if priority_sla_id != sla_id:
                                continue
                        
                        # Avoid duplicates (same priorityid can appear multiple times)
                        if priority_id not in seen_ids:
                            result.append({'id': priority_id, 'name': priority_name})
                            seen_ids.add(priority_id)
                
                return result
            else:
                print(f'⚠️  Failed to get priorities: {response.status_code}')
                return None
                
        except Exception as e:
            print(f'❌ Error getting priorities: {e}')
            return None
    
    def get_ticket_types(self) -> Optional[list]:
        '''
        Get all available ticket types from HaloPSA
        
        Returns:
            list: List of ticket type objects with id, name, and team, or None if failed
        '''
        if not self._ensure_authenticated():
            return None
        
        try:
            url = f'{self.api_server}/api/TicketType'
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                ticket_types = response.json()
                # Return list with id, name, and default_team
                return [
                    {
                        'id': t.get('id'), 
                        'name': t.get('name'),
                        'team': t.get('default_team', '')
                    } 
                    for t in ticket_types 
                    if t.get('id') and t.get('name')
                ]
            else:
                print(f'⚠️  Failed to get ticket types: {response.status_code}')
                return None
                
        except Exception as e:
            print(f'❌ Error getting ticket types: {e}')
            return None
    
    def get_slas(self) -> Optional[list]:
        '''
        Get all available SLAs from HaloPSA
        
        Returns:
            list: List of SLA objects with id and name, or None if failed
        '''
        if not self._ensure_authenticated():
            return None
        
        try:
            url = f'{self.api_server}/api/SLA'
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            
            response = requests.get(url, headers=headers, timeout=30)
            
            if response.status_code == 200:
                slas = response.json()
                # Return simplified list with just id and name
                return [{'id': s.get('id'), 'name': s.get('name')} for s in slas if s.get('id') and s.get('name')]
            else:
                print(f'⚠️  Failed to get SLAs: {response.status_code}')
                return None
                
        except Exception as e:
            print(f'❌ Error getting SLAs: {e}')
            return None


# =============================================================================
# HALOPSA VALIDATION
# =============================================================================

def validate_halopsa_credentials(client_id: str, client_secret: str, auth_server: str) -> bool:
    '''
    Validate HaloPSA credentials by attempting authentication
    
    Args:
        client_id (str): OAuth2 Client ID
        client_secret (str): OAuth2 Client Secret
        auth_server (str): Auth server URL
        
    Returns:
        bool: True if credentials are valid
    '''
    try:
        url = f'{auth_server.rstrip("/")}/token'
        
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data = {
            'grant_type': 'client_credentials',
            'client_id': client_id,
            'client_secret': client_secret,
            'scope': 'all'
        }
        
        response = requests.post(url, headers=headers, data=data, timeout=30)
        
        if response.status_code == 200:
            print('✅ HaloPSA credentials validated successfully')
            return True
        else:
            print(f'❌ HaloPSA authentication failed: {response.status_code}')
            print(f'   Response: {response.text[:200]}')
            return False
            
    except Exception as e:
        print(f'❌ HaloPSA validation error: {e}')
        return False


# =============================================================================
# HALOPSA OPTION DISPLAY HELPERS
# =============================================================================

def display_halopsa_options(options: list, option_type: str) -> None:
    '''
    Display a list of HaloPSA options in a formatted table
    
    Args:
        options (list): List of {'id': int, 'name': str, 'team': str (optional)} dicts
        option_type (str): Type of option (e.g., "Statuses", "Priorities", "Ticket Types")
    '''
    if not options:
        print(f'⚠️  No {option_type.lower()} available')
        return
    
    # Check if any option has a 'team' field (for ticket types)
    has_team = any('team' in opt and opt['team'] for opt in options)
    
    print(f'\n📋 Available {option_type}:')
    print('=' * 90 if has_team else '=' * 60)
    
    if has_team:
        print(f'{"ID":<8} {"Name":<40} {"Team":<40}')
        print('-' * 90)
        for option in options:
            team = option.get('team', '')
            print(f'{option["id"]:<8} {option["name"]:<40} {team:<40}')
    else:
        print(f'{"ID":<8} {"Name":<50}')
        print('-' * 60)
        for option in options:
            print(f'{option["id"]:<8} {option["name"]:<50}')
    
    print('=' * 90 if has_team else '=' * 60)


def get_halopsa_option_by_id(options: list, option_id: int) -> Optional[Dict]:
    '''
    Find an option by ID in the list
    
    Args:
        options (list): List of option dictionaries
        option_id (int): ID to search for
        
    Returns:
        dict: Option dict if found, None otherwise
    '''
    for option in options:
        if option['id'] == option_id:
            return option
    return None


def prompt_for_option_id(options: list, option_type: str, allow_skip: bool = False) -> Optional[int]:
    '''
    Prompt user to select an option ID from the list
    
    Args:
        options (list): List of available options
        option_type (str): Type of option for display
        allow_skip (bool): If True, allow user to skip this option
        
    Returns:
        int: Selected option ID, or None if skipped/invalid
    '''
    if not options:
        print(f'⚠️  No {option_type.lower()} available from HaloPSA')
        return None
    
    while True:
        skip_text = ' (or press Enter to skip)' if allow_skip else ''
        user_input = input(f'Enter {option_type} ID{skip_text}: ').strip()
        
        if not user_input and allow_skip:
            return None
        
        try:
            option_id = int(user_input)
            option = get_halopsa_option_by_id(options, option_id)
            
            if option:
                print(f'✅ Selected: {option["name"]} (ID: {option["id"]})')
                return option_id
            else:
                print(f'❌ Invalid ID. Please select an ID from the list above.')
        except ValueError:
            print(f'❌ Invalid input. Please enter a numeric ID.')


def display_slas_with_priorities(halopsa_api: 'HaloPSAAPI') -> Dict[int, list]:
    '''
    Display all SLAs with their associated priorities grouped together
    
    Args:
        halopsa_api (HaloPSAAPI): Authenticated HaloPSA API client
        
    Returns:
        dict: Map of SLA ID to list of priorities for that SLA
    '''
    slas = halopsa_api.get_slas()
    if not slas:
        print('⚠️  No SLAs found')
        return {}
    
    print('📋 Available SLAs and Their Priorities:')
    print('=' * 70)
    
    sla_priorities_map = {}
    
    for sla in slas:
        print(f'\n📌 SLA: {sla["name"]} (ID: {sla["id"]})')
        print('-' * 70)
        
        # Fetch priorities for this SLA
        sla_priorities = halopsa_api.get_priorities(sla_id=sla["id"])
        if sla_priorities:
            sla_priorities_map[sla["id"]] = sla_priorities
            print(f'   Available Priorities ({len(sla_priorities)}):')
            for priority in sla_priorities:
                print(f'   • ID {priority["id"]}: {priority["name"]}')
        else:
            sla_priorities_map[sla["id"]] = []
            print('   ⚠️  No priorities found for this SLA')
    
    print('\n' + '=' * 70)
    
    return sla_priorities_map


def display_ticket_types_by_team(ticket_types: list) -> None:
    '''
    Display ticket types grouped by team, similar to SLA display
    
    Args:
        ticket_types (list): List of ticket type dicts with id, name, and team
    '''
    if not ticket_types:
        print('⚠️  No ticket types found')
        return
    
    # Group ticket types by team
    teams = {}
    for tt in ticket_types:
        team = tt.get('team', 'Unassigned')
        if not team:
            team = 'Unassigned'
        if team not in teams:
            teams[team] = []
        teams[team].append(tt)
    
    # Sort teams alphabetically
    sorted_teams = sorted(teams.items())
    
    print('\n📋 Available Ticket Types by Team:')
    print('=' * 70)
    
    for team, types in sorted_teams:
        print(f'\n📌 Team: {team}')
        print('-' * 70)
        print(f'   Available Ticket Types ({len(types)}):')
        for tt in sorted(types, key=lambda x: x['name']):
            print(f'   • ID {tt["id"]}: {tt["name"]}')
    
    print('\n' + '=' * 70)


# =============================================================================
# CONFIGURATION WIZARD
# =============================================================================

def print_banner():
    '''Print welcome banner'''
    print('=' * 70)
    print('🔧 HaloPSA Integration v2.0 - Configuration Wizard')
    print('=' * 70)
    print()
    print('This wizard will:')
    print('  • Generate encryption keys for securing credentials and data')
    print('  • Read your hardcoded configuration from this script')
    print('  • Encrypt sensitive credentials')
    print('  • Automatically upload to Tactical RMM Global Key Store')
    print('  • Save backup to halopsa-config.json')
    print()
    print('⚠️  IMPORTANT: Keep halopsa-config.json secure!')
    print('   It contains encryption keys for disaster recovery.')
    print()
    print('📝 Make sure you\'ve edited the CONFIGURATION section at the top')
    print('   of this script before running setup!')
    print()


def generate_keys(tactical_api: Optional[TacticalRMMAPI] = None, force_new: bool = False) -> str:
    '''
    Generate or retrieve encryption key for JSON configuration
    
    If an existing key is found in Tactical RMM and force_new is False,
    the existing key will be reused to prevent breaking existing encrypted data.
    
    Args:
        tactical_api (TacticalRMMAPI, optional): Tactical API client to check for existing key
        force_new (bool): If True, always generate a new key (for key rotation)
    
    Returns:
        str: JSON encryption key (existing or newly generated)
    '''
    print('🔑 Step 1: Encryption Key')
    print('-' * 70)
    
    existing_key = None
    
    # Try to retrieve existing key if not forcing new key generation
    if not force_new and tactical_api:
        print('  Checking for existing encryption key...')
        key_exists, key_data = tactical_api.check_global_key_exists('json_encryption_key')
        
        if key_exists and key_data:
            existing_key = key_data.get('value')
            if existing_key:
                print(f'  ✅ Found existing encryption key: {existing_key[:20]}...')
                print('  ℹ️  Reusing existing key to preserve encrypted data')
                print()
                return existing_key
        
        print('  ℹ️  No existing key found')
    
    # Generate new key
    if force_new:
        print('  🔄 Generating NEW encryption key (key rotation)...')
    else:
        print('  📝 Generating encryption key...')
    
    json_encryption_key = SecurityManager.generate_encryption_key()
    
    print(f'  ✅ Generated json_encryption_key: {json_encryption_key[:20]}...')
    print()
    
    return json_encryption_key


def collect_halopsa_credentials() -> Dict[str, str]:
    '''
    Read HaloPSA credentials from hardcoded configuration
    
    Returns:
        dict: HaloPSA configuration
    '''
    print('📋 Step 2: Loading HaloPSA Configuration')
    print('-' * 70)
    
    # Check if configuration has been edited
    if HALOPSA_CLIENT_ID == 'your-halopsa-client-id-here':
        print('❌ ERROR: Please edit the CONFIGURATION section at the top of this script!')
        print('   Update HALOPSA_CLIENT_ID, HALOPSA_CLIENT_SECRET, etc.')
        print('   Then run this command again.')
        sys.exit(1)
    
    print(f'  Client ID: {HALOPSA_CLIENT_ID[:20]}...' if len(HALOPSA_CLIENT_ID) > 20 else f'  Client ID: {HALOPSA_CLIENT_ID}')
    print(f'  Client Secret: {"*" * 20}...')
    print(f'  Auth Server: {HALOPSA_AUTH_SERVER}')
    print(f'  API Server: {HALOPSA_API_SERVER}')
    
    print('\n🔍 Validating HaloPSA credentials...')
    if not validate_halopsa_credentials(HALOPSA_CLIENT_ID, HALOPSA_CLIENT_SECRET, HALOPSA_AUTH_SERVER):
        print('\n⚠️  Warning: HaloPSA validation failed!')
        print('   This could mean:')
        print('   - Incorrect Client ID or Secret')
        print('   - Wrong Auth Server URL')
        print('   - Network connectivity issues')
        print('   - HaloPSA server is down')
        print('\\n   You can continue, but tickets won\'t work until this is fixed.')
        proceed = input('   Continue anyway? (yes/no): ').strip().lower()
        if proceed != 'yes':
            print('❌ Setup cancelled.')
            sys.exit(1)
    
    print()
    return {
        'halopsa_client_id': HALOPSA_CLIENT_ID,
        'halopsa_client_secret': HALOPSA_CLIENT_SECRET,
        'halopsa_auth_server': HALOPSA_AUTH_SERVER,
        'halopsa_api_server': HALOPSA_API_SERVER
    }


def collect_tactical_credentials() -> Dict[str, str]:
    '''
    Read Tactical RMM credentials from hardcoded configuration
    
    Returns:
        dict: Tactical RMM configuration
    '''
    print('📋 Step 3: Loading Tactical RMM Configuration')
    print('-' * 70)
    
    # Check if configuration has been edited
    if TACTICAL_API_KEY == 'your-tactical-rmm-api-key-here':
        print('❌ ERROR: Please edit the CONFIGURATION section at the top of this script!')
        print('   Update TACTICAL_API_URL and TACTICAL_API_KEY')
        print('   Then run this command again.')
        sys.exit(1)
    
    print(f'  API URL: {TACTICAL_API_URL}')
    print(f'  API Key: {TACTICAL_API_KEY[:20]}...' if len(TACTICAL_API_KEY) > 20 else f'  API Key: {"*" * len(TACTICAL_API_KEY)}')
    
    print('\n🔍 Validating Tactical RMM credentials...')
    tactical_api = TacticalRMMAPI(TACTICAL_API_URL, TACTICAL_API_KEY)
    
    if not tactical_api.validate_connection():
        print('\n⚠️  Warning: Tactical RMM validation failed!')
        print('   This could mean:')
        print('   - Incorrect API Key')
        print('   - Wrong API URL')
        print('   - Network connectivity issues')
        print('   - Tactical RMM server is down')
        print('\n   Setup cannot continue without valid Tactical RMM credentials.')
        proceed = input('   Continue anyway? (yes/no): ').strip().lower()
        if proceed != 'yes':
            print('❌ Setup cancelled.')
            sys.exit(1)
    
    print()
    return {
        'tactical_api_url': TACTICAL_API_URL,
        'tactical_api_key': TACTICAL_API_KEY
    }


def wait_for_user():
    '''Pause and wait for user to press Enter to continue'''
    input('\n⏸️  Press Enter to continue...')
    print()


def display_step_header(step_number: int, total_steps: int, title: str):
    '''Display a formatted step header'''
    print('\n' + '=' * 70)
    print(f'📍 STEP {step_number} of {total_steps}: {title}')
    print('=' * 70)
    print()


def collect_ticket_defaults(halopsa_api: HaloPSAAPI) -> Dict[str, Any]:
    '''
    Collect ticket default settings from user with HaloPSA API lookup
    Uses a step-by-step approach for easier configuration
    
    Args:
        halopsa_api (HaloPSAAPI): Authenticated HaloPSA API client
        
    Returns:
        dict: Ticket defaults configuration structure
    '''
    print('\n' + '=' * 70)
    print('🎫 TICKET DEFAULTS CONFIGURATION')
    print('=' * 70)
    print('\nThis section configures how tickets are created in HaloPSA based on')
    print('Tactical RMM alert severity (info, warning, error, critical) and')
    print('device type (server, workstation).')
    print()
    print('We\'ll walk through this step-by-step:')
    print('  1️⃣  Select ticket type')
    print('  2️⃣  Select SLA (Service Level Agreement)')
    print('  3️⃣  Map severities to status & priority')
    print('  4️⃣  Optional: Device type overrides')
    print('  5️⃣  Configure reminder intervals & escalation')
    
    wait_for_user()
    
    ticket_defaults = {}
    
    # =========================================================================
    # STEP 1: TICKET TYPE
    # =========================================================================
    display_step_header(1, 5, 'Select Ticket Type')
    
    print('First, choose which ticket type should be used for Tactical RMM alerts.')
    print('💡 TIP: "Alert" ticket type is recommended for monitoring alerts.')
    print()
    
    print('📝 Fetching available ticket types from HaloPSA...')
    ticket_types = halopsa_api.get_ticket_types()
    
    if ticket_types:
        display_ticket_types_by_team(ticket_types)
        tickettype_id = prompt_for_option_id(ticket_types, 'Ticket Type')
        if tickettype_id:
            ticket_defaults['tickettype_id'] = tickettype_id
            selected_type = get_halopsa_option_by_id(ticket_types, tickettype_id)
            print(f'\n✅ Selected: {selected_type["name"]} (ID: {tickettype_id})')
    else:
        print('⚠️  Could not fetch ticket types. You can configure this later.')
        user_input = input('Enter Ticket Type ID manually (or press Enter to skip): ').strip()
        if user_input:
            try:
                ticket_defaults['tickettype_id'] = int(user_input)
                print(f'\n✅ Ticket Type ID set to: {user_input}')
            except ValueError:
                print('❌ Invalid ID, skipping ticket type configuration.')
    
    wait_for_user()
    
    # =========================================================================
    # STEP 2: SLA
    # =========================================================================
    display_step_header(2, 5, 'Select SLA (Service Level Agreement)')
    
    print('Choose which SLA should be applied to tickets.')
    print('💡 NOTE: Priorities are tied to SLAs, so we\'ll show you priorities')
    print('         available for your selected SLA.')
    print()
    
    print('📝 Fetching available SLAs from HaloPSA...')
    slas = halopsa_api.get_slas()
    
    selected_sla_id = None
    if slas:
        display_halopsa_options(slas, 'SLAs')
        sla_id = prompt_for_option_id(slas, 'SLA', allow_skip=True)
        if sla_id:
            ticket_defaults['sla_id'] = sla_id
            selected_sla_id = sla_id
            selected_sla = get_halopsa_option_by_id(slas, sla_id)
            print(f'\n✅ Selected: {selected_sla["name"]} (ID: {sla_id})')
    else:
        print('⚠️  Could not fetch SLAs. You can configure this later.')
        user_input = input('Enter SLA ID manually (or press Enter to skip): ').strip()
        if user_input:
            try:
                ticket_defaults['sla_id'] = int(user_input)
                selected_sla_id = int(user_input)
                print(f'\n✅ SLA ID set to: {user_input}')
            except ValueError:
                print('❌ Invalid ID, skipping SLA configuration.')
    
    wait_for_user()
    
    # =========================================================================
    # STEP 2.5: RESOLVED STATUS
    # =========================================================================
    display_step_header('2.5', 5, 'Select Resolved/Completed Status')
    
    print('Choose which status to use when automatically resolving/closing tickets.')
    print('💡 RECOMMENDATION: Use "Completed" (status 20) if available.')
    print('   Some statuses like "Closed" may require agent assignment.')
    print()
    
    print('📝 Fetching available statuses from HaloPSA...')
    statuses = halopsa_api.get_statuses()
    
    if statuses:
        display_halopsa_options(statuses, 'Statuses')
        status_id = prompt_for_option_id(statuses, 'Resolved Status', allow_skip=False)
        if status_id:
            ticket_defaults['resolved_status_id'] = status_id
            selected_status = get_halopsa_option_by_id(statuses, status_id)
            print(f'\n✅ Selected: {selected_status["name"]} (ID: {status_id})')
    else:
        print('⚠️  Could not fetch statuses.')
        user_input = input('Enter Resolved Status ID manually (recommended: 20 for Completed): ').strip()
        if user_input:
            try:
                ticket_defaults['resolved_status_id'] = int(user_input)
                print(f'\n✅ Resolved Status ID set to: {user_input}')
            except ValueError:
                print('❌ Invalid ID, using default: 20 (Completed)')
                ticket_defaults['resolved_status_id'] = 20
        else:
            print('⚠️  Using default: 20 (Completed)')
            ticket_defaults['resolved_status_id'] = 20
    
    wait_for_user()
    
    # =========================================================================
    # STEP 3: SEVERITY MAPPINGS
    # =========================================================================
    display_step_header(3, 5, 'Map Severities to Status & Priority')
    
    print('Now map each Tactical RMM alert severity to HaloPSA status and priority:')
    print('  • INFO     - Informational alerts')
    print('  • WARNING  - Potential issues')
    print('  • ERROR    - Problems requiring attention')
    print('  • CRITICAL - Urgent problems')
    print()
    
    # Fetch available options
    print('📝 Fetching statuses and priorities from HaloPSA...')
    statuses = halopsa_api.get_statuses()
    
    # Fetch priorities filtered by SLA if one was selected
    if selected_sla_id:
        print(f'   Fetching priorities for SLA ID {selected_sla_id}...')
        priorities = halopsa_api.get_priorities(sla_id=selected_sla_id)
        if not priorities:
            print('⚠️  No priorities found for selected SLA, fetching all priorities...')
            priorities = halopsa_api.get_priorities()
    else:
        priorities = halopsa_api.get_priorities()
    
    if not statuses or not priorities:
        print('⚠️  Could not fetch all required options from HaloPSA.')
        print('   Skipping severity mappings. You can configure this later.')
        wait_for_user()
        return ticket_defaults
    
    # Show available options once
    print('\n📊 Available Options:')
    print()
    display_halopsa_options(statuses, 'Statuses')
    print()
    if selected_sla_id:
        print(f'📋 Available Priorities (for SLA ID {selected_sla_id}):')
    else:
        print('📋 Available Priorities (all SLAs):')
    print('=' * 60)
    print(f'{"ID":<8} {"Name":<50}')
    print('-' * 60)
    for priority in priorities:
        print(f'{priority["id"]:<8} {priority["name"]:<50}')
    print('=' * 60)
    
    wait_for_user()
    
    severity_mappings = {}
    severity_levels = ['info', 'warning', 'error', 'critical']
    
    print('\n' + '-' * 70)
    print('Configure each severity level:')
    print('-' * 70)
    print()
    
    for i, severity in enumerate(severity_levels, 1):
        print(f'\n🔹 Severity {i}/4: {severity.upper()}')
        print('-' * 40)
        
        # Status
        user_input = input(f'  Status ID for {severity} (default: 1 = New): ').strip()
        status_id = int(user_input) if user_input else 1
        
        # Priority
        user_input = input(f'  Priority ID for {severity}: ').strip()
        if not user_input:
            print(f'  ⚠️  Skipping {severity} - priority is required')
            continue
        
        try:
            priority_id = int(user_input)
            priority = get_halopsa_option_by_id(priorities, priority_id)
            status = get_halopsa_option_by_id(statuses, status_id)
            
            severity_mappings[severity] = {
                'status_id': status_id,
                'priority_id': priority_id,
                'priority_name': priority['name'] if priority else 'Unknown'
            }
            
            status_name = status['name'] if status else 'Unknown'
            print(f'  ✅ {severity.upper()}: Status "{status_name}" + Priority "{severity_mappings[severity]["priority_name"]}"')
        except ValueError:
            print(f'  ❌ Invalid input, skipping {severity}')
    
    if severity_mappings:
        ticket_defaults['severity_mappings'] = severity_mappings
        print(f'\n✅ Configured {len(severity_mappings)} severity mappings')
    else:
        print('\n⚠️  No severity mappings configured')
    
    wait_for_user()
    
    # =========================================================================
    # STEP 4: DEVICE TYPE OVERRIDES (Optional)
    # =========================================================================
    display_step_header(4, 5, 'Device Type Overrides (Optional)')
    
    print('You can override priorities for specific device types.')
    print('Example: Escalate server errors to higher priority than workstation errors.')
    print()
    print('Device types:')
    print('  • SERVER      - Physical/virtual servers')
    print('  • WORKSTATION - Desktop/laptop computers')
    print()
    
    configure_overrides = input('Configure device type overrides? (y/N): ').strip().lower()
    
    if configure_overrides == 'y':
        device_type_overrides = {}
        device_types = ['server', 'workstation']
        
        for device_type in device_types:
            print(f'\n🔹 {device_type.upper()} Overrides')
            print(f'Configure which severities should have different priorities for {device_type}s.')
            print()
            
            device_overrides = {}
            
            for severity in severity_levels:
                override = input(f'  Override {severity} priority for {device_type}? (y/N): ').strip().lower()
                
                if override == 'y':
                    user_input = input(f'    Priority ID for {device_type} {severity}: ').strip()
                    
                    if user_input:
                        try:
                            priority_id = int(user_input)
                            priority = get_halopsa_option_by_id(priorities, priority_id)
                            
                            device_overrides[severity] = {
                                'priority_id': priority_id,
                                'priority_name': priority['name'] if priority else 'Unknown'
                            }
                            print(f'    ✅ {device_type} {severity}: Priority "{device_overrides[severity]["priority_name"]}"')
                        except ValueError:
                            print(f'    ❌ Invalid input, skipping {device_type} {severity} override')
            
            if device_overrides:
                device_type_overrides[device_type] = device_overrides
        
        if device_type_overrides:
            ticket_defaults['device_type_overrides'] = device_type_overrides
            print(f'\n✅ Configured device type overrides')
        else:
            print('\n💡 No device type overrides configured')
    else:
        print('💡 Skipping device type overrides')
    
    wait_for_user()
    
    # =========================================================================
    # STEP 5: REMINDER INTERVALS & ESCALATION NOTE
    # =========================================================================
    display_step_header(5, 6, 'Reminder Intervals & Escalation Note')
    
    print('Configure periodic reminder intervals for active alerts.')
    print('The integration will automatically add reminder notes to tickets')
    print('based on how long the alert has been active.')
    print()
    print('💡 RECOMMENDATION:')
    print('   • INFO: 1440 min (24 hours) - informational, low urgency')
    print('   • WARNING: 120 min (2 hours) - needs attention')
    print('   • ERROR: 30 min (30 minutes) - requires prompt action')
    print('   • CRITICAL: 10 min (10 minutes) - urgent, immediate action')
    print()
    
    reminder_intervals = {}
    severity_levels = ['info', 'warning', 'error', 'critical']
    default_intervals = {
        'info': 1440,
        'warning': 120,
        'error': 30,
        'critical': 10
    }
    
    print('Enter reminder interval in minutes for each severity level:')
    print('-' * 70)
    
    for severity in severity_levels:
        default_val = default_intervals[severity]
        user_input = input(f'  {severity.upper()} reminder interval (default: {default_val} min): ').strip()
        
        if user_input:
            try:
                interval = int(user_input)
                reminder_intervals[severity] = interval
                print(f'    ✅ {severity}: {interval} minutes')
            except ValueError:
                print(f'    ⚠️  Invalid input, using default: {default_val} minutes')
                reminder_intervals[severity] = default_val
        else:
            reminder_intervals[severity] = default_val
            print(f'    ✅ {severity}: {default_val} minutes (default)')
    
    ticket_defaults['reminder_intervals'] = reminder_intervals
    
    print()
    print('Configure escalation note template:')
    print('This message is added when alert severity changes.')
    print('Available placeholders: {severity}, {timestamp}')
    print()
    
    default_template = 'Severity escalated to {severity} at {timestamp}. Priority updated.'
    escalation_input = input(f'  Escalation note template (or press Enter for default): ').strip()
    
    if escalation_input:
        ticket_defaults['escalation_note_template'] = escalation_input
        print(f'    ✅ Custom template configured')
    else:
        ticket_defaults['escalation_note_template'] = default_template
        print(f'    ✅ Using default template')
    
    print()
    print('=' * 70)
    print('✅ STEP 5 COMPLETE: Reminder Intervals Configured')
    print('=' * 70)
    
    return ticket_defaults


def get_default_ticket_templates() -> Dict[str, str]:
    '''
    Get default HTML ticket templates (self-contained, no import needed)
    
    Returns:
        dict: Dictionary with severity keys and template HTML strings
    '''
    # INFO template - light blue theme
    info_template = '''<div style="font-family: 'Segoe UI', Arial, sans-serif; background-color: #f8f9fa; padding: 20px; border-radius: 8px;">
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

    # WARNING template - yellow/orange theme
    warning_template = '''<div style="font-family: 'Segoe UI', Arial, sans-serif; background-color: #fff3cd; padding: 20px; border-radius: 8px;">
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

    # ERROR template - red theme with script output support
    error_template = '''<div style="font-family: 'Segoe UI', Arial, sans-serif; background-color: #f8d7da; padding: 20px; border-radius: 8px;">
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
      .script-output-container {{ background-color: #f8f9fa; border: 1px solid #dee2e6; border-radius: 4px; margin: 10px 0; }}
      .script-output {{ background-color: #1e1e1e; color: #d4d4d4; padding: 15px; margin: 0; overflow-x: auto; font-family: 'Consolas', 'Monaco', 'Courier New', monospace; font-size: 13px; line-height: 1.5; }}
      .line-number {{ color: #858585; margin-right: 15px; user-select: none; }}
      .error-line {{ color: #f48771; font-weight: 500; }}
      .warning-line {{ color: #dcdcaa; }}
      .truncation-notice {{ background-color: #fff3cd; border-top: 1px solid #ffeaa7; padding: 10px; text-align: center; color: #856404; font-size: 12px; }}
    </style>
    {{script_output}}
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

    # CRITICAL template - dark red/black theme
    critical_template = '''<div style="font-family: 'Segoe UI', Arial, sans-serif; background-color: #330000; color: white; padding: 20px; border-radius: 8px;">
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

    return {
        'info': info_template,
        'warning': warning_template,
        'error': error_template,
        'critical': critical_template
    }


def configure_ticket_templates(ticket_defaults: Dict[str, Any]) -> Dict[str, Any]:
    '''
    Step 6: Configure ticket templates for HTML formatting
    
    Args:
        ticket_defaults (dict): Existing ticket defaults
        
    Returns:
        dict: Updated ticket defaults with template configuration
    '''
    # =========================================================================
    # STEP 6: TICKET TEMPLATES
    # =========================================================================
    display_step_header(6, 6, 'Ticket Templates (HTML Formatting)')
    
    print('Configure ticket templates for professional HTML-formatted tickets.')
    print('Templates provide color-coded, structured tickets with device info,')
    print('alert details, and recommended actions.')
    print()
    print('💡 FEATURES:')
    print('   • Severity-based color themes (INFO=blue, WARNING=yellow, ERROR=red, CRITICAL=dark red)')
    print('   • Professional formatting with tables and sections')
    print('   • Device information display')
    print('   • Recommended action items')
    print()
    
    # Ask if user wants to use HTML templates
    use_html_input = input('Enable HTML-formatted tickets? (yes/no, default: yes): ').strip().lower()
    use_html = use_html_input not in ['no', 'n', 'false']
    ticket_defaults['use_html_templates'] = use_html
    
    if use_html:
        print('    ✅ HTML templates enabled')
    else:
        print('    ✅ HTML templates disabled (using plain text)')
        print()
        print('=' * 70)
        print('✅ STEP 6 COMPLETE: Template Configuration')
        print('=' * 70)
        return ticket_defaults
    
    print()
    print('Template Options:')
    print('  1. Use default templates (recommended)')
    print('  2. Customize templates (advanced)')
    print()
    
    template_choice = input('Select option (1 or 2, default: 1): ').strip()
    
    if template_choice == '2':
        print()
        print('⚠️  ADVANCED: Custom Template Configuration')
        print('Templates use HTML with {placeholder} markers for dynamic data.')
        print()
        print('Available placeholders:')
        print('  {alert_type}, {alert_message}, {severity}, {timestamp}')
        print('  {device_name}, {client_name}, {site_name}')
        print('  {operating_system}, {public_ip}, {agent_id}')
        print()
        
        customize_input = input('Customize templates now? (yes/no): ').strip().lower()
        
        if customize_input in ['yes', 'y', 'true']:
            # Load default templates as starting point
            default_templates = get_default_ticket_templates()
            
            custom_templates = {}
            severity_levels = ['info', 'warning', 'error', 'critical']
            
            for severity in severity_levels:
                print()
                print(f'--- {severity.upper()} Template ---')
                print(f'Default template length: {len(default_templates[severity])} characters')
                print()
                print('Options:')
                print('  1. Keep default template')
                print('  2. Enter custom HTML (paste and press Enter)')
                print()
                
                choice = input(f'  Option for {severity} (1 or 2, default: 1): ').strip()
                
                if choice == '2':
                    print(f'  Enter custom HTML for {severity} (press Enter twice when done):')
                    lines = []
                    while True:
                        line = input()
                        if not line and lines and not lines[-1]:
                            break
                        lines.append(line)
                    
                    custom_html = '\n'.join(lines[:-1])  # Remove last empty line
                    if custom_html.strip():
                        custom_templates[severity] = custom_html
                        print(f'    ✅ Custom template set for {severity}')
                    else:
                        custom_templates[severity] = default_templates[severity]
                        print(f'    ✅ Using default template for {severity}')
                else:
                    custom_templates[severity] = default_templates[severity]
                    print(f'    ✅ Using default template for {severity}')
            
            ticket_defaults['templates'] = custom_templates
            print()
            print('✅ Custom templates configured')
        else:
            # Use defaults
            ticket_defaults['templates'] = get_default_ticket_templates()
            print('    ✅ Using default templates')
    else:
        # Use default templates
        print('    ✅ Using default templates')
        print()
        print('Loading default templates...')
        
        # Get default templates from local function
        ticket_defaults['templates'] = get_default_ticket_templates()
        
        print(f'    • INFO template: {len(ticket_defaults["templates"]["info"])} characters')
        print(f'    • WARNING template: {len(ticket_defaults["templates"]["warning"])} characters')
        print(f'    • ERROR template: {len(ticket_defaults["templates"]["error"])} characters')
        print(f'    • CRITICAL template: {len(ticket_defaults["templates"]["critical"])} characters')
        print('    ✅ All templates loaded')
    
    print()
    print('=' * 70)
    print('✅ STEP 6 COMPLETE: Ticket Templates Configured')
    print('=' * 70)
    
    return ticket_defaults


def encrypt_credentials(halopsa_config: Dict[str, str], 
                       tactical_config: Dict[str, str],
                       json_encryption_key: str,
                       ticket_defaults: Optional[Dict[str, Any]] = None) -> str:
    '''
    Encrypt all credentials into a single JSON structure
    
    Args:
        halopsa_config (dict): HaloPSA configuration
        tactical_config (dict): Tactical RMM configuration
        json_encryption_key (str): Encryption key for the JSON blob
        ticket_defaults (dict, optional): Ticket default settings
        
    Returns:
        str: Encrypted JSON string containing all credentials
    '''
    print('🔐 Step 5: Encrypting Credentials')
    print('-' * 70)
    
    # Build complete credentials structure
    credentials_structure = {
        'version': CONFIG_VERSION,
        'created': datetime.now().isoformat(),
        'credentials': {
            'halopsa_client_id': halopsa_config['halopsa_client_id'],
            'halopsa_client_secret': halopsa_config['halopsa_client_secret'],
            'halopsa_auth_server': halopsa_config['halopsa_auth_server'],
            'halopsa_api_server': halopsa_config['halopsa_api_server'],
            'tactical_api_key': tactical_config['tactical_api_key'],
            'tactical_api_url': tactical_config['tactical_api_url']
        }
    }
    
    # Add ticket defaults if provided
    if ticket_defaults:
        credentials_structure['ticket_defaults'] = ticket_defaults
        print('  Including ticket defaults in configuration...')
    
    # Convert to JSON string
    json_string = json.dumps(credentials_structure, indent=2)
    
    # Encrypt the entire JSON string
    print('  Encrypting all credentials as single JSON structure...')
    encrypted_json = SecurityManager.encrypt_credential(json_string, json_encryption_key)
    
    print('✅ All credentials encrypted successfully')
    print(f'   Encrypted blob size: {len(encrypted_json)} characters')
    print()
    
    return encrypted_json


def decrypt_credentials(encrypted_credentials_json: str,
                       json_encryption_key: str) -> Dict[str, Any]:
    '''
    Decrypt JSON credentials blob back to dictionary
    
    Args:
        encrypted_credentials_json (str): Encrypted JSON string
        json_encryption_key (str): Encryption key
        
    Returns:
        dict: Decrypted credentials structure with version, created, and credentials
        
    Raises:
        ValueError: If decryption fails or JSON is invalid
    '''
    try:
        # Decrypt the JSON string (using simple wrapper since config doesn't need migration)
        decrypted_json = SecurityManager.decrypt_credential_simple(
            encrypted_credentials_json,
            json_encryption_key
        )
        
        # Parse JSON
        credentials_structure = json.loads(decrypted_json)
        
        # Validate structure
        if 'version' not in credentials_structure or 'credentials' not in credentials_structure:
            raise ValueError('Invalid credentials structure - missing version or credentials')
        
        return credentials_structure
        
    except Exception as e:
        raise ValueError(f'Failed to decrypt credentials: {e}')


def save_configuration_locally(json_encryption_key: str, 
                               encrypted_credentials_json: str,
                               output_file: str = 'halopsa-config.json') -> None:
    '''
    Save configuration to local file for backup
    
    Args:
        json_encryption_key (str): Encryption key
        encrypted_credentials_json (str): Encrypted JSON string
        output_file (str): Output filename
    '''
    config = {
        'created': datetime.now().isoformat(),
        'version': '2.1.2',
        'encryption_key': json_encryption_key,
        'encrypted_credentials': encrypted_credentials_json,
        'notes': 'KEEP THIS FILE SECURE! Contains encryption key for disaster recovery.'
    }
    
    output_path = Path(output_file)
    with open(output_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f'💾 Configuration saved to: {output_path.absolute()}')
    print('   ⚠️  Keep this file secure - it contains your encryption key!')


def upload_keys_to_tactical(json_encryption_key: str, 
                            encrypted_credentials_json: str,
                            tactical_api: TacticalRMMAPI) -> bool:
    '''
    Upload configuration to Tactical RMM Global Key Store
    
    Args:
        json_encryption_key (str): Encryption key
        encrypted_credentials_json (str): Encrypted JSON string
        tactical_api (TacticalRMMAPI): Initialized Tactical RMM API client
        
    Returns:
        bool: True if upload successful
    '''
    print('☁️  Step 6: Uploading Configuration to Tactical RMM')
    print('-' * 70)
    print('Uploading encrypted configuration to Tactical RMM server...')
    print()
    
    success_count = 0
    fail_count = 0
    
    # Upload encryption key
    result1 = tactical_api.create_or_update_global_key(
        key_name='json_encryption_key',
        key_value=json_encryption_key,
        description='HaloPSA Integration v2.1.1 - JSON Encryption Key'
    )
    if result1:
        success_count += 1
    else:
        fail_count += 1
    
    # Upload previous encryption key (for lazy migration support)
    # Initialize it same as current key for new installations
    print('  Creating json_encryption_key_prev (lazy migration support)...')
    result_prev = tactical_api.create_or_update_global_key(
        key_name='json_encryption_key_prev',
        key_value=json_encryption_key,
        description='HaloPSA Integration v2.1.1 - Previous Encryption Key (Lazy Migration)'
    )
    if result_prev:
        success_count += 1
        print('  ✅ Previous key initialized (enables future key rotation)')
    else:
        fail_count += 1
        print('  ⚠️  Previous key creation failed (non-critical)')
    
    # Upload encrypted credentials JSON
    result2 = tactical_api.create_or_update_global_key(
        key_name='halopsa_config_json',
        key_value=encrypted_credentials_json,
        description='HaloPSA Integration v2.1.1 - Encrypted Configuration (JSON)'
    )
    if result2:
        success_count += 1
    else:
        fail_count += 1
    
    print()
    print(f'📊 Upload Summary: {success_count} succeeded, {fail_count} failed')
    
    if fail_count == 0:
        print('✅ All configuration uploaded successfully!')
        print('   • json_encryption_key: Current encryption key')
        print('   • json_encryption_key_prev: Fallback key (lazy migration)')
        print('   • halopsa_config_json: Encrypted JSON with all credentials')
        return True
    elif success_count >= 2:  # Critical keys (current + config) uploaded
        print('⚠️  Core keys uploaded, but previous key failed (non-critical)')
        print('   You can add it later with: python configure-halopsa-integration.py upgrade-config')
        return True
    else:
        print('❌ Critical uploads failed - check API credentials and permissions')
        return False


def upload_templates_to_tactical(tactical_rmm_url: str, 
                                 tactical_api_key: str,
                                 templates: Dict[str, str] = None) -> bool:
    '''
    Upload HTML ticket templates to Tactical RMM global keystore
    
    Args:
        tactical_rmm_url (str): Tactical RMM API URL
        tactical_api_key (str): Tactical RMM API key
        templates (dict): Optional custom templates, uses defaults if None
        
    Returns:
        bool: True if upload successful
    '''
    print('\n📤 Uploading ticket templates to Tactical RMM...')
    
    # Use provided templates or get defaults
    if templates is None:
        templates = get_default_ticket_templates()
    
    # Upload each template
    success_count = 0
    fail_count = 0
    
    for severity, template_html in templates.items():
        key_name = f'halopsa_template_{severity}'
        print(f'   Uploading {severity} template ({len(template_html)} chars)...', end=' ')
        
        try:
            response = requests.post(
                f'{tactical_rmm_url}/core/keystore/',
                headers={'X-API-KEY': tactical_api_key},
                json={
                    'name': key_name,
                    'value': template_html,
                    'description': f'HaloPSA Integration v2.2 - {severity.upper()} ticket template'
                },
                timeout=15
            )
            
            if response.status_code in [200, 201]:
                print('✅')
                success_count += 1
            elif response.status_code == 400 and 'already exists' in response.text.lower():
                # Key exists, try to update it
                print('🔄 (updating existing)...', end=' ')
                # Get the key ID first
                get_response = requests.get(
                    f'{tactical_rmm_url}/core/keystore/',
                    headers={'X-API-KEY': tactical_api_key},
                    timeout=15
                )
                
                if get_response.status_code == 200:
                    keys = get_response.json()
                    key_id = next((k['id'] for k in keys if k['name'] == key_name), None)
                    
                    if key_id:
                        update_response = requests.put(
                            f'{tactical_rmm_url}/core/keystore/{key_id}/',
                            headers={'X-API-KEY': tactical_api_key},
                            json={'value': template_html},
                            timeout=15
                        )
                        
                        if update_response.status_code == 200:
                            print('✅')
                            success_count += 1
                        else:
                            print(f'❌ Update failed: {update_response.status_code}')
                            fail_count += 1
                    else:
                        print('❌ Could not find existing key')
                        fail_count += 1
                else:
                    print('❌ Could not retrieve keys')
                    fail_count += 1
            else:
                print(f'❌ {response.status_code}')
                fail_count += 1
                
        except Exception as e:
            print(f'❌ {str(e)}')
            fail_count += 1
    
    print(f'📊 Upload Summary: {success_count} succeeded, {fail_count} failed')
    
    if fail_count == 0:
        print('✅ All templates uploaded successfully!')
        print('   Templates are now managed in Tactical RMM global keystore')
        print('   You can update them anytime with: python configure-halopsa-integration.py update-templates')
        return True
    elif success_count > 0:
        print('⚠️  Some templates uploaded, missing templates will use hardcoded defaults')
        return True
    else:
        print('❌ Template upload failed - templates will use hardcoded defaults')
        return False


def display_manual_setup_instructions(json_encryption_key: str, 
                                     encrypted_credentials_json: str) -> None:
    '''
    Display manual setup instructions for global keys
    
    Args:
        json_encryption_key (str): Encryption key
        encrypted_credentials_json (str): Encrypted JSON credentials
    '''
    print('\n' + '=' * 70)
    print('📋 MANUAL SETUP INSTRUCTIONS (if auto-upload failed)')
    print('=' * 70)
    print('\nCreate these Global Keys in Tactical RMM manually:')
    print('(Settings > Global Settings > Global Key Store)\n')
    
    print(f'Key Name: json_encryption_key')
    print(f'Value:    {json_encryption_key}')
    print(f'Desc:     HaloPSA Integration v2.1 - JSON Encryption Key')
    print()
    
    print(f'Key Name: halopsa_config_json')
    if len(encrypted_credentials_json) > 60:
        print(f'Value:    {encrypted_credentials_json[:60]}...')
        print(f'          (Full value in halopsa-config.json)')
    else:
        print(f'Value:    {encrypted_credentials_json}')
    print(f'Desc:     HaloPSA Integration v2.1 - Encrypted Configuration (JSON)')
    print()


def display_script_arguments() -> None:
    '''Display the script arguments to use in Tactical RMM'''
    print('\n' + '=' * 70)
    print('🎯 TACTICAL RMM SCRIPT ARGUMENTS')
    print('=' * 70)
    print('\nUse these arguments in your Tactical RMM Alert Template:')
    print()
    print('  agent_id={{agent.agent_id}}')
    print('  json_key={{global.json_encryption_key}}')
    print('  config_json={{global.halopsa_config_json}}')
    print()
    print('Optional arguments:')
    print('  alert_type={{alert.alert_type}}')
    print('  alert_message={{alert.message}}')
    print('  severity={{alert.severity}}')
    print('  debug=true')
    print('  action=close')
    print()


def run_setup_wizard():
    '''Run the complete setup wizard'''
    print_banner()
    
    # Step 0: Pre-check if keys already exist (to detect first-time setup)
    print('🔍 Pre-Flight Check: Checking existing configuration')
    print('-' * 70)
    
    # We need Tactical credentials first to check
    print('  Loading Tactical RMM credentials to check existing setup...')
    
    # Check if configuration has been edited
    if TACTICAL_API_KEY == 'your-tactical-rmm-api-key-here':
        print('❌ ERROR: Please edit the CONFIGURATION section at the top of this script!')
        print('   Update TACTICAL_API_URL and TACTICAL_API_KEY')
        print('   Then run this command again.')
        sys.exit(1)
    
    # Quick connection test
    pre_check_api = TacticalRMMAPI(TACTICAL_API_URL, TACTICAL_API_KEY)
    if not pre_check_api.validate_connection():
        print('⚠️  Could not connect to Tactical RMM for pre-check')
        print('   Continuing with setup...\n')
        is_first_time_setup = True  # Assume first time if we can't check
    else:
        # Check if keys already exist
        print('  Checking if HaloPSA integration keys exist...')
        json_key_exists, _ = pre_check_api.check_global_key_exists('json_encryption_key')
        config_key_exists, _ = pre_check_api.check_global_key_exists('halopsa_config_json')
        
        if json_key_exists and config_key_exists:
            print('  ✅ Found existing HaloPSA integration keys')
            print('  ℹ️  This appears to be a re-configuration (keys already exist)')
            is_first_time_setup = False
            
            # Check existing config version
            print('  Checking existing configuration version...')
            keys = pre_check_api.get_global_keys()
            if keys:
                encryption_key = next((k.get('value') for k in keys if k.get('name') == 'json_encryption_key'), None)
                config_json = next((k.get('value') for k in keys if k.get('name') == 'halopsa_config_json'), None)
                
                if encryption_key and config_json:
                    try:
                        decrypted_json = SecurityManager.decrypt_credential_simple(config_json, encryption_key)
                        existing_config = json.loads(decrypted_json)
                        existing_version = existing_config.get('version', 'unknown')
                        
                        print(f'  Current Config Version: {existing_version}')
                        print(f'  Setup Wizard Version: {CONFIG_VERSION}')
                        
                        if existing_version != CONFIG_VERSION:
                            print()
                            print('  ⚠️  VERSION MISMATCH DETECTED')
                            print(f'     Your config is v{existing_version}, this wizard creates v{CONFIG_VERSION}')
                            print()
                            print('  Options:')
                            print('    1. Continue setup (will upgrade to v{})'.format(CONFIG_VERSION))
                            print('    2. Run: python check_and_upgrade_config.py (non-interactive upgrade)')
                            print('    3. Cancel and keep existing config')
                            print()
                            
                            response = input('  Continue with setup? (yes/no): ').strip().lower()
                            if response != 'yes':
                                print()
                                print('  Setup cancelled. Your existing configuration is unchanged.')
                                sys.exit(0)
                        else:
                            print('  ✅ Config version matches wizard version')
                    except Exception as e:
                        print(f'  ⚠️  Could not check config version: {e}')
        else:
            print('  ⚠️  No existing keys found')
            print('  ℹ️  This appears to be a FIRST-TIME setup')
            is_first_time_setup = True
    
    print()
    
    # Step 1: Generate or retrieve encryption key (preserve existing key if found)
    json_encryption_key = generate_keys(tactical_api=pre_check_api, force_new=False)
    
    # Step 2: Collect HaloPSA credentials
    halopsa_config = collect_halopsa_credentials()
    
    # Step 3: Collect Tactical RMM credentials
    tactical_config = collect_tactical_credentials()
    
    # Step 4: Collect ticket defaults with HaloPSA API lookup
    print('🔌 Connecting to HaloPSA to fetch ticket configuration options...')
    halopsa_api = HaloPSAAPI(
        client_id=halopsa_config['halopsa_client_id'],
        client_secret=halopsa_config['halopsa_client_secret'],
        auth_server=halopsa_config['halopsa_auth_server'],
        api_server=halopsa_config['halopsa_api_server']
    )
    
    if halopsa_api.authenticate():
        print('✅ Connected to HaloPSA successfully')
        print()
        ticket_defaults = collect_ticket_defaults(halopsa_api)
        
        # Step 6: Configure ticket templates (v2.2.0)
        print()
        ticket_defaults = configure_ticket_templates(ticket_defaults)
    else:
        print('⚠️  Could not connect to HaloPSA API')
        print('   Skipping ticket defaults configuration.')
        print('   You can configure this later by re-running setup.')
        print()
        ticket_defaults = None
    
    # Step 7: Encrypt credentials (returns encrypted JSON string)
    print()
    encrypted_credentials_json = encrypt_credentials(
        halopsa_config, 
        tactical_config, 
        json_encryption_key,
        ticket_defaults
    )
    
    # Step 8: Save configuration locally
    print()
    print('💾 Step 7: Saving Configuration')
    print('-' * 70)
    save_configuration_locally(json_encryption_key, encrypted_credentials_json)
    print()
    
    # Step 9: Upload keys to Tactical RMM
    tactical_api = TacticalRMMAPI(
        tactical_config['tactical_api_url'],
        tactical_config['tactical_api_key']
    )
    
    upload_success = upload_keys_to_tactical(json_encryption_key, encrypted_credentials_json, tactical_api)
    print()
    
    # Step 8: Display manual instructions if needed
    if not upload_success:
        display_manual_setup_instructions(json_encryption_key, encrypted_credentials_json)
    
    # Step 9: Display script arguments
    display_script_arguments()
    
    # Final summary
    print('=' * 70)
    print('✅ CONFIGURATION COMPLETE!')
    print('=' * 70)
    
    if upload_success:
        print('\n🎉 SUCCESS! All keys uploaded to Tactical RMM automatically!')
        print('\n🎯 Next Steps:')
        print('   1. ✅ Global keys are configured in Tactical RMM')
        print('   2. ⚠️  Create custom fields in Tactical RMM (required!)')
        print('   3. Optional: Clear credentials from this script (top of file)')
        print('   4. Deploy tactical-halopsa-tickets-integration.py v2.1')
        print('   5. Update your alert template with the script arguments')
        print('   6. Test with a single agent first')
    else:
        print('\n⚠️  PARTIAL SUCCESS - Manual steps required')
        print('\n🎯 Next Steps:')
        print('   1. Create the global keys shown above in Tactical RMM manually')
        print('   2. ⚠️  Create custom fields in Tactical RMM (required!)')
        print('   3. Optional: Clear credentials from this script (top of file)')
        print('   4. Deploy tactical-halopsa-tickets-integration.py v2.1')
        print('   5. Update your alert template with the script arguments')
        print('   6. Test with a single agent first')
    
    print('\n💾 Backup:')
    print('   • halopsa-config.json contains your encryption keys')
    print('   • Store this file securely (password manager, encrypted drive)')
    print('   • You\'ll need it for key rotation and disaster recovery')
    print('\n🔒 Security:')
    print('   • You can now safely delete credentials from this script')
    print('   • All sensitive data is encrypted in Tactical RMM keystore')
    print('   • Never commit halopsa-config.json to git')
    print('\n⚠️  SECURITY REMINDER:')
    print('   • Rotate keys quarterly for production environments')
    print('   • Use key rotation utility: python configure-halopsa-integration.py rotate-keys')
    
    # Prompt to create custom fields
    print()
    print('=' * 70)
    print('📝 CUSTOM FIELDS SETUP')
    print('=' * 70)
    print('\nThe integration requires 4 custom fields in Tactical RMM:')
    print('  • halopsa_client_id (Client level) - HaloPSA Client ID')
    print('  • halopsa_site_id (Site level) - HaloPSA Site ID')
    print('  • halopsa_ticket_id (Agent level) - Current ticket ID')
    print('  • halopsa_agent_data (Agent level) - Encrypted ticket metadata')
    print()
    
    # Auto-create on first-time setup, prompt on re-configuration
    if is_first_time_setup:
        print('🎯 FIRST-TIME SETUP DETECTED')
        print('   Automatically creating custom fields...')
        create_fields = 'y'
    else:
        print('ℹ️  RE-CONFIGURATION DETECTED')
        print('   Custom fields may already exist from previous setup.')
        create_fields = input('Would you like to create/verify custom fields now? (y/n): ').strip().lower()
    
    if create_fields == 'y':
        if not is_first_time_setup:
            print('\n🚀 Creating/verifying custom fields...\n')
        else:
            print('\n🚀 Setting up custom fields...\n')
        print('=' * 70)
        print()
        
        # Use the tactical_api we already have
        print('🔍 Checking existing custom fields...')
        existing_fields = tactical_api.get_custom_fields()
        
        if existing_fields is None:
            print('❌ Failed to retrieve custom fields')
            print('   You can create them later with: python configure-halopsa-integration.py setup-fields')
        else:
            # Build map of existing fields
            existing_map = {f['name']: f for f in existing_fields}
            print(f'Found {len(existing_fields)} existing custom fields\n')
            
            # Define required fields
            required_fields = [
                {'name': 'halopsa_client_id', 'type': 'number', 'model': 'client', 'hide_in_ui': False, 'hide_in_summary': False},
                {'name': 'halopsa_site_id', 'type': 'number', 'model': 'site', 'hide_in_ui': False, 'hide_in_summary': False},
                {'name': 'halopsa_ticket_id', 'type': 'number', 'model': 'agent', 'hide_in_ui': False, 'hide_in_summary': False},
                {'name': 'halopsa_agent_data', 'type': 'text', 'model': 'agent', 'hide_in_ui': True, 'hide_in_summary': True},
            ]
            
            field_ids = {}
            created_count = 0
            existing_count = 0
            
            print('📋 Processing custom fields...\n')
            
            for field_spec in required_fields:
                field_name = field_spec['name']
                
                if field_name in existing_map:
                    field_id = existing_map[field_name]['id']
                    field_ids[field_name] = field_id
                    print(f'✅ Field exists: {field_name} (ID: {field_id}, Model: {field_spec["model"]})')
                    existing_count += 1
                else:
                    field_id = tactical_api.create_custom_field(
                        name=field_name,
                        field_type=field_spec['type'],
                        model=field_spec['model'],
                        hide_in_ui=field_spec.get('hide_in_ui', False),
                        hide_in_summary=field_spec.get('hide_in_summary', False)
                    )
                    
                    if field_id:
                        field_ids[field_name] = field_id
                        created_count += 1
                    else:
                        print(f'❌ Failed to create field: {field_name}')
            
            print(f'\n📊 Summary: {existing_count} existing, {created_count} created\n')
            
            # Store field IDs as global keys
            if field_ids:
                print('💾 Storing custom field IDs as global keys...\n')
                
                # Use shorter key names to fit within 25 character limit
                key_mapping = {
                    'halopsa_client_id': 'cf_client_id',
                    'halopsa_site_id': 'cf_site_id',
                    'halopsa_ticket_id': 'cf_ticket_id',
                    'halopsa_agent_data': 'cf_agent_data'
                }
                
                for field_name, field_id in field_ids.items():
                    key_name = key_mapping.get(field_name, f'cf_{field_name}')
                    tactical_api.create_or_update_global_key(
                        key_name=key_name,
                        key_value=str(field_id),
                        description=f'Custom field ID for {field_name}'
                    )
                
                print('✅ Custom field setup complete!')
                print('\n📝 Field ID Mappings (stored as global keys):')
                for field_name, field_id in field_ids.items():
                    key_name = key_mapping.get(field_name, f'cf_{field_name}')
                    print(f'   {key_name} = {field_id} ({field_name})')
                
                print('\n📝 Manual Configuration Required:')
                print('   1. Go to Tactical RMM > Settings > Clients')
                print('   2. For each client, set "halopsa_client_id" to the HaloPSA Client ID')
                print('   3. Go to Tactical RMM > Settings > Sites')
                print('   4. For each site, set "halopsa_site_id" to the HaloPSA Site ID')
                print('   5. Agent fields (halopsa_ticket_id, halopsa_agent_data) will be')
                print('      automatically populated by the integration script')
    else:
        print('\n⚠️  Skipping custom field creation')
        print('   You can create them later with: python configure-halopsa-integration.py setup-fields')
    
    print()


# =============================================================================
# KEY MANAGEMENT COMMANDS
# =============================================================================

def list_global_keys():
    '''List all global keys in Tactical RMM keystore'''
    print('📋 Global Keys in Tactical RMM Keystore')
    print('=' * 70)
    
    tactical_url = input('\nTactical RMM API URL: ').strip()
    tactical_key = getpass.getpass('Tactical RMM API Key (for authentication): ').strip()
    
    tactical_api = TacticalRMMAPI(tactical_url, tactical_key)
    
    print('\n🔍 Fetching global keys from keystore...')
    
    try:
        keys = tactical_api.get_global_keys()
        
        if keys:
            print(f'\n✅ Found {len(keys)} global keys:\n')
            
            # Look for v2.1.0 HaloPSA integration keys
            v21_keys = {
                'json_encryption_key': None,
                'halopsa_config_json': None
            }
            
            # Look for old v2.0 HaloPSA integration keys
            v20_keys = {
                'api_master_key': None,
                'halopsa_client_id_enc': None,
                'halopsa_client_secret_enc': None,
                'tactical_api_key_enc': None,
                'halopsa_auth_server': None,
                'halopsa_api_server': None,
                'tactical_api_url': None
            }
            
            # Categorize keys
            for key in keys:
                name = key.get('name', '')
                if name in v21_keys:
                    v21_keys[name] = key
                elif name in v20_keys:
                    v20_keys[name] = key
            
            # Show v2.1.0 keys
            v21_found = [k for k in v21_keys.values() if k]
            if v21_found:
                print('🔧 HaloPSA Integration v2.1.0 Keys:')
                for key_name, key in v21_keys.items():
                    if key:
                        value = key.get('value', '')
                        key_id = key.get('id', 'N/A')
                        if len(value) > 60:
                            display = f'{value[:60]}... ({len(value)} chars)'
                        else:
                            display = value
                        print(f'   ✅ [{key_id}] {key_name}')
                        print(f'      {display}')
                    else:
                        print(f'   ❌ {key_name}: Not found')
                print()
            
            # Show v2.0 keys if they exist
            v20_found = [k for k in v20_keys.values() if k]
            if v20_found:
                print('⚠️  HaloPSA Integration v2.0 Keys (Old Format):')
                for key_name, key in v20_keys.items():
                    if key:
                        value = key.get('value', '')
                        key_id = key.get('id', 'N/A')
                        display = f'{value[:40]}...' if len(value) > 40 else value
                        print(f'   • [{key_id}] {key_name}: {display}')
                print('   💡 Consider upgrading to v2.1.0 format')
                print('      Run: python configure-halopsa-integration.py setup')
                print()
            
            # Show all keys
            print('📝 All Global Keys:')
            for key in keys:
                name = key.get('name', 'N/A')
                key_id = key.get('id', 'N/A')
                value = key.get('value', '')
                value_preview = f'{value[:30]}...' if len(value) > 30 else value
                print(f'   [{key_id}] {name}: {value_preview}')
        else:
            print('\n⚠️  No global keys found')
            print('   Run: python configure-halopsa-integration.py setup')
            
    except Exception as e:
        print(f'❌ Error: {e}')
    
    print()


def sync_keys():
    '''Sync keys from local config to Tactical RMM'''
    print('🔄 Sync Keys to Tactical RMM')
    print('=' * 70)
    
    config_file = input('\nConfig file path (default: halopsa-config.json): ').strip()
    if not config_file:
        config_file = 'halopsa-config.json'
    
    # Load config
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        print(f'❌ Configuration file not found: {config_file}')
        return
    except Exception as e:
        print(f'❌ Error loading configuration: {e}')
        return
    
    # Check config version
    config_version = config.get('version', '1.0')
    print(f'\n📋 Config version: {config_version}')
    
    # Handle v2.1.0 format (single JSON)
    if config_version == '2.1.0':
        json_encryption_key = config.get('encryption_key')
        encrypted_credentials_json = config.get('encrypted_credentials')
        
        if not json_encryption_key or not encrypted_credentials_json:
            print('❌ Invalid v2.1.0 config format - missing encryption_key or encrypted_credentials')
            return
        
        # Try to extract Tactical URL from encrypted config (we need to decrypt)
        print('\n⚠️  Note: Need to decrypt config to get Tactical RMM URL')
        tactical_url = input('Tactical RMM API URL: ').strip()
        tactical_key = getpass.getpass('Tactical RMM API Key (for authentication): ').strip()
        
        # Initialize API
        tactical_api = TacticalRMMAPI(tactical_url, tactical_key)
        
        if not tactical_api.validate_connection():
            print('❌ Cannot connect to Tactical RMM - check credentials')
            return
        
        # Upload keys
        print('\n📤 Uploading v2.1.0 configuration...')
        upload_keys_to_tactical(json_encryption_key, encrypted_credentials_json, tactical_api)
        
    else:
        # Handle old format (v2.0 or earlier)
        print('⚠️  Old configuration format detected')
        print('   Consider running: python configure-halopsa-integration.py migrate')
        print('   to upgrade to v2.1.0 format')
        
        tactical_url = config.get('credentials', {}).get('tactical_api_url')
        
        if tactical_url:
            print(f'\nTactical URL from config: {tactical_url}')
            use_config = input('Use this URL? (yes/no): ').strip().lower()
            if use_config != 'yes':
                tactical_url = input('Tactical RMM API URL: ').strip()
        else:
            tactical_url = input('Tactical RMM API URL: ').strip()
        
        tactical_key = getpass.getpass('Tactical RMM API Key (for authentication): ').strip()
        
        # Initialize API
        tactical_api = TacticalRMMAPI(tactical_url, tactical_key)
        
        if not tactical_api.validate_connection():
            print('❌ Cannot connect to Tactical RMM - check credentials')
            return
        
        # Old format - would need to convert
        print('❌ Old format sync not supported in v2.1.0')
        print('   Please run: python configure-halopsa-integration.py setup')
        print('   to create a new v2.1.0 configuration')


def delete_keys():
    '''Delete HaloPSA integration keys from Tactical RMM'''
    print('🗑️  Delete HaloPSA Integration Keys')
    print('=' * 70)
    print('\n⚠️  WARNING: This will delete HaloPSA integration keys from Tactical RMM!')
    print('   Make sure you have a backup in halopsa-config.json\n')
    
    confirm = input('Type \'DELETE\' to confirm: ').strip()
    if confirm != 'DELETE':
        print('❌ Cancelled')
        return
    
    tactical_url = input('\nTactical RMM API URL: ').strip()
    tactical_key = getpass.getpass('Tactical RMM API Key (for authentication): ').strip()
    
    tactical_api = TacticalRMMAPI(tactical_url, tactical_key)
    
    # v2.1.0 keys (new format)
    key_names = [
        'json_encryption_key',
        'halopsa_config_json'
    ]
    
    # Also try old v2.0 keys in case they exist
    old_key_names = [
        'api_master_key',
        'halopsa_client_id_enc',
        'halopsa_client_secret_enc',
        'halopsa_auth_server',
        'halopsa_api_server',
        'tactical_api_key_enc',
        'tactical_api_url'
    ]
    
    print('\n🗑️  Deleting v2.1.0 keys...')
    success_count = 0
    
    for key_name in key_names:
        if tactical_api.delete_global_key(key_name):
            success_count += 1
    
    print(f'✅ Deleted {success_count}/{len(key_names)} v2.1.0 keys')
    
    # Check for old keys
    print('\n🔍 Checking for old v2.0 keys...')
    old_exists = False
    for key_name in old_key_names:
        exists, _ = tactical_api.check_global_key_exists(key_name)
        if exists:
            old_exists = True
            break
    
    if old_exists:
        delete_old = input('\n⚠️  Found old v2.0 keys. Delete them too? (yes/no): ').strip().lower()
        if delete_old == 'yes':
            old_success = 0
            for key_name in old_key_names:
                if tactical_api.delete_global_key(key_name):
                    old_success += 1
            print(f'✅ Deleted {old_success}/{len(old_key_names)} old v2.0 keys')
    
    print()


def check_key():
    '''Check if a global key exists in Tactical RMM'''
    print('🔍 Check Global Key')
    print('=' * 70)
    print('\nThis will check if a specific global key exists in Tactical RMM.')
    print()
    
    tactical_url = input('Tactical RMM API URL: ').strip()
    tactical_key = getpass.getpass('Tactical RMM API Key (for authentication): ').strip()
    key_name = input('Global key name to check (e.g., json_encryption_key): ').strip()
    
    if not key_name:
        print('❌ Key name is required')
        return
    
    tactical_api = TacticalRMMAPI(tactical_url, tactical_key)
    
    if not tactical_api.validate_connection():
        print('❌ Cannot connect to Tactical RMM - check credentials')
        return
    
    print(f'\n🔍 Checking for key: {key_name}')
    exists, key_data = tactical_api.check_global_key_exists(key_name)
    
    if exists and key_data:
        print(f'\n✅ Key EXISTS in Tactical RMM')
        print(f'   Name: {key_data.get("name")}')
        print(f'   ID: {key_data.get("id")}')
        
        # Show value preview (first 50 chars only for security)
        value = key_data.get('value', '')
        if len(value) > 50:
            value_preview = value[:50] + '...'
        else:
            value_preview = value
        print(f'   Value preview: {value_preview}')
        print(f'   Value length: {len(value)} characters')
    else:
        print(f'\n❌ Key NOT FOUND: {key_name}')
        print(f'   This key does not exist in the global keystore.')
    
    print()


def update_key():
    '''Update an existing global key value in Tactical RMM'''
    print('✏️  Update Global Key')
    print('=' * 70)
    print('\nThis will update an existing global key in Tactical RMM.')
    print('⚠️  The key must already exist - use \'setup\' to create new keys.')
    print()
    
    tactical_url = input('Tactical RMM API URL: ').strip()
    tactical_key = getpass.getpass('Tactical RMM API Key (for authentication): ').strip()
    key_name = input('Global key name to update (e.g., halopsa_api_server): ').strip()
    
    if not key_name:
        print('❌ Key name is required')
        return
    
    tactical_api = TacticalRMMAPI(tactical_url, tactical_key)
    
    if not tactical_api.validate_connection():
        print('❌ Cannot connect to Tactical RMM - check credentials')
        return
    
    # Check if key exists first
    print(f'\n🔍 Checking if key exists: {key_name}')
    exists, key_data = tactical_api.check_global_key_exists(key_name)
    
    if not exists:
        print(f'\n❌ Key NOT FOUND: {key_name}')
        print(f'   Cannot update a key that doesn\'t exist.')
        print(f'   Use the \'setup\' command to create new keys.')
        return
    
    # Show current value
    current_value = key_data.get('value', '')
    if len(current_value) > 50:
        value_preview = current_value[:50] + '...'
    else:
        value_preview = current_value
    
    print(f'\n✅ Key found: {key_name}')
    print(f'   Current value preview: {value_preview}')
    print(f'   Current value length: {len(current_value)} characters')
    
    # Get new value
    print(f'\n📝 Enter new value:')
    print(f'   (Leave blank and press Enter to cancel)')
    
    # For sensitive values, use getpass
    if any(sensitive in key_name.lower() for sensitive in ['key', 'secret', 'password', 'token', 'enc']):
        new_value = getpass.getpass('New value (hidden): ').strip()
    else:
        new_value = input('New value: ').strip()
    
    if not new_value:
        print('❌ Cancelled - no value provided')
        return
    
    # Confirm update
    print(f'\n⚠️  Ready to update key: {key_name}')
    print(f'   New value length: {len(new_value)} characters')
    confirm = input('   Type \'UPDATE\' to confirm: ').strip()
    
    if confirm != 'UPDATE':
        print('❌ Cancelled')
        return
    
    # Perform update
    print(f'\n✏️  Updating key...')
    success = tactical_api.update_global_key(key_name, new_value)
    
    if success:
        print(f'\n✅ Successfully updated: {key_name}')
        print(f'   The global key has been updated in Tactical RMM.')
    else:
        print(f'\n❌ Failed to update: {key_name}')
        print(f'   Check the error messages above.')
    
    print()


def verify_custom_fields():
    '''Verify custom fields exist and are visible'''
    print('🔍 Custom Fields Verification')
    print('=' * 70)
    print('\nThis will check which HaloPSA custom fields exist in Tactical RMM.')
    print()
    
    tactical_url = input('Tactical RMM API URL: ').strip()
    tactical_key = getpass.getpass('Tactical RMM API Key: ').strip()
    
    tactical_api = TacticalRMMAPI(tactical_url, tactical_key)
    
    if not tactical_api.validate_connection():
        print('❌ Cannot connect to Tactical RMM - check credentials')
        return
    
    print('\n🔍 Fetching all custom fields...')
    all_fields = tactical_api.get_custom_fields()
    
    if all_fields is None:
        print('❌ Failed to retrieve custom fields')
        return
    
    print(f'Found {len(all_fields)} total custom fields\n')
    
    # Group by model
    client_fields = [f for f in all_fields if f['model'] == 'client']
    site_fields = [f for f in all_fields if f['model'] == 'site']
    agent_fields = [f for f in all_fields if f['model'] == 'agent']
    
    # Display client fields
    print('📋 CLIENT Level Custom Fields:')
    print('-' * 70)
    for field in client_fields:
        icon = '🆕' if 'halopsa' in field['name'].lower() else '📝'
        print(f'   {icon} ID {field["id"]}: {field["name"]} (Type: {field["type"]})')
    print()
    
    # Display site fields
    print('📋 SITE Level Custom Fields:')
    print('-' * 70)
    for field in site_fields:
        icon = '🆕' if 'halopsa' in field['name'].lower() else '📝'
        print(f'   {icon} ID {field["id"]}: {field["name"]} (Type: {field["type"]})')
    print()
    
    # Display agent fields
    print('📋 AGENT Level Custom Fields:')
    print('-' * 70)
    for field in agent_fields:
        icon = '🆕' if 'halopsa' in field['name'].lower() else '📝'
        print(f'   {icon} ID {field["id"]}: {field["name"]} (Type: {field["type"]})')
    print()
    
    # Check for HaloPSA integration fields
    print('=' * 70)
    print('🔧 HaloPSA Integration Fields Status:')
    print('=' * 70)
    
    required_fields = {
        'halopsa_client_id': {'model': 'client', 'type': 'number'},
        'halopsa_site_id': {'model': 'site', 'type': 'number'},
        'halopsa_ticket_id': {'model': 'agent', 'type': 'number'},
        'halopsa_agent_data': {'model': 'agent', 'type': 'text'},
    }
    
    legacy_fields = {
        'HaloPSA Client ID': {'model': 'client', 'type': 'number'},
        'HaloPSA Client Site ID': {'model': 'site', 'type': 'number'},
        'Ticket ID': {'model': 'agent', 'type': 'text'},
    }
    
    found_new = {}
    found_legacy = {}
    
    for field in all_fields:
        field_name = field['name']
        if field_name in required_fields:
            found_new[field_name] = field['id']
        if field_name in legacy_fields:
            found_legacy[field_name] = field['id']
    
    print('\n🆕 New v2.0 Fields:')
    for field_name, spec in required_fields.items():
        if field_name in found_new:
            print(f'   ✅ {field_name} (ID: {found_new[field_name]}, Model: {spec["model"]})')
        else:
            print(f'   ❌ {field_name} NOT FOUND (Model: {spec["model"]})')
    
    print('\n📦 Legacy v1.0 Fields:')
    for field_name, spec in legacy_fields.items():
        if field_name in found_legacy:
            print(f'   ✅ {field_name} (ID: {found_legacy[field_name]}, Model: {spec["model"]})')
        else:
            print(f'   ⚠️  {field_name} NOT FOUND')
    
    # Check global keys
    print('\n🔑 Checking Global Keys (cf_* field ID mappings)...')
    keys = tactical_api.get_global_keys()
    
    cf_keys = {}
    if keys:
        for key in keys:
            if key['name'].startswith('cf_'):
                cf_keys[key['name']] = key['value']
    
    if cf_keys:
        print('   Found cf_* keys:')
        for key_name, key_value in cf_keys.items():
            print(f'   • {key_name} = {key_value}')
    else:
        print('   ⚠️  No cf_* keys found - run setup-fields first')
    
    # Recommendations
    print('\n' + '=' * 70)
    print('💡 RECOMMENDATIONS:')
    print('=' * 70)
    
    if len(found_new) == 4 and len(found_legacy) > 0:
        print('\n⚠️  You have BOTH new v2.0 AND legacy v1.0 fields!')
        print('\nOption 1 (Recommended): Use legacy fields')
        print('   • Your existing Client/Site IDs are already populated')
        print('   • Update cf_* keys to point to legacy field IDs')
        print('   • Delete duplicate new fields')
        print(f'   • Run: python configure-halopsa-integration.py use-legacy-fields')
        print('\nOption 2: Use new fields')
        print('   • Manually copy values from legacy to new fields')
        print('   • Delete legacy fields via Tactical RMM UI')
        print('   • cf_* keys already point to new fields')
    elif len(found_new) == 4:
        print('\n✅ New v2.0 fields detected!')
        print('   • All required fields exist')
        print('   • cf_* global keys should point to these fields')
        print('   • Manually set halopsa_client_id per client')
        print('   • Manually set halopsa_site_id per site')
    elif len(found_legacy) > 0:
        print('\n✅ Legacy v1.0 fields detected!')
        print('   • Update cf_* keys to use legacy field IDs')
        print(f'   • Run: python configure-halopsa-integration.py use-legacy-fields')
    else:
        print('\n❌ No HaloPSA fields found!')
        print('   • Run: python configure-halopsa-integration.py setup-fields')
    
    print()


def setup_custom_fields():
    '''Setup custom fields for HaloPSA integration'''
    print('📝 Custom Fields Setup')
    print('=' * 70)
    print('\nThis will create the required custom fields for HaloPSA integration:')
    print('  • halopsa_client_id (Client level) - HaloPSA Client ID')
    print('  • halopsa_site_id (Site level) - HaloPSA Site ID')
    print('  • halopsa_ticket_id (Agent level) - Current ticket ID')
    print('  • halopsa_agent_data (Agent level) - Encrypted ticket metadata')
    print()
    
    tactical_url = input('Tactical RMM API URL: ').strip()
    tactical_key = getpass.getpass('Tactical RMM API Key: ').strip()
    
    tactical_api = TacticalRMMAPI(tactical_url, tactical_key)
    
    if not tactical_api.validate_connection():
        print('❌ Cannot connect to Tactical RMM - check credentials')
        return
    
    print('\n🔍 Checking existing custom fields...')
    existing_fields = tactical_api.get_custom_fields()
    
    if existing_fields is None:
        print('❌ Failed to retrieve custom fields')
        return
    
    # Build map of existing fields
    existing_map = {f['name']: f for f in existing_fields}
    
    print(f'Found {len(existing_fields)} existing custom fields\n')
    
    # Define required fields
    required_fields = [
        {'name': 'halopsa_client_id', 'type': 'number', 'model': 'client', 'hide_in_ui': False, 'hide_in_summary': False},
        {'name': 'halopsa_site_id', 'type': 'number', 'model': 'site', 'hide_in_ui': False, 'hide_in_summary': False},
        {'name': 'halopsa_ticket_id', 'type': 'number', 'model': 'agent', 'hide_in_ui': False, 'hide_in_summary': False},
        {'name': 'halopsa_agent_data', 'type': 'text', 'model': 'agent', 'hide_in_ui': True, 'hide_in_summary': True},
    ]
    
    field_ids = {}
    created_count = 0
    existing_count = 0
    
    print('📋 Processing custom fields...\n')
    
    for field_spec in required_fields:
        field_name = field_spec['name']
        
        if field_name in existing_map:
            field_id = existing_map[field_name]['id']
            field_ids[field_name] = field_id
            print(f'✅ Field exists: {field_name} (ID: {field_id}, Model: {field_spec["model"]})')
            existing_count += 1
        else:
            field_id = tactical_api.create_custom_field(
                name=field_name,
                field_type=field_spec['type'],
                model=field_spec['model'],
                hide_in_ui=field_spec.get('hide_in_ui', False),
                hide_in_summary=field_spec.get('hide_in_summary', False)
            )
            
            if field_id:
                field_ids[field_name] = field_id
                created_count += 1
            else:
                print(f'❌ Failed to create field: {field_name}')
    
    print(f'\n📊 Summary: {existing_count} existing, {created_count} created\n')
    
    # Store field IDs as global keys for the integration script
    if field_ids:
        print('💾 Storing custom field IDs as global keys...\n')
        
        # Use shorter key names to fit within 25 character limit
        key_mapping = {
            'halopsa_client_id': 'cf_client_id',
            'halopsa_site_id': 'cf_site_id',
            'halopsa_ticket_id': 'cf_ticket_id',
            'halopsa_agent_data': 'cf_agent_data'
        }
        
        for field_name, field_id in field_ids.items():
            key_name = key_mapping.get(field_name, f'cf_{field_name}')
            tactical_api.create_or_update_global_key(
                key_name=key_name,
                key_value=str(field_id),
                description=f'Custom field ID for {field_name}'
            )
        
        print('\n✅ Custom field setup complete!')
        print('\n📝 Field ID Mappings (stored as global keys):')
        for field_name, field_id in field_ids.items():
            key_name = key_mapping.get(field_name, f'cf_{field_name}')
            print(f'   {key_name} = {field_id} ({field_name})')
        print('\n📝 Manual Configuration Required:')
        print('   1. Go to Tactical RMM > Settings > Clients')
        print('   2. For each client, set "halopsa_client_id" to the HaloPSA Client ID')
        print('   3. Go to Tactical RMM > Settings > Sites')
        print('   4. For each site, set "halopsa_site_id" to the HaloPSA Site ID')
        print('   5. Agent fields (halopsa_ticket_id, halopsa_agent_data) will be')
        print('      automatically populated by the integration script')
    
    print()


# =============================================================================
# KEY ROTATION
# =============================================================================

def rotate_keys():
    '''
    Rotate encryption keys with lazy migration strategy
    
    LAZY MIGRATION APPROACH:
    ========================
    This function implements a lazy migration strategy for key rotation:
    
    1. Fetch current encryption key from Tactical RMM
    2. Store current key as 'json_encryption_key_prev' (fallback key)
    3. Generate NEW encryption key as 'json_encryption_key'
    4. Re-encrypt main config file with new key
    5. Upload both keys to Tactical RMM
    
    Agent metadata is NOT re-encrypted immediately. Instead:
    - Integration script will attempt decryption with current key
    - If that fails, it tries the previous key (lazy migration)
    - If previous key works, agent metadata gets re-encrypted with new key
    - This happens automatically as agents check in
    
    Benefits:
    - No bulk re-encryption job needed
    - Gradual migration as agents check in
    - Resilient to partial failures
    - No downtime during key rotation
    '''
    print('=' * 70)
    print('🔄 ENCRYPTION KEY ROTATION - Lazy Migration')
    print('=' * 70)
    print()
    print('This will:')
    print('  1️⃣  Retrieve current encryption key from Tactical RMM')
    print('  2️⃣  Store current key as fallback (json_encryption_key_prev)')
    print('  3️⃣  Generate NEW encryption key')
    print('  4️⃣  Re-encrypt configuration with new key')
    print('  5️⃣  Upload both keys to Tactical RMM')
    print()
    print('⚠️  LAZY MIGRATION: Agent metadata migrates automatically')
    print('   • Agents will try new key first, then fall back to previous key')
    print('   • Data re-encrypted with new key automatically on access')
    print('   • No bulk re-encryption job needed')
    print('   • Gradual migration as agents check in')
    print()
    print('⚠️  WARNING: Make sure you have a backup!')
    print('   Current config will be backed up before rotation.')
    print()
    
    proceed = input('Continue with key rotation? (yes/no): ').strip().lower()
    if proceed != 'yes':
        print('❌ Key rotation cancelled.')
        return
    
    print()
    print('=' * 70)
    print('🔍 STEP 1: Retrieving Current Keys from Tactical RMM')
    print('=' * 70)
    print()
    
    # Initialize Tactical API
    tactical_api = TacticalRMMAPI(TACTICAL_API_URL, TACTICAL_API_KEY)
    
    if not tactical_api.validate_connection():
        print('❌ Cannot connect to Tactical RMM. Check your credentials.')
        return
    
    # Get current encryption key
    print('📥 Fetching current encryption key...')
    key_exists, current_key_data = tactical_api.check_global_key_exists('json_encryption_key')
    
    if not key_exists or not current_key_data:
        print('❌ No existing encryption key found!')
        print('   Cannot rotate keys without existing key.')
        print('   Run setup first to create initial keys.')
        return
    
    current_encryption_key = current_key_data.get('value')
    print(f'✅ Retrieved current key: {current_encryption_key[:20]}...')
    
    # Get current encrypted config
    print('📥 Fetching current encrypted configuration...')
    config_exists, config_data = tactical_api.check_global_key_exists('halopsa_config_json')
    
    if not config_exists or not config_data:
        print('❌ No existing configuration found!')
        print('   Cannot rotate keys without existing config.')
        return
    
    current_encrypted_config = config_data.get('value')
    print(f'✅ Retrieved encrypted config ({len(current_encrypted_config)} characters)')
    
    print()
    print('=' * 70)
    print('💾 STEP 2: Backing Up Current Configuration')
    print('=' * 70)
    print()
    
    # Create backup of current config
    backup_file = f'halopsa-config-backup-{datetime.now().strftime("%Y%m%d-%H%M%S")}.json'
    
    try:
        # Decrypt current config to backup in readable form
        print('🔓 Decrypting current configuration for backup...')
        decrypted_config = decrypt_credentials(current_encrypted_config, current_encryption_key)
        
        backup_data = {
            'backup_date': datetime.now().isoformat(),
            'encryption_key': current_encryption_key,
            'encrypted_config': current_encrypted_config,
            'decrypted_config': decrypted_config
        }
        
        with open(backup_file, 'w') as f:
            json.dump(backup_data, f, indent=2)
        
        print(f'✅ Backup saved to: {backup_file}')
        print(f'   💾 Keep this file secure - it contains encryption keys!')
    except Exception as e:
        print(f'❌ Backup failed: {e}')
        print('   Cannot proceed without backup.')
        return
    
    print()
    print('=' * 70)
    print('🔑 STEP 3: Generating New Encryption Key')
    print('=' * 70)
    print()
    
    # Generate new encryption key
    new_encryption_key = SecurityManager.generate_encryption_key()
    print(f'✅ Generated new key: {new_encryption_key[:20]}...')
    
    print()
    print('=' * 70)
    print('🔐 STEP 4: Re-encrypting Configuration')
    print('=' * 70)
    print()
    
    try:
        # Re-encrypt config with new key
        print('� Decrypting configuration with old key...')
        config_json_string = SecurityManager.decrypt_credential_simple(
            current_encrypted_config,
            current_encryption_key
        )
        
        print('🔐 Re-encrypting configuration with new key...')
        new_encrypted_config = SecurityManager.encrypt_credential(
            config_json_string,
            new_encryption_key
        )
        
        print(f'✅ Configuration re-encrypted ({len(new_encrypted_config)} characters)')
    except Exception as e:
        print(f'❌ Re-encryption failed: {e}')
        return
    
    print()
    print('=' * 70)
    print('☁️  STEP 5: Uploading Keys to Tactical RMM')
    print('=' * 70)
    print()
    
    upload = input('Upload to Tactical RMM Global Keystore? (yes/no): ').strip().lower()
    
    if upload == 'yes':
        print()
        print('📤 Uploading keys to Tactical RMM...')
        
        # Upload previous key (current key becomes fallback)
        print('  1️⃣  Storing current key as fallback: json_encryption_key_prev...')
        success_prev = tactical_api.create_or_update_global_key(
            'json_encryption_key_prev',
            current_encryption_key,
            'Previous encryption key for lazy migration during key rotation'
        )
        
        if not success_prev:
            print('❌ Failed to store previous key!')
            print('   Key rotation incomplete - do not proceed.')
            return
        
        # Upload new encryption key
        print('  2️⃣  Uploading new encryption key: json_encryption_key...')
        success_key = tactical_api.create_or_update_global_key(
            'json_encryption_key',
            new_encryption_key,
            'Encryption key for HaloPSA integration (v2.1.0+)'
        )
        
        if not success_key:
            print('❌ Failed to upload new encryption key!')
            print('   You may need to manually restore from backup.')
            return
        
        # Upload re-encrypted config
        print('  3️⃣  Uploading re-encrypted configuration: halopsa_config_json...')
        success_config = tactical_api.create_or_update_global_key(
            'halopsa_config_json',
            new_encrypted_config,
            'Encrypted HaloPSA configuration (v2.1.0+)'
        )
        
        if not success_config:
            print('❌ Failed to upload encrypted config!')
            print('   You may need to manually restore from backup.')
            return
        
        print()
        print('✅ All keys uploaded successfully to Tactical RMM!')
        print()
        print('📊 Key Rotation Summary:')
        print('-' * 70)
        print(f'  Previous Key (fallback): {current_encryption_key[:20]}...')
        print(f'  New Key (current):       {new_encryption_key[:20]}...')
        print(f'  Backup File:             {backup_file}')
        print()
        print('🔄 Lazy Migration Active:')
        print('  • Integration script will use new key for decryption')
        print('  • If decryption fails, it will try the previous key')
        print('  • Agent metadata will be re-encrypted automatically on access')
        print('  • Monitor Tactical RMM logs for migration progress')
        print()
        print('💡 After all agents have migrated:')
        print('  • Check that no agents are using the old key (review logs)')
        print('  • Optionally delete json_encryption_key_prev from keystore')
        print('  • Keep backup file for disaster recovery')
        
    else:
        print()
        print('⏭️  Upload skipped.')
        print('   Keys are ready but not uploaded to Tactical RMM.')
        print(f'   Backup saved to: {backup_file}')
        print()
        print('📋 Manual Upload Instructions:')
        print('-' * 70)
        print('1. Store previous key in Tactical RMM Global Keystore:')
        print(f'   Name:  json_encryption_key_prev')
        print(f'   Value: {current_encryption_key}')
        print()
        print('2. Update current key in Tactical RMM Global Keystore:')
        print(f'   Name:  json_encryption_key')
        print(f'   Value: {new_encryption_key}')
        print()
        print('3. Update encrypted config in Tactical RMM Global Keystore:')
        print(f'   Name:  halopsa_config_json')
        print(f'   Value: {new_encrypted_config[:100]}...')
    
    print()
    print('=' * 70)
    print('✅ KEY ROTATION COMPLETE')
    print('=' * 70)
    print()


def update_credential():
    '''Update a specific credential in the encrypted JSON blob'''
    print('✏️  Update Credential in Configuration')
    print('=' * 70)
    print('\nThis will decrypt the config, update a credential, and re-encrypt.')
    print('⚠️  WARNING: This modifies your configuration!\n')
    
    config_file = input('Enter config file path (default: halopsa-config.json): ').strip()
    if not config_file:
        config_file = 'halopsa-config.json'
    
    # Load existing config
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        print(f'❌ Configuration file not found: {config_file}')
        return
    except Exception as e:
        print(f'❌ Error loading configuration: {e}')
        return
    
    config_version = config.get('version', '1.0')
    
    if config_version != '2.1.0':
        print(f'❌ This utility only supports v2.1.0 configs (found: {config_version})')
        print('   Please run setup to create a new v2.1.0 configuration')
        return
    
    # Get encryption key and encrypted data
    json_encryption_key = config.get('encryption_key')
    encrypted_json = config.get('encrypted_credentials')
    
    if not json_encryption_key or not encrypted_json:
        print('❌ Invalid config format - missing encryption_key or encrypted_credentials')
        return
    
    # Decrypt current credentials
    print('\n🔓 Decrypting current configuration...')
    try:
        credentials_structure = decrypt_credentials(encrypted_json, json_encryption_key)
        creds = credentials_structure.get('credentials', {})
        print(f'✅ Decryption successful - found {len(creds)} credentials')
    except Exception as e:
        print(f'❌ Decryption failed: {e}')
        return
    
    # Show available credentials
    print('\n📋 Available credentials to update:')
    cred_list = list(creds.keys())
    for i, key in enumerate(cred_list, 1):
        value = creds[key]
        if 'secret' in key.lower() or 'key' in key.lower():
            display = '*' * 20
        else:
            display = value[:40] + '...' if len(value) > 40 else value
        print(f'   {i}. {key}: {display}')
    
    # Select credential to update
    print()
    choice = input('Enter number of credential to update (or "cancel"): ').strip()
    
    if choice.lower() == 'cancel':
        print('❌ Cancelled')
        return
    
    try:
        choice_num = int(choice)
        if choice_num < 1 or choice_num > len(cred_list):
            print(f'❌ Invalid choice - must be 1-{len(cred_list)}')
            return
        
        cred_name = cred_list[choice_num - 1]
    except ValueError:
        print('❌ Invalid input - must be a number')
        return
    
    # Get new value
    print(f'\n✏️  Updating: {cred_name}')
    print(f'   Current value: {creds[cred_name][:40]}...' if len(creds[cred_name]) > 40 else f'   Current value: {creds[cred_name]}')
    
    if 'secret' in cred_name.lower() or 'key' in cred_name.lower():
        new_value = getpass.getpass('   New value: ').strip()
    else:
        new_value = input('   New value: ').strip()
    
    if not new_value:
        print('❌ Value cannot be empty')
        return
    
    # Confirm
    print(f'\n⚠️  Confirm update:')
    print(f'   Credential: {cred_name}')
    print(f'   Old: {creds[cred_name][:40]}...' if len(creds[cred_name]) > 40 else f'   Old: {creds[cred_name]}')
    if 'secret' in cred_name.lower() or 'key' in cred_name.lower():
        print(f'   New: {"*" * len(new_value)}')
    else:
        print(f'   New: {new_value}')
    
    confirm = input('\nType "UPDATE" to confirm: ').strip()
    if confirm != 'UPDATE':
        print('❌ Cancelled')
        return
    
    # Update the credential
    creds[cred_name] = new_value
    credentials_structure['credentials'] = creds
    credentials_structure['created'] = datetime.now().isoformat()
    
    # Re-encrypt
    print('\n🔐 Re-encrypting configuration...')
    try:
        json_string = json.dumps(credentials_structure, indent=2)
        new_encrypted_json = SecurityManager.encrypt_credential(json_string, json_encryption_key)
        print(f'✅ Re-encryption successful ({len(new_encrypted_json)} chars)')
    except Exception as e:
        print(f'❌ Re-encryption failed: {e}')
        return
    
    # Backup old config
    backup_file = f'halopsa-config-backup-{datetime.now().strftime("%Y%m%d-%H%M%S")}.json'
    with open(backup_file, 'w') as f:
        json.dump(config, f, indent=2)
    print(f'✅ Backed up old config to: {backup_file}')
    
    # Save new config
    print('\n💾 Saving updated configuration...')
    save_configuration_locally(json_encryption_key, new_encrypted_json, config_file)
    
    # Ask about uploading
    print('\n☁️  Upload updated configuration to Tactical RMM?')
    upload_choice = input('Upload now? (yes/no): ').strip().lower()
    
    if upload_choice == 'yes':
        tactical_url = input('\nTactical RMM API URL: ').strip()
        tactical_key = getpass.getpass('Tactical RMM API Key (for authentication): ').strip()
        
        tactical_api = TacticalRMMAPI(tactical_url, tactical_key)
        
        if not tactical_api.validate_connection():
            print('❌ Cannot connect to Tactical RMM - check credentials')
            print('   You can manually upload the keys later using: sync-keys')
        else:
            print('\n📤 Uploading updated configuration...')
            upload_keys_to_tactical(json_encryption_key, new_encrypted_json, tactical_api)
    
    print('\n✅ Credential update complete!')
    print(f'   Credential "{cred_name}" has been updated')
    print(f'   Old config backed up to: {backup_file}')
    
    if upload_choice != 'yes':
        print('\n🎯 Next Steps:')
        print('   1. Run: python configure-halopsa-integration.py sync-keys')
        print('   2. Test with a single agent to verify')
    else:
        print('\n🎯 Next Steps:')
        print('   1. Test with a single agent to verify')
    print()


# =============================================================================
# VALIDATION
# =============================================================================

def validate_configuration():
    '''Validate existing configuration'''
    print('🔍 Configuration Validation')
    print('=' * 70)
    
    config_file = input('\nEnter config file path (default: halopsa-config.json): ').strip()
    if not config_file:
        config_file = 'halopsa-config.json'
    
    # Load config
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        print(f'❌ Configuration file not found: {config_file}')
        return
    except Exception as e:
        print(f'❌ Error loading configuration: {e}')
        return
    
    config_version = config.get('version', '1.0')
    print(f'\n📋 Config version: {config_version}')
    
    all_valid = True
    
    # Handle v2.1.0 format
    if config_version == '2.1.0':
        print('\n🔍 Validating v2.1.0 configuration...')
        
        # Check encryption key exists
        json_encryption_key = config.get('encryption_key')
        if json_encryption_key:
            if SecurityManager.validate_key(json_encryption_key):
                print(f'✅ json_encryption_key: Valid ({len(json_encryption_key)} chars)')
            else:
                print(f'❌ json_encryption_key: Invalid format')
                all_valid = False
        else:
            print(f'❌ json_encryption_key: Missing')
            all_valid = False
            return  # Can't continue without key
        
        # Check encrypted credentials exist
        encrypted_credentials_json = config.get('encrypted_credentials')
        if encrypted_credentials_json:
            print(f'✅ encrypted_credentials: Present ({len(encrypted_credentials_json)} chars)')
        else:
            print(f'❌ encrypted_credentials: Missing')
            all_valid = False
            return
        
        # Test decryption
        print('\n🔓 Testing decryption...')
        try:
            credentials_structure = decrypt_credentials(
                encrypted_credentials_json,
                json_encryption_key
            )
            print(f'✅ Decryption successful')
            print(f'   Structure version: {credentials_structure.get("version")}')
            print(f'   Created: {credentials_structure.get("created")}')
            
            # Validate credentials inside
            creds = credentials_structure.get('credentials', {})
            required_creds = [
                'halopsa_client_id',
                'halopsa_client_secret',
                'halopsa_auth_server',
                'halopsa_api_server',
                'tactical_api_key',
                'tactical_api_url'
            ]
            
            print('\n📋 Validating credentials...')
            for cred_name in required_creds:
                if cred_name in creds and creds[cred_name]:
                    # Show first 10 chars for verification
                    value = creds[cred_name]
                    if 'secret' in cred_name.lower() or 'key' in cred_name.lower():
                        display = '*' * 20
                    else:
                        display = value[:30] + '...' if len(value) > 30 else value
                    print(f'✅ {cred_name}: {display}')
                else:
                    print(f'❌ {cred_name}: Missing or empty')
                    all_valid = False
            
            # Optional: Test HaloPSA connection
            print('\n🔗 Testing connections...')
            test_conn = input('Test HaloPSA connection? (yes/no): ').strip().lower()
            if test_conn == 'yes':
                print('   Validating HaloPSA credentials...')
                if validate_halopsa_credentials(
                    creds['halopsa_client_id'],
                    creds['halopsa_client_secret'],
                    creds['halopsa_auth_server']
                ):
                    print('   ✅ HaloPSA connection successful')
                else:
                    print('   ❌ HaloPSA connection failed')
                    all_valid = False
            
            # Optional: Test Tactical RMM connection
            test_tactical = input('Test Tactical RMM connection? (yes/no): ').strip().lower()
            if test_tactical == 'yes':
                print('   Validating Tactical RMM credentials...')
                tactical_api = TacticalRMMAPI(
                    creds['tactical_api_url'],
                    creds['tactical_api_key']
                )
                if tactical_api.validate_connection():
                    print('   ✅ Tactical RMM connection successful')
                else:
                    print('   ❌ Tactical RMM connection failed')
                    all_valid = False
                    
        except Exception as e:
            print(f'❌ Decryption or validation failed: {e}')
            all_valid = False
    
    else:
        # Old format
        print('\n⚠️  Old configuration format detected')
        print('   This validator only supports v2.1.0')
        print('   Consider running: python configure-halopsa-integration.py setup')
        print('   to create a new v2.1.0 configuration')
        all_valid = False
    
    # Summary
    print('\n' + '=' * 70)
    if all_valid:
        print('✅ CONFIGURATION VALID')
        print('\n🎯 Configuration is ready to use!')
    else:
        print('❌ CONFIGURATION HAS ERRORS')
        print('\n⚠️  Fix the errors above before using this configuration')
    print('=' * 70)
    print()


# =============================================================================
# TEST MODE
# =============================================================================

def test_encryption():
    '''Test encryption/decryption functionality'''
    print('🧪 Encryption Test')
    print('=' * 70)
    
    print('\n🔑 Generating test key...')
    test_key = SecurityManager.generate_encryption_key()
    print(f'   Key: {test_key[:20]}...')
    
    print('\n📝 Test data: \'Hello, HaloPSA Integration v2.0!\'')
    test_data = 'Hello, HaloPSA Integration v2.0!'
    
    print('\n🔐 Encrypting...')
    encrypted = SecurityManager.encrypt_credential(test_data, test_key)
    print(f'   Encrypted: {encrypted[:60]}...')
    
    print('\n🔓 Decrypting...')
    decrypted = SecurityManager.decrypt_credential(encrypted, test_key)
    print(f'   Decrypted: {decrypted}')
    
    if decrypted == test_data:
        print('\n✅ Encryption test PASSED!')
    else:
        print('\n❌ Encryption test FAILED!')
    print()


# =============================================================================
# NON-INTERACTIVE COMMANDS (for Tactical RMM script automation)
# =============================================================================

def auto_update_credential():
    '''
    Non-interactive credential update for Tactical RMM automation
    
    Usage:
        python configure-halopsa-integration.py auto-update-cred \\
            --config halopsa-config.json \\
            --credential halopsa_client_secret \\
            --value "new-secret-value" \\
            --tactical-url https://your-tactical-rmm.com \\
            --tactical-key "API_KEY"
    '''
    import argparse
    
    parser = argparse.ArgumentParser(description='Update credential in encrypted JSON config')
    parser.add_argument('--config', default='halopsa-config.json', help='Config file path')
    parser.add_argument('--credential', required=True, help='Credential name to update')
    parser.add_argument('--value', required=True, help='New credential value')
    parser.add_argument('--tactical-url', default=TACTICAL_API_URL, help=f'Tactical RMM API URL (default: {TACTICAL_API_URL})')
    parser.add_argument('--tactical-key', default=TACTICAL_API_KEY, help='Tactical RMM API Key (default: hardcoded value)')
    parser.add_argument('--no-upload', action='store_true', help='Skip upload to Tactical RMM')
    
    args = parser.parse_args(sys.argv[2:])  # Skip 'auto-update-cred' command
    
    print('✏️  Auto Update Credential')
    print('=' * 70)
    
    # Load config
    try:
        with open(args.config, 'r') as f:
            config = json.load(f)
    except FileNotFoundError:
        print(f'❌ ERROR: Config file not found: {args.config}')
        sys.exit(1)
    except Exception as e:
        print(f'❌ ERROR: Failed to load config: {e}')
        sys.exit(1)
    
    # Validate version
    if config.get('version') != '2.1.0':
        print(f'❌ ERROR: Only v2.1.0 configs supported (found: {config.get("version")})')
        sys.exit(1)
    
    # Decrypt
    try:
        json_encryption_key = config['encryption_key']
        encrypted_json = config['encrypted_credentials']
        credentials_structure = decrypt_credentials(encrypted_json, json_encryption_key)
        creds = credentials_structure['credentials']
    except Exception as e:
        print(f'❌ ERROR: Decryption failed: {e}')
        sys.exit(1)
    
    # Validate credential exists
    if args.credential not in creds:
        print(f'❌ ERROR: Credential "{args.credential}" not found')
        print(f'   Available: {", ".join(creds.keys())}')
        sys.exit(1)
    
    # Update credential
    old_value = creds[args.credential]
    creds[args.credential] = args.value
    credentials_structure['credentials'] = creds
    credentials_structure['created'] = datetime.now().isoformat()
    
    print(f'✅ Updating credential: {args.credential}')
    
    # Re-encrypt
    try:
        json_string = json.dumps(credentials_structure, indent=2)
        new_encrypted_json = SecurityManager.encrypt_credential(json_string, json_encryption_key)
    except Exception as e:
        print(f'❌ ERROR: Re-encryption failed: {e}')
        sys.exit(1)
    
    # Backup
    backup_file = f'{args.config}.backup-{datetime.now().strftime("%Y%m%d-%H%M%S")}'
    with open(backup_file, 'w') as f:
        json.dump(config, f, indent=2)
    print(f'✅ Backed up old config: {backup_file}')
    
    # Save
    save_configuration_locally(json_encryption_key, new_encrypted_json, args.config)
    
    # Upload
    if not args.no_upload:
        if not args.tactical_url or not args.tactical_key:
            print('⚠️  WARNING: --tactical-url and --tactical-key required for upload')
            print('   Use --no-upload to skip upload')
            sys.exit(1)
        
        tactical_api = TacticalRMMAPI(args.tactical_url, args.tactical_key)
        if not tactical_api.validate_connection():
            print('❌ ERROR: Cannot connect to Tactical RMM')
            sys.exit(1)
        
        print('📤 Uploading to Tactical RMM...')
        if upload_keys_to_tactical(json_encryption_key, new_encrypted_json, tactical_api):
            print('✅ SUCCESS: Configuration updated and uploaded')
            sys.exit(0)
        else:
            print('❌ ERROR: Upload failed')
            sys.exit(1)
    else:
        print('✅ SUCCESS: Configuration updated (not uploaded)')
        print(f'   Run sync command to upload manually')
        sys.exit(0)


def auto_sync():
    '''
    Non-interactive sync for Tactical RMM automation
    
    Usage:
        python configure-halopsa-integration.py auto-sync \\
            --config halopsa-config.json \\
            --tactical-url https://your-tactical-rmm.com \\
            --tactical-key "API_KEY"
    '''
    import argparse
    
    parser = argparse.ArgumentParser(description='Sync config to Tactical RMM')
    parser.add_argument('--config', default='halopsa-config.json', help='Config file path')
    parser.add_argument('--tactical-url', default=TACTICAL_API_URL, help=f'Tactical RMM API URL (default: {TACTICAL_API_URL})')
    parser.add_argument('--tactical-key', default=TACTICAL_API_KEY, help='Tactical RMM API Key (default: hardcoded value)')
    
    args = parser.parse_args(sys.argv[2:])
    
    print('🔄 Auto Sync to Tactical RMM')
    print('=' * 70)
    
    # Load config
    try:
        with open(args.config, 'r') as f:
            config = json.load(f)
    except Exception as e:
        print(f'❌ ERROR: Failed to load config: {e}')
        sys.exit(1)
    
    # Validate version
    if config.get('version') != '2.1.0':
        print(f'❌ ERROR: Only v2.1.0 configs supported')
        sys.exit(1)
    
    # Upload
    tactical_api = TacticalRMMAPI(args.tactical_url, args.tactical_key)
    if not tactical_api.validate_connection():
        print('❌ ERROR: Cannot connect to Tactical RMM')
        sys.exit(1)
    
    json_encryption_key = config['encryption_key']
    encrypted_json = config['encrypted_credentials']
    
    if upload_keys_to_tactical(json_encryption_key, encrypted_json, tactical_api):
        print('✅ SUCCESS: Configuration synced to Tactical RMM')
        sys.exit(0)
    else:
        print('❌ ERROR: Sync failed')
        sys.exit(1)


def auto_validate():
    '''
    Non-interactive validation for Tactical RMM automation
    
    Usage:
        python configure-halopsa-integration.py auto-validate \\
            --config halopsa-config.json \\
            --test-connections
    '''
    import argparse
    
    parser = argparse.ArgumentParser(description='Validate configuration')
    parser.add_argument('--config', default='halopsa-config.json', help='Config file path')
    parser.add_argument('--test-connections', action='store_true', help='Test HaloPSA and Tactical connections')
    
    args = parser.parse_args(sys.argv[2:])
    
    print('🔍 Auto Validate Configuration')
    print('=' * 70)
    
    # Load config
    try:
        with open(args.config, 'r') as f:
            config = json.load(f)
    except Exception as e:
        print(f'❌ ERROR: Failed to load config: {e}')
        sys.exit(1)
    
    # Validate version
    if config.get('version') != '2.1.0':
        print(f'❌ ERROR: Only v2.1.0 configs supported')
        sys.exit(1)
    
    # Validate structure
    all_valid = True
    
    json_encryption_key = config.get('encryption_key')
    encrypted_json = config.get('encrypted_credentials')
    
    if not json_encryption_key or not SecurityManager.validate_key(json_encryption_key):
        print('❌ ERROR: Invalid encryption key')
        all_valid = False
    else:
        print('✅ Encryption key valid')
    
    if not encrypted_json:
        print('❌ ERROR: Missing encrypted credentials')
        all_valid = False
    else:
        print(f'✅ Encrypted credentials present ({len(encrypted_json)} chars)')
    
    # Decrypt and validate
    if all_valid:
        try:
            credentials_structure = decrypt_credentials(encrypted_json, json_encryption_key)
            creds = credentials_structure['credentials']
            print(f'✅ Decryption successful ({len(creds)} credentials)')
            
            required = ['halopsa_client_id', 'halopsa_client_secret', 'halopsa_auth_server',
                       'halopsa_api_server', 'tactical_api_key', 'tactical_api_url']
            
            for req in required:
                if req in creds and creds[req]:
                    print(f'✅ {req}: Present')
                else:
                    print(f'❌ {req}: Missing')
                    all_valid = False
            
            # Test connections if requested
            if args.test_connections and all_valid:
                print('\n🔗 Testing connections...')
                
                # Test HaloPSA
                if validate_halopsa_credentials(
                    creds['halopsa_client_id'],
                    creds['halopsa_client_secret'],
                    creds['halopsa_auth_server']
                ):
                    print('✅ HaloPSA connection successful')
                else:
                    print('❌ HaloPSA connection failed')
                    all_valid = False
                
                # Test Tactical RMM
                tactical_api = TacticalRMMAPI(creds['tactical_api_url'], creds['tactical_api_key'])
                if tactical_api.validate_connection():
                    print('✅ Tactical RMM connection successful')
                else:
                    print('❌ Tactical RMM connection failed')
                    all_valid = False
                    
        except Exception as e:
            print(f'❌ ERROR: Validation failed: {e}')
            all_valid = False
    
    print('\n' + '=' * 70)
    if all_valid:
        print('✅ VALIDATION PASSED')
        sys.exit(0)
    else:
        print('❌ VALIDATION FAILED')
        sys.exit(1)


def auto_validate_remote():
    '''
    Automated command to validate configuration from Tactical RMM Global Keystore.
    Fetches keys from Tactical RMM and validates them.
    No local config file required - validates remote keys directly.
    '''
    import argparse
    
    parser = argparse.ArgumentParser(description='Validate HaloPSA configuration from Tactical RMM')
    parser.add_argument('--tactical-url', default=TACTICAL_API_URL, help=f'Tactical RMM API URL (default: {TACTICAL_API_URL})')
    parser.add_argument('--tactical-key', default=TACTICAL_API_KEY, help='Tactical RMM API Key (default: hardcoded value)')
    parser.add_argument('--test-connections', action='store_true', help='Test HaloPSA and Tactical connections')
    
    args = parser.parse_args(sys.argv[2:])
    
    print('🔍 Auto Validate Remote Configuration')
    print('=' * 70)
    
    # Initialize API
    tactical_api = TacticalRMMAPI(args.tactical_url, args.tactical_key)
    
    # Validate Tactical RMM connection first
    print('📡 Validating Tactical RMM connection...')
    if not tactical_api.validate_connection():
        print('❌ ERROR: Cannot connect to Tactical RMM')
        sys.exit(1)
    print('✅ Tactical RMM connection successful')
    
    # Fetch keys from Tactical RMM
    print('\n📥 Fetching keys from Tactical RMM...')
    keys = tactical_api.get_global_keys()
    if keys is None:
        print('❌ ERROR: Failed to fetch global keys')
        sys.exit(1)
    
    # Find v2.1.0 keys
    key_dict = {key['name']: key['value'] for key in keys}
    
    json_encryption_key = key_dict.get('json_encryption_key')
    encrypted_json = key_dict.get('halopsa_config_json')
    
    all_valid = True
    
    # Validate keys exist
    if not json_encryption_key:
        print('❌ ERROR: json_encryption_key not found in Tactical RMM')
        all_valid = False
    else:
        print('✅ json_encryption_key found')
        if not SecurityManager.validate_key(json_encryption_key):
            print('❌ ERROR: Invalid encryption key format')
            all_valid = False
        else:
            print('✅ Encryption key format valid')
    
    if not encrypted_json:
        print('❌ ERROR: halopsa_config_json not found in Tactical RMM')
        all_valid = False
    else:
        print(f'✅ halopsa_config_json found ({len(encrypted_json)} chars)')
    
    # Decrypt and validate credentials
    if all_valid:
        print('\n🔓 Decrypting configuration...')
        try:
            credentials_structure = decrypt_credentials(encrypted_json, json_encryption_key)
            creds = credentials_structure['credentials']
            version = credentials_structure.get('version', 'unknown')
            
            print(f'✅ Decryption successful')
            print(f'✅ Config version: {version}')
            print(f'✅ Credentials count: {len(creds)}')
            
            # Validate all required credentials
            print('\n📋 Validating credentials...')
            required = ['halopsa_client_id', 'halopsa_client_secret', 'halopsa_auth_server',
                       'halopsa_api_server', 'tactical_api_key', 'tactical_api_url']
            
            for req in required:
                if req in creds and creds[req]:
                    print(f'✅ {req}: Present')
                else:
                    print(f'❌ {req}: Missing or empty')
                    all_valid = False
            
            # Test connections if requested
            if args.test_connections and all_valid:
                print('\n🔗 Testing connections...')
                
                # Test HaloPSA
                print('  Testing HaloPSA...')
                if validate_halopsa_credentials(
                    creds['halopsa_client_id'],
                    creds['halopsa_client_secret'],
                    creds['halopsa_auth_server']
                ):
                    print('  ✅ HaloPSA authentication successful')
                else:
                    print('  ❌ HaloPSA authentication failed')
                    all_valid = False
                
                # Test Tactical RMM (using credentials from config)
                print('  Testing Tactical RMM from config...')
                test_tactical_api = TacticalRMMAPI(creds['tactical_api_url'], creds['tactical_api_key'])
                if test_tactical_api.validate_connection():
                    print('  ✅ Tactical RMM connection successful')
                else:
                    print('  ❌ Tactical RMM connection failed')
                    all_valid = False
                    
        except Exception as e:
            print(f'❌ ERROR: Validation failed: {e}')
            all_valid = False
    
    print('\n' + '=' * 70)
    if all_valid:
        print('✅ REMOTE VALIDATION PASSED')
        print('   All keys are present and valid in Tactical RMM')
        sys.exit(0)
    else:
        print('❌ REMOTE VALIDATION FAILED')
        print('   Check errors above')
        sys.exit(1)


def auto_show_config():
    '''
    Automated command to fetch and display decrypted configuration from Tactical RMM.
    Shows all credential values in plain text - USE WITH CAUTION!
    '''
    import argparse
    
    parser = argparse.ArgumentParser(description='Display decrypted HaloPSA configuration from Tactical RMM')
    parser.add_argument('--tactical-url', default=TACTICAL_API_URL, help=f'Tactical RMM API URL (default: {TACTICAL_API_URL})')
    parser.add_argument('--tactical-key', default=TACTICAL_API_KEY, help='Tactical RMM API Key (default: hardcoded value)')
    parser.add_argument('--mask-secrets', action='store_true', help='Mask sensitive values (show first 10 chars only)')
    
    args = parser.parse_args(sys.argv[2:])
    
    print('🔓 Auto Show Configuration (SENSITIVE DATA)')
    print('=' * 70)
    print('⚠️  WARNING: This command displays credentials in plain text!')
    print('=' * 70)
    
    # Initialize API
    tactical_api = TacticalRMMAPI(args.tactical_url, args.tactical_key)
    
    # Validate Tactical RMM connection
    print('\n📡 Connecting to Tactical RMM...')
    if not tactical_api.validate_connection():
        print('❌ ERROR: Cannot connect to Tactical RMM')
        sys.exit(1)
    print('✅ Connected successfully')
    
    # Fetch keys from Tactical RMM
    print('\n📥 Fetching keys from Global Keystore...')
    keys = tactical_api.get_global_keys()
    if keys is None:
        print('❌ ERROR: Failed to fetch global keys')
        sys.exit(1)
    
    # Find v2.1.0 keys
    key_dict = {key['name']: key['value'] for key in keys}
    
    json_encryption_key = key_dict.get('json_encryption_key')
    encrypted_json = key_dict.get('halopsa_config_json')
    
    if not json_encryption_key:
        print('❌ ERROR: json_encryption_key not found in Tactical RMM')
        sys.exit(1)
    
    if not encrypted_json:
        print('❌ ERROR: halopsa_config_json not found in Tactical RMM')
        sys.exit(1)
    
    print('✅ Found both required keys')
    
    # Decrypt configuration
    print('\n🔓 Decrypting configuration...')
    try:
        credentials_structure = decrypt_credentials(encrypted_json, json_encryption_key)
        creds = credentials_structure['credentials']
        version = credentials_structure.get('version', 'unknown')
        created = credentials_structure.get('created', 'unknown')
        
        print('✅ Decryption successful')
        print(f'\n📋 Configuration Details:')
        print(f'   Version: {version}')
        print(f'   Created: {created}')
        print(f'   Credentials: {len(creds)}')
        
        # Display credentials
        print('\n' + '=' * 70)
        print('DECRYPTED CREDENTIALS:')
        print('=' * 70)
        
        # Order of display
        credential_order = [
            'halopsa_client_id',
            'halopsa_client_secret',
            'halopsa_auth_server',
            'halopsa_api_server',
            'tactical_api_key',
            'tactical_api_url'
        ]
        
        for cred_name in credential_order:
            if cred_name in creds:
                value = creds[cred_name]
                
                # Mask secrets if requested
                if args.mask_secrets and cred_name in ['halopsa_client_secret', 'tactical_api_key']:
                    if len(value) > 10:
                        display_value = f'{value[:10]}{"*" * (len(value) - 10)}'
                    else:
                        display_value = '*' * len(value)
                else:
                    display_value = value
                
                print(f'\n{cred_name}:')
                print(f'  {display_value}')
            else:
                print(f'\n{cred_name}:')
                print(f'  ❌ MISSING')
        
        print('\n' + '=' * 70)
        print('✅ Configuration displayed successfully')
        sys.exit(0)
        
    except Exception as e:
        print(f'❌ ERROR: Failed to decrypt: {e}')
        sys.exit(1)


def test_halopsa_api():
    '''Test HaloPSA API connection and fetch options'''
    print('🧪 HaloPSA API Test')
    print('=' * 70)
    print('This will test the HaloPSA API functions to verify we can fetch')
    print('statuses, priorities, ticket types, and SLAs.')
    print()
    
    # Check for --save-local flag
    save_local = '--save-local' in sys.argv or '--local' in sys.argv
    
    # Check if configuration has been edited
    if HALOPSA_CLIENT_ID == 'your-halopsa-client-id-here':
        print('❌ ERROR: Please edit the CONFIGURATION section at the top of this script!')
        print('   Update HALOPSA_CLIENT_ID, HALOPSA_CLIENT_SECRET, etc.')
        sys.exit(1)
    
    print('Using credentials from configuration section:')
    print(f'  Client ID: {HALOPSA_CLIENT_ID[:20]}...')
    print(f'  Auth Server: {HALOPSA_AUTH_SERVER}')
    print(f'  API Server: {HALOPSA_API_SERVER}')
    print()
    
    # Initialize API
    print('🔐 Authenticating with HaloPSA...')
    api = HaloPSAAPI(
        client_id=HALOPSA_CLIENT_ID,
        client_secret=HALOPSA_CLIENT_SECRET,
        auth_server=HALOPSA_AUTH_SERVER,
        api_server=HALOPSA_API_SERVER
    )
    
    if not api.authenticate():
        print('❌ Authentication failed!')
        print('   Check your credentials and try again.')
        sys.exit(1)
    
    print('✅ Authentication successful!')
    print()
    
    # Test each endpoint
    results = {}
    
    # Statuses
    print('=' * 70)
    print('📋 Fetching Statuses...')
    print('=' * 70)
    statuses = api.get_statuses()
    if statuses:
        results['statuses'] = statuses
        print(f'✅ Retrieved {len(statuses)} statuses\n')
        display_halopsa_options(statuses, 'Statuses')
    else:
        print('❌ Failed to retrieve statuses')
    print()
    
    # Priorities
    print('=' * 70)
    print('📋 Fetching Priorities...')
    print('=' * 70)
    priorities = api.get_priorities()
    if priorities:
        results['priorities'] = priorities
        print(f'✅ Retrieved {len(priorities)} priorities\n')
        display_halopsa_options(priorities, 'Priorities')
    else:
        print('❌ Failed to retrieve priorities')
    print()
    
    # Ticket Types
    print('=' * 70)
    print('📋 Fetching Ticket Types...')
    print('=' * 70)
    ticket_types = api.get_ticket_types()
    if ticket_types:
        results['ticket_types'] = ticket_types
        print(f'✅ Retrieved {len(ticket_types)} ticket types')
        display_ticket_types_by_team(ticket_types)
    else:
        print('❌ Failed to retrieve ticket types')
    print()
    
    # SLAs and their Priorities
    print('=' * 70)
    print('📋 Fetching SLAs and Priorities...')
    print('=' * 70)
    
    sla_priorities_map = display_slas_with_priorities(api)
    
    # Get list of all SLAs
    slas = api.get_slas()
    if slas:
        results['slas'] = slas
        results['sla_priorities_map'] = sla_priorities_map
        print(f'\n✅ Retrieved {len(slas)} SLAs')
    else:
        print('❌ Failed to retrieve SLAs')
    
    # Also get all priorities (for reference)
    all_priorities = api.get_priorities()
    if all_priorities:
        results['priorities'] = all_priorities
    
    print()
    
    # Summary
    print('=' * 70)
    print('📊 Test Summary')
    print('=' * 70)
    print(f'Authentication:  ✅ PASS')
    print(f'Statuses:        {"✅ PASS" if statuses else "❌ FAIL"} ({len(statuses) if statuses else 0} items)')
    print(f'Priorities:      {"✅ PASS" if all_priorities else "❌ FAIL"} ({len(all_priorities) if all_priorities else 0} items)')
    print(f'Ticket Types:    {"✅ PASS" if ticket_types else "❌ FAIL"} ({len(ticket_types) if ticket_types else 0} items)')
    print(f'SLAs:            {"✅ PASS" if slas else "❌ FAIL"} ({len(slas) if slas else 0} items)')
    print()
    
    success_count = sum([
        1 if statuses else 0,
        1 if all_priorities else 0,
        1 if ticket_types else 0,
        1 if slas else 0
    ])
    
    if success_count == 4:
        print('🎉 ALL TESTS PASSED!')
        print('   The HaloPSA API functions are working correctly.')
        print('   You can now run the setup wizard with confidence.')
        
        # Save results only if --save-local flag is provided
        if save_local:
            try:
                filename = 'halopsa-api-test-results.json'
                
                # Convert sla_priorities_map keys to strings for JSON
                if 'sla_priorities_map' in results:
                    results['sla_priorities_map'] = {
                        str(k): v for k, v in results['sla_priorities_map'].items()
                    }
                
                with open(filename, 'w') as f:
                    json.dump(results, f, indent=2)
                print(f'\n💾 Results saved to: {filename}')
                print('   Includes SLA-to-priorities mapping for easy reference')
            except (IOError, OSError, PermissionError) as e:
                print(f'\n❌ Error saving results to file: {e}')
        else:
            print('\n💡 TIP: Use --save-local flag to save results to JSON file')
            print('   Example: python configure-halopsa-integration.py test-halopsa --save-local')
    elif success_count > 0:
        print(f'⚠️  PARTIAL SUCCESS: {success_count}/4 tests passed')
        print('   Some API endpoints may not be accessible or have issues.')
    else:
        print('❌ ALL TESTS FAILED')
        print('   Check your HaloPSA credentials and API permissions.')
    
    print()


def generate_config_recommendations():
    '''Generate recommended configuration settings for HaloPSA integration'''
    print('🔧 HaloPSA Integration - Configuration Generator')
    print('=' * 70)
    print('This tool will analyze your HaloPSA instance and generate')
    print('recommended configuration settings for automated setup.')
    print()
    
    # Check if configuration has been edited
    if HALOPSA_CLIENT_ID == 'your-halopsa-client-id-here':
        print('❌ ERROR: Please edit the CONFIGURATION section at the top of this script!')
        print('   Update HALOPSA_CLIENT_ID, HALOPSA_CLIENT_SECRET, etc.')
        sys.exit(1)
    
    print('📝 Connecting to HaloPSA...')
    api = HaloPSAAPI(
        client_id=HALOPSA_CLIENT_ID,
        client_secret=HALOPSA_CLIENT_SECRET,
        auth_server=HALOPSA_AUTH_SERVER,
        api_server=HALOPSA_API_SERVER
    )
    
    if not api.authenticate():
        print('❌ Authentication failed!')
        sys.exit(1)
    
    print('✅ Connected to HaloPSA\n')
    
    # Fetch all options
    print('📋 Fetching configuration options...')
    statuses = api.get_statuses()
    priorities = api.get_priorities()
    ticket_types = api.get_ticket_types()
    slas = api.get_slas()
    
    if not all([statuses, priorities, ticket_types, slas]):
        print('❌ Failed to fetch all required options')
        sys.exit(1)
    
    print('✅ Retrieved all configuration options\n')
    
    # Display all options for user to choose from
    print('=' * 70)
    print('📋 CONFIGURATION BUILDER')
    print('=' * 70)
    print()
    print('Review the options below and note the IDs you want to use.')
    print('Then run the auto-setup command with your selections.')
    print()
    
    # Display ticket types grouped by team
    print('=' * 70)
    print('1️⃣  TICKET TYPES')
    print('=' * 70)
    display_ticket_types_by_team(ticket_types)
    
    # Display SLAs with their priorities
    print('\n' + '=' * 70)
    print('2️⃣  SLAs AND THEIR PRIORITIES')
    print('=' * 70)
    sla_priorities_map = display_slas_with_priorities(api)
    
    # Display statuses
    print('\n' + '=' * 70)
    print('3️⃣  STATUSES')
    print('=' * 70)
    display_halopsa_options(statuses, 'Statuses')
    
    # Generate example command
    print('\n' + '=' * 70)
    print('🚀 AUTO-SETUP COMMAND')
    print('=' * 70)
    print()
    print('Run this command with your selected values:')
    print()
    print('  python configure-halopsa-integration.py auto-setup \\')
    print('    --ticket-type <TICKET_TYPE_ID> \\')
    print('    --sla <SLA_ID> \\')
    print('    --severities <INFO_STATUS>,<INFO_PRIORITY>,<WARNING_STATUS>,<WARNING_PRIORITY>,<ERROR_STATUS>,<ERROR_PRIORITY>,<CRITICAL_STATUS>,<CRITICAL_PRIORITY>')
    print()
    print('📝 Example with actual values:')
    print()
    
    # Find recommended values
    alert_type = next((t for t in ticket_types if 'alert' in t['name'].lower()), None)
    incident_type = next((t for t in ticket_types if 'incident' in t['name'].lower()), None)
    recommended_type = alert_type or incident_type or ticket_types[0]
    recommended_sla = slas[0] if slas else None
    
    # Get priorities for recommended SLA
    if recommended_sla:
        sla_priorities = api.get_priorities(sla_id=recommended_sla['id'])
    else:
        sla_priorities = priorities
    
    # Sort by ID (assuming lower = higher priority)
    sorted_priorities = sorted(sla_priorities, key=lambda x: x['id'])
    
    # Recommend priority mapping
    priority_map = {
        'critical': sorted_priorities[0]['id'] if len(sorted_priorities) > 0 else 1,
        'error': sorted_priorities[1]['id'] if len(sorted_priorities) > 1 else 2,
        'warning': sorted_priorities[2]['id'] if len(sorted_priorities) > 2 else 3,
        'info': sorted_priorities[-1]['id'] if len(sorted_priorities) > 0 else 4,
    }
    
    # Find "New" status or use first
    new_status = next((s for s in statuses if 'new' in s['name'].lower()), None)
    status_id = new_status['id'] if new_status else statuses[0]['id']
    
    print(f'  python configure-halopsa-integration.py auto-setup \\')
    print(f'    --ticket-type {recommended_type["id"]} \\')
    print(f'    --sla {recommended_sla["id"] if recommended_sla else 1} \\')
    print(f'    --severities {status_id},{priority_map["info"]},{status_id},{priority_map["warning"]},{status_id},{priority_map["error"]},{status_id},{priority_map["critical"]}')
    print()
    print('💡 This example uses:')
    print(f'   • Ticket Type: {recommended_type["name"]} (ID: {recommended_type["id"]})')
    if recommended_sla:
        print(f'   • SLA: {recommended_sla["name"]} (ID: {recommended_sla["id"]})')
    print(f'   • All severities use Status ID {status_id} (New)')
    print(f'   • Info → Priority {priority_map["info"]} ({next((p["name"] for p in sorted_priorities if p["id"] == priority_map["info"]), "Unknown")})')
    print(f'   • Warning → Priority {priority_map["warning"]} ({next((p["name"] for p in sorted_priorities if p["id"] == priority_map["warning"]), "Unknown")})')
    print(f'   • Error → Priority {priority_map["error"]} ({next((p["name"] for p in sorted_priorities if p["id"] == priority_map["error"]), "Unknown")})')
    print(f'   • Critical → Priority {priority_map["critical"]} ({next((p["name"] for p in sorted_priorities if p["id"] == priority_map["critical"]), "Unknown")})')
    print()
    print('📝 Severities format: <info_status>,<info_priority>,<warning_status>,<warning_priority>,<error_status>,<error_priority>,<critical_status>,<critical_priority>')
    print()
    print('=' * 70)
    print('⚙️  OPTIONAL: DEVICE TYPE OVERRIDES')
    print('=' * 70)
    print()
    print('To escalate priorities for servers, add:')
    print('  --server-overrides <WARNING_PRIORITY>,<ERROR_PRIORITY>,<CRITICAL_PRIORITY>')
    print()
    print('Example (escalate warnings/errors/critical on servers):')
    print(f'  --server-overrides {priority_map["warning"]},{priority_map["error"]},{priority_map["critical"]}')
    print()
    print('To customize workstation priorities, add:')
    print('  --workstation-overrides <WARNING_PRIORITY>,<ERROR_PRIORITY>,<CRITICAL_PRIORITY>')
    print()
    
    # Save config to file for reference
    config_dict = {
        "tickettype_id": recommended_type["id"],
        "sla_id": recommended_sla["id"] if recommended_sla else None,
        "severity_mappings": {
            "info": {"status_id": status_id, "priority_id": priority_map["info"]},
            "warning": {"status_id": status_id, "priority_id": priority_map["warning"]},
            "error": {"status_id": status_id, "priority_id": priority_map["error"]},
            "critical": {"status_id": status_id, "priority_id": priority_map["critical"]}
        }
    }
    
    config_filename = 'recommended-ticket-defaults.json'
    with open(config_filename, 'w') as f:
        json.dump(config_dict, f, indent=2)
    
    print('=' * 70)
    print('💾 Reference configuration saved to: recommended-ticket-defaults.json')
    print('=' * 70)
    print()


def auto_setup():
    '''
    Automated setup using command-line arguments (for Tactical RMM script manager)
    No interactive prompts - all configuration via arguments
    '''
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Automated HaloPSA integration setup (non-interactive)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  # Basic setup with ticket type, SLA, and severity mappings
  python configure-halopsa-integration.py auto-setup \\
    --ticket-type 21 \\
    --sla 1 \\
    --severities 1,3,1,3,1,2,1,1

  # With server overrides (escalate server alerts)
  python configure-halopsa-integration.py auto-setup \\
    --ticket-type 21 \\
    --sla 1 \\
    --severities 1,3,1,3,1,2,1,1 \\
    --server-overrides 2,1,1

Severities format:
  <info_status>,<info_priority>,<warning_status>,<warning_priority>,<error_status>,<error_priority>,<critical_status>,<critical_priority>

Device overrides format:
  <warning_priority>,<error_priority>,<critical_priority>
  (info is not typically overridden)
        '''
    )
    
    parser.add_argument('--ticket-type', type=int, required=True,
                       help='Ticket type ID to use for alerts')
    parser.add_argument('--sla', type=int, required=True,
                       help='SLA ID to apply to tickets')
    parser.add_argument('--severities', type=str, required=True,
                       help='Comma-separated: info_status,info_priority,warning_status,warning_priority,error_status,error_priority,critical_status,critical_priority')
    parser.add_argument('--server-overrides', type=str,
                       help='Optional: Comma-separated server priority overrides: warning_priority,error_priority,critical_priority')
    parser.add_argument('--workstation-overrides', type=str,
                       help='Optional: Comma-separated workstation priority overrides: warning_priority,error_priority,critical_priority')
    parser.add_argument('--tactical-url', type=str,
                       help='Tactical RMM API URL (if not using hardcoded config)')
    parser.add_argument('--tactical-key', type=str,
                       help='Tactical RMM API Key (if not using hardcoded config)')
    
    args = parser.parse_args(sys.argv[2:])  # Skip script name and command
    
    print('🤖 HaloPSA Integration - Automated Setup')
    print('=' * 70)
    print('Running non-interactive setup with provided arguments...')
    print()
    
    # Parse severities
    try:
        sev_parts = args.severities.split(',')
        if len(sev_parts) != 8:
            print('❌ ERROR: --severities must have exactly 8 values')
            print('   Format: info_status,info_priority,warning_status,warning_priority,error_status,error_priority,critical_status,critical_priority')
            sys.exit(1)
        
        severity_mappings = {
            'info': {
                'status_id': int(sev_parts[0]),
                'priority_id': int(sev_parts[1])
            },
            'warning': {
                'status_id': int(sev_parts[2]),
                'priority_id': int(sev_parts[3])
            },
            'error': {
                'status_id': int(sev_parts[4]),
                'priority_id': int(sev_parts[5])
            },
            'critical': {
                'status_id': int(sev_parts[6]),
                'priority_id': int(sev_parts[7])
            }
        }
    except (ValueError, IndexError) as e:
        print(f'❌ ERROR: Invalid --severities format: {e}')
        sys.exit(1)
    
    # Parse device type overrides
    device_type_overrides = {}
    
    if args.server_overrides:
        try:
            override_parts = args.server_overrides.split(',')
            if len(override_parts) != 3:
                print('❌ ERROR: --server-overrides must have exactly 3 values')
                print('   Format: warning_priority,error_priority,critical_priority')
                sys.exit(1)
            
            device_type_overrides['server'] = {
                'warning': {'priority_id': int(override_parts[0])},
                'error': {'priority_id': int(override_parts[1])},
                'critical': {'priority_id': int(override_parts[2])}
            }
        except (ValueError, IndexError) as e:
            print(f'❌ ERROR: Invalid --server-overrides format: {e}')
            sys.exit(1)
    
    if args.workstation_overrides:
        try:
            override_parts = args.workstation_overrides.split(',')
            if len(override_parts) != 3:
                print('❌ ERROR: --workstation-overrides must have exactly 3 values')
                print('   Format: warning_priority,error_priority,critical_priority')
                sys.exit(1)
            
            device_type_overrides['workstation'] = {
                'warning': {'priority_id': int(override_parts[0])},
                'error': {'priority_id': int(override_parts[1])},
                'critical': {'priority_id': int(override_parts[2])}
            }
        except (ValueError, IndexError) as e:
            print(f'❌ ERROR: Invalid --workstation-overrides format: {e}')
            sys.exit(1)
    
    # Build ticket defaults
    ticket_defaults = {
        'tickettype_id': args.ticket_type,
        'sla_id': args.sla,
        'severity_mappings': severity_mappings
    }
    
    if device_type_overrides:
        ticket_defaults['device_type_overrides'] = device_type_overrides
    
    print('📋 Configuration Summary:')
    print(f'   Ticket Type ID: {args.ticket_type}')
    print(f'   SLA ID: {args.sla}')
    print(f'   Severity Mappings:')
    print(f'      Info     → Status {severity_mappings["info"]["status_id"]}, Priority {severity_mappings["info"]["priority_id"]}')
    print(f'      Warning  → Status {severity_mappings["warning"]["status_id"]}, Priority {severity_mappings["warning"]["priority_id"]}')
    print(f'      Error    → Status {severity_mappings["error"]["status_id"]}, Priority {severity_mappings["error"]["priority_id"]}')
    print(f'      Critical → Status {severity_mappings["critical"]["status_id"]}, Priority {severity_mappings["critical"]["priority_id"]}')
    
    if device_type_overrides:
        print(f'   Device Type Overrides:')
        for dtype, overrides in device_type_overrides.items():
            print(f'      {dtype.upper()}:')
            for severity, override in overrides.items():
                print(f'         {severity} → Priority {override["priority_id"]}')
    
    print()
    
    # Use provided credentials or hardcoded ones
    tactical_url = args.tactical_url if args.tactical_url else TACTICAL_API_URL
    tactical_key = args.tactical_key if args.tactical_key else TACTICAL_API_KEY
    
    if tactical_url == 'your-tactical-rmm-api-url-here' or tactical_key == 'your-tactical-rmm-api-key-here':
        print('❌ ERROR: Tactical RMM credentials not configured!')
        print('   Either edit the script configuration or provide --tactical-url and --tactical-key')
        sys.exit(1)
    
    if HALOPSA_CLIENT_ID == 'your-halopsa-client-id-here':
        print('❌ ERROR: HaloPSA credentials not configured!')
        print('   Edit the CONFIGURATION section at the top of this script')
        sys.exit(1)
    
    # Generate keys
    print('🔑 Generating encryption key...')
    json_encryption_key = SecurityManager.generate_encryption_key()
    print(f'✅ Generated encryption key')
    print()
    
    # Build HaloPSA config
    halopsa_config = {
        'halopsa_client_id': HALOPSA_CLIENT_ID,
        'halopsa_client_secret': HALOPSA_CLIENT_SECRET,
        'halopsa_auth_server': HALOPSA_AUTH_SERVER,
        'halopsa_api_server': HALOPSA_API_SERVER
    }
    
    # Build Tactical config
    tactical_config = {
        'tactical_api_url': tactical_url,
        'tactical_api_key': tactical_key
    }
    
    # Encrypt credentials
    print('🔐 Encrypting credentials...')
    encrypted_credentials_json = encrypt_credentials(
        halopsa_config,
        tactical_config,
        json_encryption_key,
        ticket_defaults
    )
    
    # Save locally
    print('💾 Saving configuration locally...')
    save_configuration_locally(json_encryption_key, encrypted_credentials_json)
    print()
    
    # Upload to Tactical RMM
    print('☁️  Uploading to Tactical RMM...')
    tactical_api = TacticalRMMAPI(tactical_url, tactical_key)
    upload_success = upload_keys_to_tactical(json_encryption_key, encrypted_credentials_json, tactical_api)
    print()
    
    if upload_success:
        print('=' * 70)
        print('✅ AUTO-SETUP COMPLETE!')
        print('=' * 70)
        print('\n🎉 SUCCESS! Configuration uploaded to Tactical RMM.')
        print('\n🎯 Next Steps:')
        print('   1. ✅ Global keys configured')
        print('   2. ⚠️  Setup custom fields: python configure-halopsa-integration.py setup-fields')
        print('   3. Deploy tactical-halopsa-tickets-integration.py v2.1')
        print('   4. Update alert template with script arguments')
        print('   5. Test with a single agent')
    else:
        print('=' * 70)
        print('⚠️  AUTO-SETUP PARTIAL')
        print('=' * 70)
        print('\nConfiguration created but upload failed.')
        print('See manual instructions above.')
        sys.exit(1)


def migration_status():
    '''
    Check migration status after key rotation
    
    This command helps determine when json_encryption_key_prev
    can be safely removed by checking if it still exists and providing
    guidance on monitoring migration progress.
    '''
    print('=' * 70)
    print('🔍 ENCRYPTION KEY MIGRATION STATUS')
    print('=' * 70)
    print()
    
    # Initialize Tactical API
    print('[Step 1] Connecting to Tactical RMM...')
    tactical_api = TacticalRMMAPI(TACTICAL_API_URL, TACTICAL_API_KEY)
    
    if not tactical_api.validate_connection():
        print('❌ Cannot connect to Tactical RMM. Check your credentials.')
        return
    
    print('✅ Connected to Tactical RMM')
    print()
    
    # Check for current and previous keys
    print('[Step 2] Checking encryption keys...')
    
    current_key_exists, current_key_data = tactical_api.check_global_key_exists('json_encryption_key')
    previous_key_exists, previous_key_data = tactical_api.check_global_key_exists('json_encryption_key_prev')
    
    if not current_key_exists:
        print('❌ No current encryption key found!')
        print('   Run setup to create encryption keys.')
        return
    
    current_key = current_key_data.get('value')
    print(f'✅ Current encryption key: {current_key[:20]}...')
    
    if previous_key_exists and previous_key_data:
        previous_key = previous_key_data.get('value')
        print(f'✅ Previous encryption key: {previous_key[:20]}...')
        print()
        print('📊 MIGRATION STATUS: IN PROGRESS')
        print('=' * 70)
        print()
        print('🔄 Lazy migration is ACTIVE')
        print('   • Previous key exists as fallback')
        print('   • Agents using old key will be migrated automatically')
        print('   • Migration happens on first access after key rotation')
        print()
        print('📋 MONITORING MIGRATION PROGRESS:')
        print('-' * 70)
        print('1. Check integration script logs for migration events:')
        print('   Look for: 🔄 [MIGRATION] Agent metadata encrypted with old key')
        print('   Look for: ✅ [MIGRATION] Agent XXX: Metadata re-encrypted')
        print()
        print('2. Monitor for 24-48 hours to ensure all agents check in')
        print()
        print('3. When migration log entries stop appearing:')
        print('   → All active agents have been migrated')
        print('   → Previous key can be safely removed')
        print()
        print('⚠️  REMOVING PREVIOUS KEY:')
        print('-' * 70)
        print('Only remove the previous key when:')
        print('  ✓ No migration log entries for 24-48 hours')
        print('  ✓ All critical agents have checked in')
        print('  ✓ You have backup file with old key')
        print()
        print('To remove previous key:')
        print('  python configure-halopsa-integration.py delete-key json_encryption_key_prev')
        print()
        print('💡 TIP: Keep backup file forever for disaster recovery')
        print('   Backup files contain both old and new keys')
        
    else:
        print('ℹ️  No previous encryption key found')
        print()
        print('📊 MIGRATION STATUS: NOT APPLICABLE')
        print('=' * 70)
        print()
        print('✅ No migration in progress')
        print('   • Only current encryption key exists')
        print('   • No lazy migration active')
        print()
        print('This means either:')
        print('  1. No key rotation has been performed yet')
        print('  2. Migration completed and previous key was removed')
        print('  3. Fresh installation with no migration needed')
        print()
        print('🔄 TO ROTATE KEYS:')
        print('-' * 70)
        print('Run: python configure-halopsa-integration.py rotate-keys')
        print()
        print('This will:')
        print('  • Store current key as json_encryption_key_prev')
        print('  • Generate new encryption key')
        print('  • Enable lazy migration for gradual agent update')
    
    print()
    print('=' * 70)


def upgrade_config():
    '''
    Upgrade existing configuration to latest version
    
    This function checks the current configuration version and applies
    necessary upgrades to bring it up to the latest version.
    
    Supported upgrades:
    - v2.1.0 → v2.1.1: Add json_encryption_key_prev (lazy migration support)
    - v2.1.x/v2.2.0 → v2.2.1: Upload templates to global keystore, add agent links
    
    Each upgrade automatically updates the config version when complete.
    '''
    print('=' * 70)
    print('🔄 CONFIGURATION UPGRADE UTILITY')
    print('=' * 70)
    print()
    print(f'Target Version: {CONFIG_VERSION}')
    print()
    
    # Initialize Tactical API
    print('[Step 1] Connecting to Tactical RMM...')
    tactical_api = TacticalRMMAPI(TACTICAL_API_URL, TACTICAL_API_KEY)
    
    if not tactical_api.validate_connection():
        print('❌ Cannot connect to Tactical RMM. Check your credentials.')
        return
    
    print('✅ Connected to Tactical RMM')
    print()
    
    # Check current configuration version
    print('[Step 2] Checking current configuration version...')
    
    # Try to get config to determine version
    config_exists, config_data = tactical_api.check_global_key_exists('halopsa_config_json')
    
    if not config_exists or not config_data:
        print('❌ No existing configuration found!')
        print('   Run setup first to create initial configuration.')
        return
    
    # Get encryption key
    key_exists, key_data = tactical_api.check_global_key_exists('json_encryption_key')
    if not key_exists or not key_data:
        print('❌ No encryption key found!')
        return
    
    json_key = key_data.get('value')
    encrypted_config = config_data.get('value')
    
    try:
        # Decrypt config to check version
        decrypted_config = decrypt_credentials(encrypted_config, json_key)
        current_version = decrypted_config.get('version', '2.1.0')
        print(f'✅ Current configuration version: {current_version}')
    except Exception as e:
        print(f'❌ Failed to decrypt configuration: {e}')
        return
    
    print()
    
    # Check if upgrade needed
    if current_version == CONFIG_VERSION:
        print('✅ Configuration is already up to date!')
        print(f'   Version {CONFIG_VERSION}: {CONFIG_VERSION_HISTORY.get(CONFIG_VERSION, "Current version")}')
        return
    
    print('📋 Upgrade Path:')
    print(f'   From: {current_version}')
    print(f'   To:   {CONFIG_VERSION}')
    print()
    
    # Perform upgrades based on current version
    if current_version == '2.1.0' and CONFIG_VERSION >= '2.1.1':
        print('=' * 70)
        print('🔧 UPGRADE: v2.1.0 → v2.1.1')
        print('=' * 70)
        print()
        print('Changes:')
        print('  • Add json_encryption_key_prev for lazy migration support')
        print()
        
        proceed = input('Proceed with upgrade? (yes/no): ').strip().lower()
        if proceed != 'yes':
            print('❌ Upgrade cancelled.')
            return
        
        print()
        print('[Upgrade] Adding json_encryption_key_prev...')
        
        # Check if previous key already exists
        prev_exists, _ = tactical_api.check_global_key_exists('json_encryption_key_prev')
        
        if prev_exists:
            print('ℹ️  json_encryption_key_prev already exists (skipping)')
        else:
            # Create previous key as copy of current key (for initial setup)
            # This ensures the fallback mechanism works even if no rotation has occurred
            print('  Creating json_encryption_key_prev (copy of current key)...')
            success = tactical_api.create_or_update_global_key(
                'json_encryption_key_prev',
                json_key,
                'Previous encryption key for lazy migration (initialized same as current)'
            )
            
            if success:
                print('  ✅ json_encryption_key_prev created')
                print('  💡 Note: Previous key initialized same as current key')
                print('     This enables lazy migration support for future key rotations')
            else:
                print('  ❌ Failed to create json_encryption_key_prev')
                return
        
        # Update config version
        print()
        print('[Upgrade] Updating configuration version to 2.1.1...')
        decrypted_config['version'] = '2.1.1'
        decrypted_config['upgraded_at'] = datetime.now().isoformat()
        
        try:
            # Re-encrypt config with updated version
            config_json_string = json.dumps(decrypted_config, indent=2)
            new_encrypted_config = SecurityManager.encrypt_credential(config_json_string, json_key)
            
            # Upload updated config
            success = tactical_api.create_or_update_global_key(
                'halopsa_config_json',
                new_encrypted_config,
                'Encrypted HaloPSA configuration (v2.1.1+)'
            )
            
            if success:
                print('  ✅ Configuration version updated to 2.1.1')
            else:
                print('  ❌ Failed to update configuration version')
                return
        except Exception as e:
            print(f'  ❌ Failed to update configuration: {e}')
            return
        
        print()
        print('=' * 70)
        print('✅ UPGRADE COMPLETE: v2.1.0 → v2.1.1')
        print('=' * 70)
        print()
        print('📋 Summary:')
        print('  • json_encryption_key_prev: Created')
        print('  • Configuration version: Updated to 2.1.1')
        print('  • Lazy migration: Enabled')
        print()
        print('🎯 Next Steps:')
        print('  1. Update tactical-halopsa-tickets-integration.py to v2.1.1')
        print('  2. Test with: python configure-halopsa-integration.py migration-status')
        print('  3. Ready for future key rotations with lazy migration')
        
        # Update current_version for next upgrade step
        current_version = '2.1.1'
    
    # Upgrade v2.1.x/v2.2.0 → v2.2.1
    if current_version in ['2.1.1', '2.1.2', '2.2.0'] and CONFIG_VERSION >= '2.2.1':
        print()
        print('=' * 70)
        print(f'🔧 UPGRADE: {current_version} → v2.2.1')
        print('=' * 70)
        print()
        print('Changes:')
        print('  • Templates moved to global keystore (halopsa_template_*)')
        print('  • Agent links added to all ticket templates')
        print('  • Template management via configure script')
        print()
        
        proceed = input('Proceed with upgrade? (yes/no): ').strip().lower()
        if proceed != 'yes':
            print('❌ Upgrade cancelled.')
            return
        
        print()
        print('[Upgrade] Uploading templates to global keystore...')
        
        # Get default templates
        templates = get_default_ticket_templates()
        
        # Upload templates
        upload_success = upload_templates_to_tactical(
            TACTICAL_API_URL,
            TACTICAL_API_KEY,
            templates
        )
        
        if not upload_success:
            print('  ⚠️  Some templates failed to upload')
            print('  You can re-upload later with: python configure-halopsa-integration.py upload-templates')
        
        # Update config version
        print()
        print('[Upgrade] Updating configuration version to 2.2.1...')
        
        # Re-fetch config in case it was modified
        config_exists, config_data = tactical_api.check_global_key_exists('halopsa_config_json')
        if config_exists and config_data:
            encrypted_config = config_data.get('value')
            try:
                decrypted_config = decrypt_credentials(encrypted_config, json_key)
            except Exception as e:
                print(f'  ❌ Failed to decrypt configuration: {e}')
                return
        
        decrypted_config['version'] = '2.2.1'
        decrypted_config['upgraded_at'] = datetime.now().isoformat()
        
        try:
            # Re-encrypt config with updated version
            config_json_string = json.dumps(decrypted_config, indent=2)
            new_encrypted_config = SecurityManager.encrypt_credential(config_json_string, json_key)
            
            # Upload updated config
            success = tactical_api.create_or_update_global_key(
                'halopsa_config_json',
                new_encrypted_config,
                'HaloPSA Integration v2.2.1 - Encrypted configuration JSON'
            )
            
            if success:
                print('  ✅ Configuration version updated to 2.2.1')
            else:
                print('  ❌ Failed to update configuration version')
                return
        except Exception as e:
            print(f'  ❌ Failed to update configuration: {e}')
            return
        
        print()
        print('=' * 70)
        print(f'✅ UPGRADE COMPLETE: {current_version} → v2.2.1')
        print('=' * 70)
        print()
        print('📋 Summary:')
        print('  • Templates uploaded to global keystore (4 templates)')
        print('  • Configuration version: Updated to 2.2.1')
        print('  • Template management: Enabled')
        print()
        print('🎯 Next Steps:')
        print('  1. Update tactical-halopsa-tickets-integration.py to v2.2.1 in Tactical RMM')
        print('  2. Test ticket creation to verify templates load from keystore')
        print('  3. Update templates anytime with: python configure-halopsa-integration.py upload-templates')
    elif current_version not in ['2.1.0', '2.1.1', '2.1.2', '2.2.0', '2.2.1']:
        print()
        print(f'⚠️  No upgrade path defined from {current_version} to {CONFIG_VERSION}')
        print('   Please contact support or run setup to create new configuration.')
    
    print()
    print('=' * 70)


# =============================================================================
# TEMPLATE UPLOAD COMMAND
# =============================================================================

def upload_templates_command():
    '''
    Upload ticket templates to Tactical RMM global keystore
    '''
    print('\n' + '=' * 70)
    print('📤 UPLOAD TICKET TEMPLATES TO TACTICAL RMM')
    print('=' * 70)
    print()
    
    # Get Tactical RMM credentials
    print('Enter your Tactical RMM API credentials:')
    tactical_url = input('  Tactical RMM URL: ').strip()
    tactical_api_key = input('  Tactical API Key: ').strip()
    
    if not tactical_url or not tactical_api_key:
        print('❌ Tactical RMM credentials required')
        sys.exit(1)
    
    # Get templates
    templates = get_default_ticket_templates()
    
    print(f'\nTemplates to upload:')
    for severity, template_html in templates.items():
        print(f'  • {severity.upper()}: {len(template_html)} characters')
    
    print(f'\nThese templates include:')
    print(f'  • Severity-based color themes (INFO=blue, WARNING=yellow, ERROR=red, CRITICAL=dark red)')
    print(f'  • Device information table')
    print(f'  • Alert details section')
    print(f'  • Direct link to agent in Tactical RMM')
    print(f'  • Recommended actions')
    print()
    
    proceed = input('Upload templates to global keystore? (yes/no): ').strip().lower()
    if proceed not in ['yes', 'y']:
        print('❌ Upload cancelled')
        sys.exit(0)
    
    # Upload templates
    success = upload_templates_to_tactical(tactical_url, tactical_api_key, templates)
    
    if success:
        print()
        print('=' * 70)
        print('✅ TEMPLATES UPLOADED SUCCESSFULLY')
        print('=' * 70)
        print()
        print('Global Keystore Keys Created:')
        print('  • halopsa_template_info')
        print('  • halopsa_template_warning')
        print('  • halopsa_template_error')
        print('  • halopsa_template_critical')
        print()
        print('The integration script will now use these templates from the global')
        print('keystore. You can update them anytime by:')
        print('  1. Editing the templates in Tactical RMM UI')
        print('  2. Or re-running: python configure-halopsa-integration.py upload-templates')
        print()
        print('Templates are loaded in this priority order:')
        print('  1. Global keystore (halopsa_template_*)')
        print('  2. Config JSON (ticket_defaults.templates)')
        print('  3. Hardcoded fallbacks in integration script')
        print()
    else:
        print()
        print('⚠️  Template upload had issues - see messages above')
        print('The integration will fall back to hardcoded templates')
        sys.exit(1)


# =============================================================================
# MAIN
# =============================================================================

def main():
    '''Main entry point'''
    
    if not CRYPTOGRAPHY_AVAILABLE:
        return
    
    # Parse command
    if len(sys.argv) < 2:
        print('HaloPSA Integration v2.1.1 - Configuration Wizard')
        print('=' * 70)
        print('\nInteractive Commands (for manual use):')
        print('  python configure-halopsa-integration.py generate-config # Generate recommended config settings')
        print('  python configure-halopsa-integration.py setup           # Run setup wizard with auto-upload')
        print('  python configure-halopsa-integration.py setup-fields    # Setup custom fields in Tactical RMM')
        print('  python configure-halopsa-integration.py verify-fields   # Verify custom fields exist')
        print('  python configure-halopsa-integration.py test-halopsa [--save-local]  # Test HaloPSA API connection')
        print('  python configure-halopsa-integration.py list            # List global keys in Tactical RMM')
        print('  python configure-halopsa-integration.py check-key       # Check if a specific key exists')
        print('  python configure-halopsa-integration.py update-key      # Update an existing key value')
        print('  python configure-halopsa-integration.py update-cred     # Update credential in JSON config')
        print('  python configure-halopsa-integration.py sync            # Sync keys from config to Tactical')
        print('  python configure-halopsa-integration.py rotate-keys     # Rotate encryption keys')
        print('  python configure-halopsa-integration.py upgrade-config  # Upgrade config to latest version')
        print('  python configure-halopsa-integration.py migration-status # Check key rotation migration status')
        print('  python configure-halopsa-integration.py upload-templates # Upload ticket templates to global keystore')
        print('  python configure-halopsa-integration.py delete          # Delete all HaloPSA keys')
        print('  python configure-halopsa-integration.py validate        # Validate local configuration')
        print('  python configure-halopsa-integration.py test            # Test encryption')
        print()
        print('Automated Commands (for Tactical RMM script manager - no interaction):')
        print('  python configure-halopsa-integration.py auto-setup --ticket-type ID --sla ID --severities X,X,X,X,X,X,X,X')
        print('  python configure-halopsa-integration.py auto-update-cred --credential NAME --value VALUE')
        print('  python configure-halopsa-integration.py auto-sync --tactical-url URL --tactical-key KEY')
        print('  python configure-halopsa-integration.py auto-validate [--test-connections]')
        print('  python configure-halopsa-integration.py auto-validate-remote --tactical-url URL --tactical-key KEY')
        print('  python configure-halopsa-integration.py auto-show-config --tactical-url URL --tactical-key KEY')
        print()
        print('Use --help with any command for full argument list')
        print('  Example: python configure-halopsa-integration.py auto-setup --help')
        print()
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == 'generate-config':
        generate_config_recommendations()
    elif command == 'auto-setup':
        auto_setup()
    elif command == 'setup':
        run_setup_wizard()
    elif command == 'setup-fields':
        setup_custom_fields()
    elif command == 'verify-fields':
        verify_custom_fields()
    elif command == 'test-halopsa':
        test_halopsa_api()
    elif command == 'list':
        list_global_keys()
    elif command == 'check-key':
        check_key()
    elif command == 'update-key':
        update_key()
    elif command == 'update-cred' or command == 'update-credential':
        update_credential()
    elif command == 'auto-update-cred':
        auto_update_credential()
    elif command == 'sync':
        sync_keys()
    elif command == 'auto-sync':
        auto_sync()
    elif command == 'rotate-keys':
        rotate_keys()
    elif command == 'upgrade-config':
        upgrade_config()
    elif command == 'upload-templates':
        upload_templates_command()
    elif command == 'delete':
        delete_keys()
    elif command == 'validate':
        validate_configuration()
    elif command == 'migration-status':
        migration_status()
    elif command == 'auto-validate':
        auto_validate()
    elif command == 'auto-validate-remote':
        auto_validate_remote()
    elif command == 'auto-show-config':
        auto_show_config()
    elif command == 'test':
        test_encryption()
    else:
        print(f'❌ Unknown command: {command}')
        print('\nInteractive: generate-config, setup, setup-fields, verify-fields, test-halopsa, list, check-key, update-key, update-cred, sync, rotate-keys, upgrade-config, upload-templates, migration-status, delete, validate, test')
        print('Automated: auto-update-cred, auto-sync, auto-validate, auto-validate-remote, auto-show-config')
        sys.exit(1)


if __name__ == '__main__':
    main()

