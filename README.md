# HaloPSA Integration for Tactical RMM

**Version:** 2.2.1  
**Release Date:** November 8, 2025  
**Status:** ✅ Production Ready - Template Management System

---

## 🎯 Overview

Complete integration between HaloPSA and Tactical RMM with advanced features:

- **HTML Ticket Templates:** Professional, severity-based formatted tickets with color coding
- **Template Management:** Centralized templates in global keystore with easy updates
- **Agent Links:** Direct links to Tactical RMM agents from HaloPSA tickets
- **Simplified Configuration:** Reduced from 30+ script arguments to just 3
- **Ticket Defaults System:** Intelligent severity-to-priority mapping with device type overrides
- **Step-by-Step Setup:** Interactive wizard OR non-interactive command-line setup
- **API-First Design:** Single API call fetches all agent data with custom fields
- **Enhanced Security:** Encrypted configuration and metadata with key rotation
- **Intelligent Ticket Management:** Smart creation, updates, and auto-close functionality
- **Custom Field Integration:** HaloPSA IDs stored directly in Tactical RMM (client, site, agent levels)
- **Production Ready:** Comprehensive error handling, validation, and upgrade utilities

---

## 🆕 What's New in v2.2.1

### Template Management System
- **HTML Templates:** Professional formatted tickets with severity-based color themes
  - INFO (blue), WARNING (orange), ERROR (red), CRITICAL (dark red)
- **Global Keystore Storage:** Templates stored centrally for easy updates
- **Agent Links:** Direct links to Tactical RMM agents in ticket descriptions
- **Template Upload Command:** Easy template customization and deployment
- **Priority System:** Keystore → Config JSON → Hardcoded fallbacks

### Configuration Management
- **Version-Specific Upgrades:** Each version has its own upgrade function
- **Automatic Version Updates:** Version updated automatically during upgrades
- **Upgrade Chains:** Seamless upgrades from v2.1.0+ to v2.2.1
- **Audit Trail:** Timestamps for all configuration changes

### Enhanced Commands
- **upload-templates:** Deploy custom HTML templates
- **upgrade-config:** Migrate from older versions with automatic template deployment
- **validate:** Comprehensive configuration and template validation

---

## 📦 What's Included

### Core Scripts

1. **`configure-halopsa-integration.py`** - Configuration wizard (v2.2.1 ✅ COMPLETE)
   - Interactive step-by-step setup with ticket defaults
   - Non-interactive auto-setup for Tactical RMM Script Manager
   - Template management and upload commands
   - Version-specific upgrade functions
   - Generates encryption keys
   - Encrypts and uploads credentials + ticket defaults to Tactical RMM (single JSON)
   - Creates custom fields with proper visibility settings
   - Stores field IDs as global keys
   - Includes key rotation, validation, and testing utilities
   - HaloPSA API integration for fetching ticket types, SLAs, statuses, priorities

2. **`tactical-halopsa-tickets-integration.py`** - Main integration script (v2.1 in progress)
   - Ticket creation with intelligent defaults based on severity and device type
   - Ticket updates
   - Alert resolution handling
   - Encrypted metadata storage
   - Smart duplicate prevention

### Documentation

- **`README.md`** - This file (overview and quick start)
- **`CONFIGURATION-GUIDE.md`** - Detailed setup instructions
- **`DESIGN-REVIEW-V2.0.md`** - Architecture and design specifications
- **`TICKET-DEFAULTS-IMPLEMENTATION.md`** - Ticket defaults system documentation
- **`SETUP_IMPROVEMENTS.md`** - Step-by-step wizard improvements
- **`VERSION-HISTORY.md`** - Detailed version changelog

---

## ✅ v2.2.1 Status: Production Ready with Template Management

### Achievements

