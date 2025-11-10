# Tactical RMM Alert Configuration Guide

## Complete Alert Action Arguments for HaloPSA Integration

### For Alert Failure (Create/Update Ticket)

Use these arguments when configuring the alert action that triggers when a check **fails**:

```
-agent_id={{agent.agent_id}}
-json_key={{global.json_encryption_key}}
-config_json={{global.halopsa_config_json}}
-alert_type={{alert.alert_type}}
-alert_message={{alert.message}}
-severity={{alert.severity}}
-script_output={{alert.stdout}}
-debug=true
```

#### Argument Breakdown:

| Argument | Template Variable | Description |
|----------|------------------|-------------|
| `-agent_id` | `{{agent.agent_id}}` | Unique identifier for the agent |
| `-json_key` | `{{global.json_encryption_key}}` | Encryption key from global keystore |
| `-config_json` | `{{global.halopsa_config_json}}` | Encrypted configuration from global keystore |
| `-alert_type` | `{{alert.alert_type}}` | Type of alert (e.g., "Disk Space Alert") |
| `-alert_message` | `{{alert.message}}` | Alert message text |
| `-severity` | `{{alert.severity}}` | Alert severity (info/warning/error/critical) |
| `-script_output` | `{{alert.stdout}}` or `{{alert.get_result.stdout}}` | Script output (for script checks) - see note below |
| `-debug` | `true` | Enable debug output in ticket |

> **Note on Script Output:** Tactical RMM provides different template variables depending on the check type:
> - For **Script Checks**: Use `{{alert.get_result.stdout}}` to capture the actual script output
> - For other alerts: Use `{{alert.stdout}}` 
> - The script accepts both as `-script_output=` argument and will display whichever has data

### For Alert Resolution (Close Ticket)

Use these arguments when configuring the alert action that triggers when a check **resolves** (returns to normal):

```
-agent_id={{agent.agent_id}}
-json_key={{global.json_encryption_key}}
-config_json={{global.halopsa_config_json}}
-action=close
-close_note=Alert resolved - check returned to normal state
-debug=true
```

#### Argument Breakdown:

| Argument | Value | Description |
|----------|-------|-------------|
| `-agent_id` | `{{agent.agent_id}}` | Unique identifier for the agent |
| `-json_key` | `{{global.json_encryption_key}}` | Encryption key from global keystore |
| `-config_json` | `{{global.halopsa_config_json}}` | Encrypted configuration |
| `-action` | `close` | **REQUIRED** - Tells script to close ticket |
| `-close_note` | `Your custom message` | Note to add when closing ticket |
| `-debug` | `true` | Enable debug output |

---

## Step-by-Step Configuration in Tactical RMM

### Step 1: Configure Alert on Check Failure

1. Go to your check (e.g., "Test Alert Trigger")
2. Click **Edit Check** or check settings
3. Under **Failure** or **Alert Settings**:
   - Enable: ✅ **Send alert on failure**
   - Alert Severity: Select appropriate level (Warning/Error/Critical)
4. Under **Actions** → **On Failure**:
   - Click **Add Action**
   - Type: **Run Script**
   - Script: Select `tactical-halopsa-tickets-integration.py`
   - Script Arguments: Paste the **Alert Failure** arguments above
   - Timeout: 120 seconds (or higher if needed)
5. Save

### Step 2: Configure Alert on Check Resolution

1. In the same check settings
2. Under **Actions** → **On Recovery** or **On Resolution**:
   - Click **Add Action**
   - Type: **Run Script**
   - Script: Select `tactical-halopsa-tickets-integration.py`
   - Script Arguments: Paste the **Alert Resolution** arguments above
   - Timeout: 120 seconds
3. Save

---

## Testing the Configuration

### Test 1: Create Ticket (Check Fails)

```bash
# On the agent (SSH):
echo 1 > /tmp/check-alert.txt

# Wait 1-2 minutes for check to run
# Expected: Ticket created in HaloPSA
```

**What to verify:**
- ✅ Ticket created with correct summary
- ✅ Alert details populated (not "webpost01")
- ✅ Script output included (if script check)
- ✅ Debug section shows correct values (if debug=true)
- ✅ Custom field 42 contains ticket ID
- ✅ Custom field 43 contains encrypted agent data

### Test 2: Close Ticket (Check Resolves)

```bash
# On the agent:
echo 0 > /tmp/check-alert.txt

# Wait 1-2 minutes for check to run
# Expected: Ticket closed in HaloPSA
```

**What to verify:**
- ✅ Existing ticket found using custom field 42
- ✅ Ticket status changed to "Completed" (or configured resolved status)
- ✅ Close note added to ticket
- ✅ Custom field 42 cleared
- ✅ Custom field 43 cleared

