# HaloPSA Tactical RMM Integration - Complete Setup Guide

**Version:** 2.2.1  
**Estimated Time:** 15-30 minutes  
**Difficulty:** Intermediate

---

## 📋 Prerequisites

Before you begin, ensure you have:

### Required Accounts & Access
- ✅ **HaloPSA Account** with admin or API access
- ✅ **Tactical RMM Server** with admin access
- ✅ **API Credentials:**
  - HaloPSA Client ID and Secret
  - Tactical RMM API Key

### Required Software
- ✅ **Python 3.8 or higher** installed locally
- ✅ **pip** package manager
- ✅ **Text editor** (VS Code, Notepad++, etc.)

### Knowledge Requirements
- Basic command line usage
- Understanding of API authentication
- Familiarity with Tactical RMM and HaloPSA

---

## 🎯 Setup Overview

The setup process has **4 main phases:**

1. **Preparation** (5 min) - Gather credentials and download files
2. **Configuration** (10 min) - Run setup wizard or auto-setup
3. **Deployment** (5 min) - Upload integration script to Tactical RMM
4. **Testing** (5-10 min) - Verify integration works

---

## Phase 1: Preparation (5 minutes)

### Step 1.1: Gather HaloPSA Credentials

1. Log into your HaloPSA instance
2. Navigate to: **Configuration → Integrations → Applications**
3. Create or find your application:
   - **Application Name:** "Tactical RMM Integration"
   - **Authentication Method:** Client ID & Secret
   - **Permissions Required:**
     - `all:tickets` - Read/write tickets
     - `all:customfields` - Read/write custom fields
     - `all:client` - Read clients
     - `all:site` - Read sites
4. Copy these values:
   ```
   Client ID: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
   Client Secret: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx-xxxx...
   ```
5. Note your HaloPSA domain:
   ```
   Example: https://yourdomain.halopsa.com
   ```

### Step 1.2: Gather Tactical RMM Credentials

1. Log into your Tactical RMM instance
2. Navigate to: **Settings → Global Settings → API Keys**
3. Create a new API key:
   - **Name:** "HaloPSA Integration"
   - **Permissions:** Full access (or minimum: read agents, read/write keystore)
4. Copy the API key:
   ```
   Example: ABC123DEF456GHI789JKL012MNO345PQR678
   ```
5. Note your Tactical RMM URL:
   ```
   Example: https://api.yourdomain.com
   ```

### Step 1.3: Download Integration Files

1. Download all files from this repository to a local folder:
   ```
   halopsa-integration/
   ├── tactical-halopsa-tickets-integration.py
   ├── configure-halopsa-integration.py
   └── README.md
   ```

2. Open a terminal/command prompt in this folder

### Step 1.4: Install Python Dependencies

Run the following commands:

```bash
# Verify Python version (must be 3.8+)
python --version

# Install required packages
pip install cryptography requests
```

**Expected output:**
```
Successfully installed cryptography-41.x.x requests-2.x.x
```

---

## Phase 2: Configuration (10 minutes)

You have **two options** for configuration. Choose one:

### Option A: Interactive Setup Wizard (Recommended for First-Time Users)

#### Step 2A.1: Edit Configuration File

1. Open `configure-halopsa-integration.py` in a text editor
2. Find the **CONFIGURATION** section (lines 259-270)
3. Replace the placeholder values with your credentials:

```python
# === CONFIGURATION ===
HALOPSA_CLIENT_ID = 'your-actual-client-id-here'
HALOPSA_CLIENT_SECRET = 'your-actual-client-secret-here'
HALOPSA_AUTH_SERVER = 'https://yourdomain.halopsa.com/auth'
HALOPSA_API_SERVER = 'https://yourdomain.halopsa.com'
TACTICAL_API_URL = 'https://api.yourdomain.com'
TACTICAL_API_KEY = 'your-actual-tactical-api-key-here'
```

4. **Save the file**

#### Step 2A.2: Run Setup Wizard

```bash
python configure-halopsa-integration.py setup
```