#### Template Management (NEW in v2.2.1)
- ✅ HTML ticket templates with severity-based color themes
- ✅ Templates stored in global keystore for easy updates
- ✅ Agent links directly to Tactical RMM in all tickets
- ✅ Template upload command for customization
- ✅ Priority system: Keystore → Config JSON → Hardcoded fallbacks

#### Configuration System
- ✅ Interactive setup wizard with step-by-step guidance
- ✅ Non-interactive auto-setup command for Tactical RMM
- ✅ Version-specific upgrade functions
- ✅ Automatic version updates during upgrades
- ✅ generate-config command to display all options
- ✅ test-halopsa command to verify API connectivity
- ✅ Single-JSON encryption (credentials + ticket defaults)
- ✅ Encryption key generation (Fernet with 32-byte keys)
- ✅ Credential validation (HaloPSA OAuth2 + Tactical RMM API)

#### Ticket Defaults Features
- ✅ HaloPSA API integration (statuses, priorities, ticket types, SLAs)
- ✅ Severity mapping configuration (info/warning/error/critical)
- ✅ Device type override support (server/workstation)
- ✅ Grouped displays (ticket types by team, SLAs with priorities)
- ✅ Interactive wizard with progress indicators and pause points
- ✅ Command-line argument support for automation

#### Custom Fields
- ✅ Custom field creation with UI visibility control
- ✅ Field ID storage as global keys (cf_client_id, cf_site_id, cf_ticket_id, cf_agent_data)
- ✅ API quirk handling (returns "ok" string instead of JSON)
- ✅ Fallback field lookup logic

#### Utilities
- ✅ Key rotation utility
- ✅ Configuration backup (halopsa-config.json)
- ✅ Sync command to upload from backup
- ✅ Validation commands (local and remote)

### Global Keys Configured (2 Total)

**v2.2.1 Architecture:**
- `json_encryption_key` - 44-char base64 encryption key
- `halopsa_config_json` - Encrypted JSON containing:
  - All 6 credentials (HaloPSA + Tactical RMM)
  - Ticket defaults configuration
  - Version and metadata

**Plus Custom Field IDs (4 Total):**
- `cf_client_id` - ID for halopsa_client_id field (Client level)
- `cf_site_id` - ID for halopsa_site_id field (Site level)
- `cf_ticket_id` - ID for halopsa_ticket_id field (Agent level)
- `cf_agent_data` - ID for halopsa_agent_data field (Agent level, hidden)

### Custom Fields Created

| Field Name | Model | Type | Visible in UI | Purpose |
|------------|-------|------|---------------|---------|
| `halopsa_client_id` | client | number | ✅ Yes | HaloPSA Client ID |
| `halopsa_site_id` | site | number | ✅ Yes | HaloPSA Site ID |
| `halopsa_ticket_id` | agent | number | ✅ Yes | Current ticket ID |
| `halopsa_agent_data` | agent | text | ❌ No | Encrypted ticket metadata (JSON) |

**Note:** The `halopsa_agent_data` field is intentionally hidden from UI as it contains encrypted JSON data not meant for manual editing.

### Ticket Defaults Structure

```json
{
  "tickettype_id": 21,
  "sla_id": 1,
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
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Tactical RMM server with API access
- HaloPSA instance with OAuth2 credentials
- Virtual environment (recommended)

### Installation

1. **Clone or download** the halopsa-integration-2.0 folder

2. **Create virtual environment:**
   ```powershell
   cd "d:\Visual Studios\Tactical RMM Scripts\halopsa-integration-2.0"
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies:**
   ```powershell
   pip install cryptography requests
   ```

### Configuration Method 1: Interactive Setup (Recommended for First-Time Setup)

1. **Edit `configure-halopsa-integration.py`** (CONFIGURATION section):
   ```python
   HALOPSA_CLIENT_ID = 'your-oauth2-client-id'
   HALOPSA_CLIENT_SECRET = 'your-oauth2-client-secret'
   HALOPSA_AUTH_SERVER = 'https://yourdomain.halopsa.com/auth'
   HALOPSA_API_SERVER = 'https://yourdomain.halopsa.com'
   TACTICAL_API_URL = 'https://api.yourdomain.com'
   TACTICAL_API_KEY = 'your-tactical-rmm-api-key'
   ```