---

## Troubleshooting

### Ticket Not Being Created

**Check:**
1. Verify alert action is configured on **failure**
2. Confirm all required arguments present
3. Check script execution in Tactical RMM → Scripts → History
4. Look for error output in script execution log
5. Verify global keystore has both keys:
   - `json_encryption_key`
   - `halopsa_config_json`

**Common Issues:**
- Missing `-alert_type` or `-alert_message` → Validation fails
- Wrong global variable names → Can't decrypt config
- Missing `-agent_id` → Can't identify agent

### Ticket Not Being Closed

**Check:**
1. Verify alert action is configured on **recovery/resolution**
2. Confirm `-action=close` is present
3. Check if custom field 42 has ticket ID stored
4. Verify ticket exists in HaloPSA
5. Check resolved status ID in configuration

**Common Issues:**
- **Missing `-action=close`** ← Most common! Script creates new ticket instead
- Alert action only configured on failure, not on resolution
- Custom field 42 was cleared or not saved
- Resolved status ID doesn't exist in HaloPSA

### Script Output Not Showing in Ticket

**Check:**
1. Confirm `-script_output={{alert.stdout}}` is in arguments
2. For script checks, verify script actually prints output
3. Check if template has `{script_output}` placeholder
4. Look at debug section in ticket (shows if output was captured)

**Common Issues:**
- Template variable misspelled (use `{{alert.stdout}}` not `{{alert.output}}`)
- Script check doesn't produce output
- HTML template doesn't include script output section

---

## Alert Severity Mapping

The `-severity` argument maps to different ticket priorities and templates:

| Severity | Priority | Template Style | Use Case |
|----------|----------|---------------|----------|
| `info` | Low (3) | Blue, informational | FYI alerts, non-critical notices |
| `warning` | Medium (2) | Yellow, caution | Potential issues, thresholds reached |
| `error` | High (3) | Orange, urgent | Service degradation, failures |
| `critical` | Critical (1) | Red, emergency | Service down, immediate action |

These mappings are configured in your `halopsa_config_json` under `severity_mapping`.

---

## Understanding Alert Keys and Ticket Tracking

### How the Integration Tracks Tickets

The integration uses a sophisticated metadata system to track which tickets belong to which alerts. This allows multiple different alerts to exist for the same agent, each with its own ticket.

#### The Alert Key Concept

When a ticket is created, the script generates a unique **alert key** by combining:
- `alert_type` 
- `alert_message`

```python
# Example alert key generation
alert_type = "check"
alert_message = "webpost01 has a script check: Script Check: test-alert-trigger that failed."

# Generated key (lowercase, spaces and colons removed)
alert_key = "checkwebpost01_has_a_script_check_script_check_testalerttrigger_that_failed"
```

This alert key becomes the **dictionary key** in the agent's metadata JSON stored in custom field 43.

#### Agent Metadata Structure

Custom field 43 stores encrypted JSON with this structure:

```json
{
  "version": "2.2.1",
  "tickets": {
    "checkwebpost01_has_a_script_check_testalerttrigger_that_failed": {
      "ticket_id": 12882,
      "alert_type": "check: webpost01 has a script check: Script Check: test-alert-trigger that failed.",
      "severity": "error",
      "device_type": "server",
      "created_at": "2025-11-08T10:09:49.493785",
      "last_update": "2025-11-08T10:09:49.493794",
      "status": "open"
    },
    "diskspace_alert_c_drive": {
      "ticket_id": 12901,
      "alert_type": "Disk Space Alert: C: Drive",
      "severity": "warning",
      "device_type": "server",
      "created_at": "2025-11-08T11:15:22.123456",
      "last_update": "2025-11-08T11:15:22.123456",
      "status": "open"
    }
  },
  "last_sync": "2025-11-08T10:09:49.493797"
}
```

#### The Ticket Lifecycle

**1. Creating a Ticket**
```
Alert fires → Generate alert key → Store ticket info under that key
```

When the script receives:
```
alert_type=check
alert_message=webpost01 has a script check: Script Check: test-alert-trigger that failed.
severity=error
```

It:
1. Generates alert key: `checkwebpost01_has_a_script_check_...`
2. Creates ticket in HaloPSA (returns ticket ID 12882)
3. Stores in metadata: `tickets["checkwebpost01_has_a_script_check_..."] = {ticket_id: 12882, ...}`

**2. Updating a Ticket**
```
Same alert fires again → Generate same alert key → Find existing ticket → Update it
```

When the same alert fires again:
1. Generates same alert key
2. Looks up metadata: finds ticket ID 12882
3. Updates ticket 12882 in HaloPSA instead of creating new ticket