The wizard will guide you through:

1. **Connection Testing** (30 seconds)
   - Tests HaloPSA authentication
   - Tests Tactical RMM API access
   - Validates credentials

2. **Custom Fields Setup** (1 minute)
   - Creates 4 custom fields in HaloPSA:
     - Field 1: Tactical RMM Client ID
     - Field 2: Tactical RMM Site ID
     - Field 3: Tactical RMM Ticket IDs (comma-separated)
     - Field 4: Encrypted Metadata (JSON)
   - **Note the field numbers** (e.g., 40, 41, 42, 43)

3. **Ticket Defaults Configuration** (2 minutes)
   - Select HaloPSA **Ticket Type** (default: "Incident")
   - Select **Status** (default: "Open")
   - Select **Team** (optional)
   - Select **Agent** (optional)
   - Set **Priority** (default: Priority 3)
   - Choose **Default Client** for alerts without mapping

4. **Client/Site Mapping** (3 minutes)
   - Map Tactical RMM clients to HaloPSA clients
   - Map Tactical RMM sites to HaloPSA sites
   - The wizard will auto-suggest matches by name
   - You can skip and add mappings later

5. **Encryption Key Generation** (10 seconds)
   - Generates a secure 256-bit encryption key
   - Key stored in Tactical RMM global keystore

6. **Configuration Upload** (10 seconds)
   - Uploads encrypted configuration to keystore
   - Key: `halopsa_config_json`

7. **Template Upload** (10 seconds)
   - Uploads 4 HTML ticket templates:
     - INFO (blue theme)
     - WARNING (orange theme)
     - ERROR (red theme)
     - CRITICAL (dark red theme)
   - Templates include agent links

**Wizard Complete!** You'll see a summary with:
- Configuration version (2.2.1)
- Custom field numbers
- Keystore keys created

#### Step 2A.3: Verify Configuration

```bash
python configure-halopsa-integration.py validate
```

**Expected output:**
```
✓ Tactical RMM API accessible
✓ HaloPSA API accessible
✓ Encryption key exists in keystore
✓ Configuration loaded successfully
✓ All 4 custom fields exist
✓ Templates loaded (4 templates)
✓ Client/Site mappings: 5 clients, 12 sites
```

---

### Option B: Automated Setup (For Advanced Users or Scripting)

If you prefer non-interactive setup or want to automate the process:

#### Step 2B.1: Edit Configuration File

Same as Step 2A.1 above.

#### Step 2B.2: Run Auto-Setup Command

```bash
python configure-halopsa-integration.py auto-setup \
  --ticket-type "Incident" \
  --status "Open" \
  --priority 3 \
  --default-client "Default Client Name"
```

**Parameters:**
- `--ticket-type`: HaloPSA ticket type name (default: "Incident")
- `--status`: Initial ticket status (default: "Open")
- `--priority`: Priority level 1-5 (default: 3)
- `--default-client`: HaloPSA client name for unmapped alerts

**What auto-setup does:**
1. Tests connections
2. Creates custom fields
3. Generates encryption key
4. Creates configuration with defaults
5. Uploads configuration to keystore
6. Uploads ticket templates

**Note:** Auto-setup doesn't do client/site mapping. Add mappings later:

```bash
python configure-halopsa-integration.py add-mapping \
  --tactical-client "Client Name" \
  --halopsa-client "HaloPSA Client Name" \
  --tactical-site "Site Name" \
  --halopsa-site "HaloPSA Site Name"
```

---

## Phase 3: Deployment (5 minutes)

### Step 3.1: Upload Integration Script to Tactical RMM

1. Log into **Tactical RMM**
2. Navigate to: **Settings → Script Manager**
3. Click **"New Script"**
4. Configure:
   - **Name:** `HaloPSA Ticket Integration`
   - **Description:** `Creates and updates HaloPSA tickets from Tactical RMM alerts`
   - **Category:** `Integrations` (or create new)
   - **Script Type:** `Python`
   - **Shell Type:** (leave default)