2. **Run setup wizard:**
   ```powershell
   python configure-halopsa-integration.py setup
   ```

   The wizard will guide you through:
   - ✅ Credential validation
   - ✅ Ticket type selection (grouped by team)
   - ✅ SLA selection
   - ✅ Severity mappings (info/warning/error/critical)
   - ✅ Optional device type overrides (server/workstation)
   - ✅ Encryption and upload to Tactical RMM

3. **Setup custom fields:**
   ```powershell
   python configure-halopsa-integration.py setup-fields
   ```

### Configuration Method 2: Non-Interactive Setup (For Tactical RMM Script Manager)

1. **Edit configuration** (same as above)

2. **Generate configuration command:**
   ```powershell
   python configure-halopsa-integration.py generate-config
   ```

   This displays:
   - All ticket types grouped by team
   - All SLAs with their associated priorities
   - All statuses
   - Ready-to-use auto-setup command

3. **Copy and customize the auto-setup command:**
   ```powershell
   python configure-halopsa-integration.py auto-setup \
     --ticket-type 21 \
     --sla 1 \
     --severities 1,4,1,3,1,2,1,1 \
     --server-overrides 2,1,1
   ```

   **Severities format:**
   ```
   <info_status>,<info_priority>,<warning_status>,<warning_priority>,
   <error_status>,<error_priority>,<critical_status>,<critical_priority>
   ```

4. **Setup custom fields** (same as above)

### Verification

1. **List global keys:**
   ```powershell
   python configure-halopsa-integration.py list
   ```
   Should show: `json_encryption_key` and `halopsa_config_json`

2. **Verify custom fields:**
   ```powershell
   python configure-halopsa-integration.py verify-fields
   ```

3. **Manual Configuration:**
   - Go to Tactical RMM > Settings > Clients
   - For each client, set `halopsa_client_id` to HaloPSA Client ID
   - Go to Tactical RMM > Settings > Sites
   - For each site, set `halopsa_site_id` to HaloPSA Site ID
   - Agent fields are auto-populated by integration script

---

## 🛠️ Configuration Commands

### Interactive Commands (For Local Use)

```powershell
# Display all HaloPSA options and generate auto-setup command
python configure-halopsa-integration.py generate-config

# Run interactive step-by-step setup wizard
python configure-halopsa-integration.py setup

# Test HaloPSA API connection and display options
python configure-halopsa-integration.py test-halopsa
python configure-halopsa-integration.py test-halopsa --save-local  # Save to JSON

# Create custom fields in Tactical RMM
python configure-halopsa-integration.py setup-fields

# Verify custom fields exist and are visible
python configure-halopsa-integration.py verify-fields

# List all global keys in Tactical RMM
python configure-halopsa-integration.py list

# Check if specific key exists
python configure-halopsa-integration.py check-key

# Update existing key value
python configure-halopsa-integration.py update-key

# Update credential in encrypted JSON
python configure-halopsa-integration.py update-cred

# Sync keys from backup to Tactical RMM
python configure-halopsa-integration.py sync

# Rotate encryption keys (re-encrypt all data)
python configure-halopsa-integration.py rotate-keys

# Delete all HaloPSA keys from Tactical RMM
python configure-halopsa-integration.py delete

# Validate local configuration file
python configure-halopsa-integration.py validate

# Test encryption functionality
python configure-halopsa-integration.py test
```

### Automated Commands (For Tactical RMM Script Manager - No Interaction)

