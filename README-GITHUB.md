# Tactical RMM ↔ HaloPSA Integration

**Version 2.2.1** | Production Ready

Automated bi-directional integration between Tactical RMM and HaloPSA for intelligent ticket lifecycle management.

## 🌟 Key Features

- **Automated Ticket Management**: Create, update, and close tickets based on Tactical RMM alerts
- **HTML Ticket Templates**: Professional, color-coded templates with severity-based themes
- **Agent Links**: Direct links from tickets to Tactical RMM agents
- **Template Management**: Store templates in global keystore for easy updates
- **Secure Encryption**: All credentials encrypted with Fernet (AES-128-CBC + HMAC-SHA256)
- **Intelligent Tracking**: Prevent duplicate tickets using encrypted metadata
- **Lazy Migration**: Seamless encryption key rotation without service interruption
- **Device Type Awareness**: Custom priority escalation for servers vs workstations
- **Interactive & Automated Setup**: Wizard-based or command-line configuration

## 📋 Requirements

- **Tactical RMM**: Any recent version with global keystore support
- **HaloPSA**: OAuth2 application configured
- **Python**: 3.8+ with packages:
  - `cryptography`
  - `requests`

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install cryptography requests
```

### 2. Configure Credentials

Edit `configure-halopsa-integration.py` and update:

```python
# HaloPSA OAuth2 Credentials
HALOPSA_CLIENT_ID = 'your-client-id'
HALOPSA_CLIENT_SECRET = 'your-client-secret'
HALOPSA_AUTH_SERVER = 'https://yourdomain.halopsa.com/auth'
HALOPSA_API_SERVER = 'https://yourdomain.halopsa.com'

# Tactical RMM API Credentials
TACTICAL_API_URL = 'https://your-tactical-rmm-url.com'
TACTICAL_API_KEY = 'your-api-key'
```

### 3. Run Setup Wizard

**Interactive (Recommended):**
```bash
python configure-halopsa-integration.py setup
```

**Automated (Non-Interactive):**
```bash
# Generate config recommendations
python configure-halopsa-integration.py generate-config

# Use auto-setup command
python configure-halopsa-integration.py auto-setup \
  --ticket-type 21 \
  --sla 1 \
  --severities 1,4,1,3,1,2,1,1
```

### 4. Upload Templates

```bash
python configure-halopsa-integration.py upload-templates
```

### 5. Deploy Integration Script

1. Upload `tactical-halopsa-tickets-integration.py` to Tactical RMM (Settings → Community Scripts)
2. Configure alert templates to use the script

## 📚 Documentation

- **[CHANGELOG-v2.2.1.md](CHANGELOG-v2.2.1.md)**: Version 2.2.1 release notes and upgrade guide
- **[TACTICAL-ALERT-CONFIGURATION.md](TACTICAL-ALERT-CONFIGURATION.md)**: Complete alert configuration guide
- **[milestone.md](milestone.md)**: Project milestones and feature tracking

## 🔧 Configuration Commands

### Interactive Commands

```bash
# Setup wizard with step-by-step guidance
python configure-halopsa-integration.py setup

# Create custom fields in Tactical RMM
python configure-halopsa-integration.py setup-fields

# Test HaloPSA connection
python configure-halopsa-integration.py test-halopsa

# List global keys
python configure-halopsa-integration.py list

# Update credential
python configure-halopsa-integration.py update-cred

# Rotate encryption keys
python configure-halopsa-integration.py rotate-keys

# Upload/update templates
python configure-halopsa-integration.py upload-templates

# Upgrade to latest version
python configure-halopsa-integration.py upgrade-config
```

### Automated Commands

```bash
# Auto-setup (no interaction)
python configure-halopsa-integration.py auto-setup \
  --ticket-type ID --sla ID --severities X,X,X,X,X,X,X,X

# Update credential programmatically
python configure-halopsa-integration.py auto-update-cred \
  --credential NAME --value VALUE