5. Copy the entire contents of `tactical-halopsa-tickets-integration.py`
6. Paste into the script editor
7. Click **"Save"**

### Step 3.2: Configure Alert Template

1. In Tactical RMM, go to: **Settings → Alert Templates**
2. Create or edit an alert template
3. In the **Action** section:
   - **Action Type:** "Run Script"
   - **Script:** Select "HaloPSA Ticket Integration"
   - **Script Arguments:** Leave empty (script gets data from environment)
   - **Run on Alert:** Enable
   - **Run on Resolved:** Enable
4. **Save** the template

### Step 3.3: Assign Template to Agents

Apply the alert template to:
- Specific agents
- Client groups
- Site groups
- Global policy

---

## Phase 4: Testing (5-10 minutes)

### Step 4.1: Test Connection from Local Machine

```bash
python configure-halopsa-integration.py test-connection
```

**Expected output:**
```
Testing HaloPSA Connection...
✓ Successfully authenticated to HaloPSA
✓ Retrieved 45 tickets
✓ Retrieved 23 clients

Testing Tactical RMM Connection...
✓ Successfully connected to Tactical RMM
✓ Retrieved 156 agents
✓ Keystore access confirmed

All connections successful!
```

### Step 4.2: Manual Test Alert

In Tactical RMM:

1. Navigate to an agent
2. Click **"Run Script"**
3. Select: `HaloPSA Ticket Integration`
4. Set environment variables (simulate alert):
   ```
   alertid=TEST-001
   alert_severity=warning
   alert_message=Test alert from Tactical RMM
   client=Your Client Name
   site=Your Site Name
   agent_hostname=TESTSERVER01
   agent_id=12345
   ```
5. Click **"Run"**

### Step 4.3: Verify Ticket Created in HaloPSA

1. Log into HaloPSA
2. Navigate to: **Tickets**
3. Look for a new ticket with:
   - Summary: "Test alert from Tactical RMM"
   - Client: Mapped client (or default)
   - Custom fields populated
   - HTML formatted description

### Step 4.4: Test Automatic Alert

Generate a real alert:

1. Choose a test agent
2. Create a deliberate alert condition:
   - High CPU usage
   - Low disk space
   - Service stopped
3. Wait for alert to trigger (check Tactical RMM Alerts)
4. Verify ticket created in HaloPSA
5. Resolve the alert in Tactical RMM
6. Verify ticket updated in HaloPSA

---

## ✅ Setup Complete Checklist

- [ ] HaloPSA API credentials obtained
- [ ] Tactical RMM API key created
- [ ] Python dependencies installed
- [ ] Configuration file edited with credentials
- [ ] Setup wizard completed (or auto-setup run)
- [ ] Configuration validated
- [ ] Integration script uploaded to Tactical RMM
- [ ] Alert template configured
- [ ] Alert template assigned to agents
- [ ] Connection test passed
- [ ] Manual test alert successful
- [ ] Automatic alert tested
- [ ] Ticket creation verified
- [ ] Ticket update/resolution verified

---

## 🔧 Post-Setup Configuration

### Add Client/Site Mappings

```bash
python configure-halopsa-integration.py add-mapping \
  --tactical-client "Client A" \
  --halopsa-client "Client A LLC" \
  --tactical-site "Main Office" \
  --halopsa-site "Headquarters"
```

### View Current Configuration

```bash
python configure-halopsa-integration.py view-config
```

### Update Ticket Defaults

```bash
python configure-halopsa-integration.py update-defaults \
  --ticket-type "Service Request" \
  --priority 2
```

### Customize Templates

```bash
# Export templates for editing
python configure-halopsa-integration.py export-templates

# Edit templates (HTML files created)
# ... make changes ...

# Upload modified templates
python configure-halopsa-integration.py upload-templates \
  --info templates/info.html \
  --warning templates/warning.html \
  --error templates/error.html \
  --critical templates/critical.html
```

---

## 🚨 Troubleshooting

### Issue: "Authentication failed" during setup