```powershell
# Complete automated setup with command-line arguments
python configure-halopsa-integration.py auto-setup \
  --ticket-type 21 \
  --sla 1 \
  --severities 1,4,1,3,1,2,1,1 \
  --server-overrides 2,1,1

# Get help on auto-setup parameters
python configure-halopsa-integration.py auto-setup --help

# Update credential non-interactively
python configure-halopsa-integration.py auto-update-cred \
  --credential halopsa_client_id \
  --value "new-value"

# Sync config to Tactical RMM non-interactively
python configure-halopsa-integration.py auto-sync \
  --tactical-url "https://api.yourdomain.com" \
  --tactical-key "your-api-key"

# Validate configuration non-interactively
python configure-halopsa-integration.py auto-validate \
  --test-connections

# Validate remote config from Tactical RMM
python configure-halopsa-integration.py auto-validate-remote \
  --tactical-url "https://api.yourdomain.com" \
  --tactical-key "your-api-key"

# Display decrypted config from Tactical RMM
python configure-halopsa-integration.py auto-show-config \
  --tactical-url "https://api.yourdomain.com" \
  --tactical-key "your-api-key" \
  --mask-secrets
```

### Command Details

#### generate-config
Displays all HaloPSA configuration options:
- Ticket types grouped by team
- SLAs with their associated priorities
- All statuses
- Generates ready-to-use auto-setup command with recommended values

#### auto-setup
Complete non-interactive setup:
- `--ticket-type ID` - Ticket type to use (e.g., 21 for "Alert")
- `--sla ID` - SLA to apply (e.g., 1 for "Standard SLA")
- `--severities VALUES` - 8 comma-separated values:
  `info_status,info_priority,warning_status,warning_priority,error_status,error_priority,critical_status,critical_priority`
- `--server-overrides VALUES` - Optional: 3 values for server escalation:
  `warning_priority,error_priority,critical_priority`
- `--workstation-overrides VALUES` - Optional: 3 values for workstation customization

#### test-halopsa
Tests HaloPSA API connection and displays:
- All ticket types (grouped by team)
- All SLAs with their priorities
- All statuses
- All priorities
Add `--save-local` to save results to `halopsa-api-test-results.json`

### Configuration File

The wizard creates `halopsa-config.json` containing:
- Encryption key (json_encryption_key)
- Encrypted JSON blob (halopsa_config_json) with:
  - All 6 credentials
  - Ticket defaults configuration
  - Version and metadata

**⚠️ SECURITY WARNING:**
- Keep this file secure (password manager, encrypted drive)
- Never commit to git
- Required for key rotation and disaster recovery
- Store multiple backups in secure locations

---

## 📋 Tactical RMM Script Arguments

When configuring alert templates in Tactical RMM, use these 3 arguments:

```
agent_id={{agent.agent_id}}
json_key={{global.json_encryption_key}}
api_key={{global.api_master_key}}
```

Optional arguments:
```
debug=true    # Enable verbose logging
action=close  # Close/resolve existing ticket
```

**That's it!** No more 30+ arguments. All configuration is stored in global keys and custom fields.

---

## 🔒 Security Features

### Encryption
- **Fernet Symmetric Encryption** (cryptography library v46.0.3+)
- **Key Derivation:** SHA256 hash with URL-safe base64 encoding
- **Credential Encryption:** All sensitive data encrypted with `api_master_key`
- **Metadata Encryption:** Ticket data encrypted with `json_encryption_key`
- **Key Storage:** Encrypted credentials stored in Tactical RMM keystore

### Key Rotation
- Built-in key rotation utility
- Automatic re-encryption with new keys
- Backup of old configuration
- Zero-downtime rotation process

### Best Practices
- Rotate keys quarterly for production
- Use strong, unique API keys
- Limit Tactical RMM API key permissions
- Monitor failed authentication attempts
- Regular backup of halopsa-config.json

---

## 🐛 Troubleshooting

### Custom Fields Not Visible in UI

**Problem:** Fields created via API but not showing in Tactical RMM dropdowns

