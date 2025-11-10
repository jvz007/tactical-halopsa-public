# Changelog - Version 2.2.1

**Release Date:** November 8, 2025

## Summary

Version 2.2.1 introduces centralized template management through Tactical RMM's global keystore, making it easier to customize and update ticket templates without modifying code. Templates now include direct links to agents in Tactical RMM for quick access from HaloPSA tickets.

---

## 🆕 New Features

### Template Management via Global Keystore

Templates are now stored in Tactical RMM's global keystore instead of being hardcoded:

- **Global Keystore Keys Created:**
  - `halopsa_template_info` - INFO severity template
  - `halopsa_template_warning` - WARNING severity template
  - `halopsa_template_error` - ERROR severity template
  - `halopsa_template_critical` - CRITICAL severity template

- **Template Priority Order:**
  1. Global keystore (`halopsa_template_*`)
  2. Config JSON (`ticket_defaults.templates`)
  3. Hardcoded fallbacks (built-in)

- **Easy Updates:**
  ```bash
  python configure-halopsa-integration.py upload-templates
  ```

### Agent Links in Tickets

All ticket templates now include a direct link to the agent in Tactical RMM:

- **Link Format:** `https://your-tcrm-url/agents/{agent_id}`
- **Location:** Device Information table, right after IP Address
- **Style:** Color-coordinated with each severity theme
- **Target:** Opens in new browser tab (`target="_blank"`)

**Example:**
```
Device Information:
├─ Device Name: SERVER01
├─ Client: Acme Corporation
├─ Site: Data Center
├─ Operating System: Ubuntu 22.04
├─ IP Address: 192.168.1.100
└─ Tactical RMM: 🔗 Open Agent in Tactical RMM
```

---

## 🔄 Changes

### Integration Script (`tactical-halopsa-tickets-integration.py`)

**Version Updated:** 2.2.0 → 2.2.1

**Changes:**
- Modified `TicketTemplateHelper.get_template()` to accept `tactical_api` parameter
- Added global keystore lookup BEFORE config/fallback templates
- Template loading now tries keystore → config → hardcoded (in that order)
- Updated all 4 hardcoded templates with agent link placeholders
- Added `tactical_url` and `agent_link` to `template_data` dictionary
- Updated template footers to show v2.2.1

**Template Data Added:**
```python
template_data = {
    # ... existing fields ...
    'tactical_url': tactical_url,
    'agent_link': f'{tactical_url}/agents/{agent_id}'
}
```

### Configuration Script (`configure-halopsa-integration.py`)

**Version Updated:** 2.1.2 → 2.2.1

**New Functions:**
- `upload_templates_to_tactical()` - Uploads templates to global keystore
- `upload_templates_command()` - Interactive CLI command for template upload
- Upgrade path added: v2.1.x/v2.2.0 → v2.2.1 in `upgrade_config()`

**New Commands:**
```bash
python configure-halopsa-integration.py upload-templates  # Upload/update templates
python configure-halopsa-integration.py upgrade-config     # Upgrade to v2.2.1
```

**Version Update Process:**
- Version is automatically updated by `upgrade-config` command
- Each upgrade path is a separate function within `upgrade_config()`
- No manual version updates - upgrades handle this automatically