**3. Closing a Ticket**
```
Alert resolves → Generate alert key → Find ticket → Close in HaloPSA → Remove from metadata
```

When alert resolves:
1. Generates alert key from `alert_type` + `alert_message`
2. Looks up metadata: finds ticket ID 12882
3. Sets ticket 12882 status to "Completed" in HaloPSA
4. Removes entry from metadata: `del tickets["checkwebpost01_has_a_script_check_..."]`

#### Why Alert Type and Message Are Required for Closure

**This is why you MUST provide `alert_type`, `alert_message`, and `severity` when closing tickets:**

Without these values, the script cannot:
1. ❌ Generate the correct alert key
2. ❌ Look up which ticket ID belongs to this alert
3. ❌ Close the correct ticket

**Example of what happens without them:**

```bash
# Missing alert details - WRONG!
action=close

# Script tries to build alert key with empty values
alert_key = ""  # Empty! Can't find any tickets

# Result: "No ticket found for alert"
```

```bash
# With correct alert details - CORRECT!
alert_type=check
alert_message=webpost01 has a script check: Script Check: test-alert-trigger that failed.
severity=error
action=close

# Script builds correct alert key
alert_key = "checkwebpost01_has_a_script_check_..."

# Looks up metadata and finds ticket ID 12882
# Successfully closes ticket 12882
```

#### Multiple Alerts, Multiple Tickets

This design allows one agent to have multiple open tickets for different alerts:

```json
{
  "tickets": {
    "diskspace_c_drive": {"ticket_id": 12901, "status": "open"},
    "cpu_usage_high": {"ticket_id": 12902, "status": "open"},
    "memory_usage_high": {"ticket_id": 12903, "status": "open"}
  }
}
```

Each alert has its own ticket, tracked separately. When one alert resolves, only that specific ticket closes.

#### Custom Field 42 vs Field 43

- **Field 42 (HaloPSA Ticket ID)**: Stores the ID of the **most recent** ticket
  - Simple integer: `12882`
  - Used for quick lookups
  - Updated to next ticket when one closes

- **Field 43 (Agent Metadata)**: Stores **ALL tickets** for this agent
  - Encrypted JSON with full tracking data
  - Contains multiple tickets with alert keys
  - Source of truth for ticket management

#### Troubleshooting Alert Key Issues

If closure fails with "No ticket found for alert":

1. **Check the debug output** - Look at "Tracked tickets" list
2. **Compare alert keys** - The key you're generating must match exactly
3. **Verify arguments** - Ensure `alert_type` and `alert_message` are identical to creation
4. **Check metadata** - Look at custom field 43 to see stored keys

**Common mistakes:**
- ❌ Typo in alert_message
- ❌ Different capitalization
- ❌ Missing or extra spaces
- ❌ Using different template variables on creation vs closure

**Best practice:** 
✅ Use the exact same Tactical RMM template variables for both failure and resolution:
```
# On Failure AND On Resolution - use same variables!
alert_type={{alert.alert_type}}
alert_message={{alert.message}}
severity={{alert.severity}}
```

---

## Advanced: Custom Close Notes

You can customize the close note based on the alert:

```
-action=close
-close_note=Disk space alert resolved - usage now at acceptable level
```

Or include dynamic data:

```
-action=close
-close_note=Alert resolved on {{agent.hostname}} - {{agent.client}} - {{agent.site}}
```

---

## Quick Reference Card

**Copy/Paste Ready Arguments:**

### Alert Failure (Create Ticket):
```
-agent_id={{agent.agent_id}} -json_key={{global.json_encryption_key}} -config_json={{global.halopsa_config_json}} -alert_type={{alert.alert_type}} -alert_message={{alert.message}} -severity={{alert.severity}} -script_output={{alert.stdout}} -debug=true
```

### Alert Resolution (Close Ticket):
```
-agent_id={{agent.agent_id}} -json_key={{global.json_encryption_key}} -config_json={{global.halopsa_config_json}} -action=close -close_note=Alert resolved - check returned to normal state -debug=true
```

---

## Next Steps

1. ✅ Configure both failure and resolution actions on test check
2. ✅ Test ticket creation (set exit code to 1)
3. ✅ Verify ticket has correct data and debug info
4. ✅ Test ticket closure (set exit code to 0)
5. ✅ Verify ticket closes and custom fields clear
6. ✅ Apply configuration to production checks
7. ✅ Remove `-debug=true` from production (optional)

---

**Need Help?**

- Check script output in Tactical RMM → Agents → [Agent] → Script History
- Look at ticket debug section for diagnostic data
- Verify custom fields 42 and 43 in Tactical RMM agent view
- Check HaloPSA ticket history for all updates