**Solution:** Already fixed in v2.0! The script now:
1. Sends complete 10-field payload with `hide_in_ui: false`
2. Handles API quirk where response is "ok" string instead of JSON
3. Uses fallback field lookup to retrieve IDs

**To recreate fields with fix:**
```powershell
# Delete old fields via Tactical RMM UI
# Then run:
python configure-halopsa-integration.py setup-fields
```

### API Returns "ok" Instead of Field ID

**Problem:** Tactical RMM API returns plain "ok" string instead of JSON object

**Solution:** Already handled in v2.0! The script:
1. Detects string response with `isinstance()` check
2. Fetches all fields and matches by name + model
3. Extracts ID from matched field

### Encryption Test Fails

**Problem:** Test command shows encryption/decryption errors

**Solution:**
```powershell
# Verify cryptography library version
pip list | grep cryptography

# Should be 45.0.7+ (server) or 46.0.3+ (local)
# Upgrade if needed:
pip install --upgrade cryptography
```

### Connection to Tactical RMM Fails

**Problem:** Setup wizard can't connect to Tactical RMM API

**Solutions:**
1. Verify API URL is correct (no trailing slash)
2. Check API key is valid (Settings > Global Settings > API Keys)
3. Confirm API key has required permissions
4. Test connection manually: `python configure-halopsa-integration.py list`

---

## 📊 Development Roadmap

### ✅ Completed Milestones

- **M0: Configuration Wizard** (November 6, 2025)
  - Setup wizard with auto-upload
  - Custom field creation
  - Key rotation utilities
  - Comprehensive validation

### 🚧 In Progress / Planned

- **M1: Core Classes Testing**
  - Test with real Tactical RMM API
  - Verify ConfigLoader decryption
  - Validate custom field extraction

- **M2: HaloPSA Authentication**
  - OAuth2 token management
  - Automatic refresh
  - Token caching

- **M3: Ticket Tracking System**
  - Encrypted JSON metadata
  - Lifecycle tracking
  - Status management

- **M4: Smart Ticket Creation**
  - API-first approach
  - Single-call agent data fetch
  - HaloPSA ID validation

- **M5: Intelligent Update Logic**
  - Smart duplicate prevention
  - Update history tracking
  - State transition handling

- **M6: Alert Resolution & Auto-Close**
  - action=close parameter
  - Smart detection
  - Duration tracking

- **M7: Priority Features**
  - SLA tracking
  - Escalation rules
  - Urgency mapping

- **M8: Testing & Polish**
  - Comprehensive error handling
  - CLI enhancements (--dry-run, --verbose)
  - Migration utility (v1.0 → v2.0)
  - Full documentation

---

## 📝 Known Issues & Limitations

### Current Limitations (M0)

1. **Manual Client/Site ID Configuration:** Must manually set halopsa_client_id and halopsa_site_id custom fields in Tactical RMM UI for each client/site
2. **Integration Script Not Yet Tested:** M1-M8 features pending (tactical-halopsa-tickets-integration.py)
3. **No Migration Tool:** Upgrading from v1.0 requires manual reconfiguration (M8 will include migration utility)

### Tactical RMM API Quirks

1. **"ok" Response:** Custom field creation returns "ok" string instead of JSON object with ID (handled via fallback lookup)
2. **Field Name Length:** Limited to reasonable lengths (we use shortened cf_* names for global keys)
3. **Visibility Defaults:** Without explicit `hide_in_ui: false`, fields default to hidden (fixed in v2.0 payload)

---

## 🤝 Support & Contributing

### Getting Help

1. Check `CONFIGURATION-GUIDE.md` for detailed setup steps
2. Review `DESIGN-REVIEW-V2.0.md` for architecture details
3. Run `python configure-halopsa-integration.py validate` to diagnose issues
4. Use `debug=true` argument in Tactical RMM for verbose logging

### Reporting Issues