**Template Updates:**
- All 4 default templates updated with agent link row
- Color-coordinated link styles per severity:
  - INFO: Cyan/blue (#17a2b8)
  - WARNING: Yellow/orange (#ffc107)
  - ERROR: Red (#dc3545)
  - CRITICAL: Light red (#ff6666)

**Version History Updated:**
```python
CONFIG_VERSION_HISTORY = {
    # ... previous versions ...
    '2.2.1': 'Templates moved to global keystore (halopsa_template_*) with agent links'
}
```

---

## 📚 Documentation Updates

### Integration Script Header

Added v2.2.1 feature documentation:
```
**NEW v2.2.1 Features:**
- Templates stored in global keystore (halopsa_template_*)
- Easy template updates via configure-halopsa-integration.py
- Direct links to agents in Tactical RMM from tickets
- Template priority: Global Keystore → Config JSON → Hardcoded Fallbacks
```

### Configuration Script Help

Added new command to help text:
```
upload-templates # Upload HTML ticket templates to global keystore
```

### Alert Configuration Guide

Updated `TACTICAL-ALERT-CONFIGURATION.md` with:
- Note about script output template variables
- Clarification: Use `{{alert.get_result.stdout}}` for Script Checks
- Explanation of template variable differences

---

## 🔧 Technical Details

### API Endpoints

Template uploads use Tactical RMM's keystore endpoint:
- **POST** `/core/keystore/` - Create new template
- **GET** `/core/keystore/` - List all templates
- **PUT** `/core/keystore/{id}/` - Update existing template

### Template Storage Format

Each template stored as:
```json
{
  "name": "halopsa_template_info",
  "value": "<div style=\"...\">...full HTML template...</div>",
  "description": "HaloPSA Integration v2.2.1 - INFO ticket template"
}
```

### Backward Compatibility

**Fully backward compatible:**
- If global keystore templates don't exist, falls back to config JSON
- If config JSON templates don't exist, falls back to hardcoded templates
- Existing v2.2.0 installations continue working without changes
- Optional upgrade: Run `upload-templates` to enable centralized management

---

## 🚀 Upgrade Instructions

### From v2.2.0 to v2.2.1

1. **Update Scripts:**
   ```bash
   # Download updated scripts
   - tactical-halopsa-tickets-integration.py (v2.2.1)
   - configure-halopsa-integration.py (v2.2.1)
   ```

2. **Run Upgrade:**
   ```bash
   python configure-halopsa-integration.py upgrade-config
   ```
   
   This will:
   - Upload all 4 templates to global keystore
   - Update config version to 2.2.1 automatically
   - Preserve all existing credentials and settings

3. **Manually Update Integration Script:**
   - Log into Tactical RMM
   - Go to Settings → Community Scripts
   - Find "HaloPSA Integration" 
   - Update to v2.2.1

4. **Verify Upload:**
   ```bash
   python configure-halopsa-integration.py list
   ```
   
   Should see:
   - `halopsa_template_info`
   - `halopsa_template_warning`
   - `halopsa_template_error`
   - `halopsa_template_critical`

5. **Test Ticket Creation:**
   Trigger an alert and verify:
   - ✅ Ticket created with HTML formatting
   - ✅ Agent link appears in Device Information
   - ✅ Link opens correct agent in Tactical RMM

### From v2.1.x to v2.2.1

Follow standard upgrade path:
1. Download configure-halopsa-integration.py (v2.2.1)
2. Run `python configure-halopsa-integration.py upgrade-config`
   - Automatically upgrades from v2.1.0 → v2.1.1 → v2.2.1
   - Uploads templates
   - Updates config version
3. Manually update tactical-halopsa-tickets-integration.py to v2.2.1 in Tactical RMM

**Note:** Always use `upgrade-config` instead of manual version updates. Each version upgrade is a separate function that handles all necessary changes.

---

## 💡 Benefits

### For Administrators

- **Centralized Management:** Update templates from one location
- **No Code Changes:** Modify templates without touching scripts
- **Version Control:** Global keystore provides backup/restore
- **Easy Customization:** Edit templates via Tactical RMM UI or CLI

### For Technicians

- **Quick Navigation:** Click link to jump directly to agent
- **Context Switching:** No need to search for agent manually
- **Faster Response:** Immediate access to agent details
- **Better Workflow:** Seamless HaloPSA → Tactical RMM integration

### For the Organization

- **Consistency:** All tickets use same template format
- **Branding:** Easily update templates for company branding
- **Scalability:** Templates shared across all agents/alerts
- **Maintainability:** Update once, applies everywhere

---

## 🐛 Bug Fixes

- Fixed API endpoint for template uploads (was `/core/globalkeys/`, now `/core/keystore/`)
- Corrected template loading priority to check global keystore first

---

## 📋 Known Issues

None reported for v2.2.1.

---

## 🔮 Future Enhancements

Potential features for future versions:

- **Template Variables:** Add more dynamic placeholders (uptime, last reboot, etc.)
- **Conditional Sections:** Show/hide sections based on alert type
- **Multi-Language Support:** Templates in different languages
- **Custom CSS:** User-defined styling per organization
- **Template Versioning:** Track template changes over time

---

## 🏗️ Design Principles

### Version Management

**Best Practice:** Version updates are automatically handled by upgrade functions.

**Architecture:**
- Each version upgrade is a separate function within `upgrade_config()`
- Upgrades are chained: v2.1.0 → v2.1.1 → v2.2.1
- Version is updated automatically at the end of each upgrade
- No manual version commands - prevents inconsistent states

**Why This Approach:**
- ✅ Ensures all necessary changes are applied
- ✅ Maintains data integrity
- ✅ Prevents partial upgrades
- ✅ Provides clear upgrade path
- ✅ Includes rollback support via backups
- ✅ Auditable with `upgraded_at` timestamps

**Upgrade Function Pattern:**
```python
def upgrade_config():
    # Detect current version
    # Apply v2.1.0 → v2.1.1 if needed
    # Apply v2.1.1 → v2.2.1 if needed
    # Each upgrade updates version automatically
```

---

## 📞 Support

For issues or questions:
- Check documentation in `TACTICAL-ALERT-CONFIGURATION.md`
- Review `README.md` for setup instructions
- Test with `diagnose-agent-data.py` for troubleshooting

---

**Version:** 2.2.1  
**Previous Version:** 2.2.0  
**Release Type:** Minor Feature Release  
**Compatibility:** Backward compatible with v2.2.0