# Validate configuration
python configure-halopsa-integration.py auto-validate-remote \
  --tactical-url URL --tactical-key KEY

# Show decrypted config
python configure-halopsa-integration.py auto-show-config \
  --tactical-url URL --tactical-key KEY --mask-secrets
```

## 🎨 Ticket Templates

### Template Features

- **Severity-based color themes**:
  - INFO: Light blue (#17a2b8)
  - WARNING: Yellow (#ffc107)
  - ERROR: Red (#dc3545)
  - CRITICAL: Dark red (#8B0000)

- **Professional HTML layout** with:
  - Device information table
  - Alert details section
  - System information
  - Recommended actions
  - Direct agent links

### Template Management

Templates are stored in Tactical RMM global keystore:
- `halopsa_template_info`
- `halopsa_template_warning`
- `halopsa_template_error`
- `halopsa_template_critical`

**Update templates:**
```bash
python configure-halopsa-integration.py upload-templates
```

**Priority System:**
1. Global keystore (easy to update)
2. Config JSON (for customization)
3. Hardcoded fallbacks (always available)

## 🔐 Security

- **Encryption**: Fernet (AES-128-CBC + HMAC-SHA256)
- **Credential Storage**: All credentials encrypted in single JSON blob
- **Key Rotation**: Lazy migration support for zero-downtime key rotation
- **Metadata Encryption**: Ticket tracking data encrypted in custom field
- **No Hardcoded Secrets**: Configuration stored in Tactical RMM global keystore

## 🔄 Upgrade Guide

### From v2.2.0 to v2.2.1

```bash
# Download v2.2.1 scripts
# Run upgrade
python configure-halopsa-integration.py upgrade-config

# Manually update integration script in Tactical RMM
```

### From v2.1.x to v2.2.1

```bash
# Upgrade automatically handles chain: v2.1.0 → v2.1.1 → v2.2.1
python configure-halopsa-integration.py upgrade-config
```

See [CHANGELOG-v2.2.1.md](CHANGELOG-v2.2.1.md) for detailed upgrade instructions.

## 📊 Architecture

### Components

1. **configure-halopsa-integration.py** (5,547 lines)
   - Configuration wizard and management tool
   - Template upload/management
   - Credential encryption
   - Key rotation
   - Upgrade utility

2. **tactical-halopsa-tickets-integration.py** (2,948 lines)
   - Main integration script for Tactical RMM
   - Ticket lifecycle management
   - HTML template rendering
   - Metadata encryption/decryption
   - Lazy migration support

### Global Keystore Structure

```
json_encryption_key          # Encryption key (44-char base64)
json_encryption_key_prev     # Previous key (lazy migration)
halopsa_config_json          # Encrypted configuration JSON
halopsa_template_info        # INFO severity template
halopsa_template_warning     # WARNING severity template
halopsa_template_error       # ERROR severity template
halopsa_template_critical    # CRITICAL severity template
```

### Custom Fields (Tactical RMM)

- **Field 40**: HaloPSA Client ID (integer)
- **Field 41**: HaloPSA Site ID (integer)
- **Field 42**: Current Ticket IDs (comma-separated, for display)
- **Field 43**: Encrypted Ticket Metadata (JSON with ticket tracking data)

## 🤝 Contributing

Contributions welcome! This project follows best practices:

- Version upgrades are automated functions (not manual commands)
- Each version upgrade is a separate function
- Configuration changes trigger automatic version updates
- Full audit trail with `upgraded_at` timestamps

## 📄 License

MIT License - See [LICENSE](LICENSE) for details

## 🙏 Acknowledgments

Built with assistance from GitHub Copilot

## 📞 Support

For issues or questions:
- Review documentation in `TACTICAL-ALERT-CONFIGURATION.md`
- Check `CHANGELOG-v2.2.1.md` for recent changes
- Use `python configure-halopsa-integration.py test-halopsa` to test connections

---

**Version:** 2.2.1  
**Release Date:** November 8, 2025  
**Status:** Production Ready ✅