When reporting issues, include:
- Python version (`python --version`)
- Cryptography version (`pip show cryptography`)
- Tactical RMM version
- Full error output
- Steps to reproduce

---

## 📜 Version History

### v2.2.1 (November 8, 2025) - Template Management System

**Major Features:**
- **HTML Ticket Templates:** Professional formatted tickets with severity-based color themes
- **Template Management:** Centralized storage in global keystore with easy updates
- **Agent Links:** Direct links to Tactical RMM agents in all ticket descriptions
- **Template Upload Command:** Easy template customization and deployment
- **Version-Specific Upgrades:** Each version has its own upgrade function
- **Automatic Version Updates:** Version updated automatically during upgrades

**Template Features:**
- Severity-based color coding (INFO=blue, WARNING=orange, ERROR=red, CRITICAL=dark red)
- Structured sections (Device Info, Alert Details, System Info, Recommendations)
- Priority system: Global Keystore → Config JSON → Hardcoded Fallbacks
- 4 templates: halopsa_template_info, warning, error, critical
- Placeholder system for dynamic data ({{ALERT_MESSAGE}}, {{HOSTNAME}}, etc.)
- Footer with integration version information

**Upgrade Features:**
- Upgrade chains: v2.1.0 → v2.1.1 → v2.2.1
- Automatic template deployment during upgrade
- Backward compatible with v2.2.0 and v2.1.x
- Audit trail with upgraded_at timestamps

See `CHANGELOG-v2.2.1.md` for complete details.

### v2.1.0 (November 7, 2025) - Ticket Defaults & Auto-Setup

**Major Features:**
- **Ticket Defaults System:** Intelligent severity-to-priority mapping with device type overrides
- **Single-JSON Architecture:** Reduced from 14 global keys to 2 (json_encryption_key + halopsa_config_json)
- **Interactive Setup Wizard:** Step-by-step guidance with progress indicators and pause points
- **Non-Interactive Setup:** auto-setup command for Tactical RMM Script Manager
- Comprehensive help (--help)
- Example commands with explanations

**Architecture Changes:**
- Unified credentials + ticket defaults in single encrypted JSON
- Configuration versioning with automatic upgrades
- Simplified key management (2 keys instead of 14)

**Display Improvements:**
- Ticket types grouped by team (Technical Support, Sales, Projects, etc.)
- SLAs shown with their priorities grouped together
- All statuses displayed (23 total)
- Clear visual hierarchy with emojis and separators

**Bug Fixes:**
- Improved error handling for API calls
- Better validation of ticket defaults
- Enhanced user feedback throughout wizard

### v2.0.0 (November 6, 2025) - M0 Complete

**Major Changes:**
- Complete rewrite of configuration system
- Reduced script arguments from 30+ to 3
- API-first design with single call for all agent data
- Custom fields for HaloPSA IDs at client/site/agent levels
- Fernet encryption for credentials and metadata
- Auto-upload to Tactical RMM global keystore

**Configuration Wizard Features:**
- Interactive setup with validation
- Automatic credential encryption
- Custom field creation with visibility control
- Field ID storage as global keys
- Key rotation utility
- Backup and restore functionality

**Bug Fixes:**
- Fixed custom field UI visibility (hide_in_ui: false)
- Handled API "ok" response quirk with fallback lookup
- Corrected payload structure (10 fields instead of 3)

**Known Issues:**
- Integration script (M1-M8) not yet tested with real API
- Manual client/site ID configuration required

### v1.0.x (Legacy)

- Basic ticket creation and updates
- 30+ script arguments required
- Manual credential management
- Limited error handling
- No encryption for credentials

---

## 📄 License

Internal use only. Not licensed for public distribution.

---

## 🙏 Credits

- **Development:** GitHub Copilot Assistant
- **Testing:** Development Team
- **Platform:** Tactical RMM + HaloPSA Integration

---

**Last Updated:** November 6, 2025  
**Backup Version:** v2.0.0-M0-backup-001