**Cause:** Invalid HaloPSA credentials

**Solution:**
1. Verify Client ID and Secret are correct
2. Check HaloPSA application has correct permissions
3. Ensure auth server URL is correct: `https://yourdomain.halopsa.com/auth`

### Issue: "Cannot connect to Tactical RMM"

**Cause:** Invalid API key or URL

**Solution:**
1. Verify API key is correct
2. Check URL format: `https://api.yourdomain.com` (no trailing slash)
3. Ensure API key has keystore permissions

### Issue: "Custom fields not found"

**Cause:** Fields not created or wrong field numbers

**Solution:**
```bash
# Recreate custom fields
python configure-halopsa-integration.py setup-fields

# View current configuration to see field numbers
python configure-halopsa-integration.py view-config
```

### Issue: Tickets not created

**Cause:** Multiple possible causes

**Solution:**
1. Check Tactical RMM Script Manager logs
2. Verify alert template is assigned
3. Run validation:
   ```bash
   python configure-halopsa-integration.py validate
   ```
4. Enable debug logging in integration script (line ~50)

### Issue: Client/Site not mapping correctly

**Cause:** No mapping exists

**Solution:**
```bash
# List current mappings
python configure-halopsa-integration.py list-mappings

# Add missing mapping
python configure-halopsa-integration.py add-mapping \
  --tactical-client "Client Name" \
  --halopsa-client "HaloPSA Client"
```

### Issue: "Decryption failed"

**Cause:** Encryption key mismatch

**Solution:**
```bash
# Rotate to new key and re-encrypt
python configure-halopsa-integration.py rotate-key
```

---

## 📚 Additional Resources

- **Full Documentation:** `README.md`
- **Alert Configuration:** `TACTICAL-ALERT-CONFIGURATION.md`
- **What's New:** `CHANGELOG-v2.2.1.md`
- **Command Reference:** Run `python configure-halopsa-integration.py --help`
- **File Overview:** `INDEX.md`

---

## 🔐 Security Best Practices

1. **Never commit credentials to version control**
   - The `.gitignore` file protects you
   - Keep `configure-halopsa-integration.py` with real credentials local only

2. **Use strong encryption keys**
   - Auto-generated keys are cryptographically secure
   - Never share encryption keys

3. **Rotate keys periodically**
   ```bash
   python configure-halopsa-integration.py rotate-key
   ```

4. **Limit API permissions**
   - HaloPSA: Only grant required scopes
   - Tactical RMM: Use dedicated API key

5. **Monitor integration logs**
   - Check Tactical RMM script execution logs
   - Review HaloPSA API usage

---

## 🎓 Next Steps

After successful setup:

1. **Configure Alerts** - Read `TACTICAL-ALERT-CONFIGURATION.md`
2. **Customize Templates** - Modify HTML templates for your branding
3. **Add Mappings** - Map all clients and sites
4. **Test Scenarios** - Try different alert types
5. **Monitor Performance** - Watch for any issues
6. **Plan Maintenance** - Schedule key rotation

---

## 💡 Tips for Success

- **Start with one test agent** - Don't enable integration globally immediately
- **Test resolution flow** - Ensure alerts resolve tickets correctly
- **Document your mappings** - Keep track of client/site mappings
- **Backup configuration** - Export config periodically:
  ```bash
  python configure-halopsa-integration.py export-config
  ```
- **Keep scripts updated** - Watch for new versions

---

## 🆘 Getting Help

If you encounter issues:

1. Run diagnostic tools:
   ```bash
   python configure-halopsa-integration.py test-connection
   python configure-halopsa-integration.py validate
   ```

2. Check logs in Tactical RMM Script Manager

3. Review documentation in `README.md`

4. Verify configuration:
   ```bash
   python configure-halopsa-integration.py view-config
   ```

---

**Setup Guide Version:** 2.2.1  
**Last Updated:** November 8, 2025  
**Estimated Success Rate:** 95%+ (when following this guide)

Good luck! 🚀
