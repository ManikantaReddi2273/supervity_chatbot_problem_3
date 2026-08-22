# Technical — CloudDesk FAQ

**Product:** CloudDesk (fictional SaaS project management platform)  
**Category:** technical

---

## System status and downtime

- Check live status at `https://status.clouddesk.example`.
- Planned maintenance is announced at least **48 hours** in advance via email and the status page.
- Most maintenance windows are **Sundays 02:00–04:00 UTC**.
- During an outage, the app may show “Temporarily unavailable.” Work is not lost; sync resumes when service returns.

### What should I do during an outage?
1. Check the status page for incident updates.
2. Avoid repeatedly refreshing or re-submitting forms.
3. If the incident is unresolved for more than 2 hours, contact `support@clouddesk.example` with your workspace ID.

---

## Common API errors

CloudDesk’s public API base URL: `https://api.clouddesk.example/v1`

| HTTP status | Meaning | Typical fix |
|-------------|---------|-------------|
| 400 | Bad request / invalid payload | Validate JSON fields against the API docs |
| 401 | Unauthorized | Check API key or regenerate it in **Settings → Developers** |
| 403 | Forbidden | Your plan or role lacks permission for that endpoint |
| 404 | Not found | Wrong resource ID or deleted project |
| 429 | Rate limited | Wait and retry; see rate limits below |
| 500 | Server error | Retry with backoff; check status page |

### Rate limits
- Starter: **60 requests / minute**
- Growth: **300 requests / minute**
- Business: **1,000 requests / minute**

When rate limited, the response includes a `Retry-After` header (seconds). Use exponential backoff.

### API keys
- Create and revoke keys under **Settings → Developers → API keys**.
- Keys are shown **once** at creation. Store them securely.
- Never embed keys in client-side (browser) code.
- Compromised key? Revoke it immediately and create a new one.

---

## Integrations

CloudDesk supports built-in integrations with:

- Slack (notifications and /clouddesk slash commands)
- Google Calendar (task due-date sync)
- GitHub (link commits and PRs to tasks)
- Zapier (custom automation workflows)

### How do I connect an integration?
Go to **Settings → Integrations**, choose the service, and complete OAuth authorization.

### Integration disconnected or failing?
1. Re-authorize the integration from **Settings → Integrations**.
2. Confirm the connected account still has admin access on the third-party side.
3. For Slack: ensure the CloudDesk bot is invited to the target channel.
4. For GitHub: confirm the CloudDesk GitHub App is installed on the correct org/repo.

Webhook URL for custom integrations (Business plan):  
`https://api.clouddesk.example/v1/webhooks/{workspace_id}`

---

## Sync and desktop / mobile apps

- The web app is the primary client. Desktop and mobile apps sync over HTTPS.
- If tasks appear missing: force refresh, then check **Filters** (you may have an active filter hiding items).
- Offline edits on mobile queue locally and sync when connectivity returns.
- Clear conflict: the **last successful server write** wins; conflicting local drafts are kept under **Activity → Sync conflicts** for 7 days.

---

## Performance issues

If CloudDesk feels slow:

1. Disable unused browser extensions.
2. Confirm you are not on a VPN that blocks `*.clouddesk.example`.
3. Large workspaces (10k+ tasks): use project filters or list views instead of loading “All tasks.”
4. Still slow after 15 minutes? Note your browser, workspace ID, and approximate time, then contact support.
