# Account Access — CloudDesk FAQ

**Product:** CloudDesk (fictional SaaS project management platform)  
**Category:** account access

---

## Password reset

### How do I reset my password?
1. Go to the login page and click **Forgot password**.
2. Enter the email address on your CloudDesk account.
3. Open the reset link emailed to you (valid for **60 minutes**).
4. Choose a new password (minimum **12 characters**, including a number and a symbol).
5. Sign in with the new password.

If you do not see the email:

- Check spam / junk folders
- Wait up to 10 minutes and request another reset
- Confirm you are using the email originally invited to the workspace

Workspace admins **cannot** view your password. They can only send a new invite or remove your seat.

---

## Two-factor authentication (2FA)

CloudDesk supports 2FA via authenticator apps (TOTP), such as Google Authenticator, Authy, or 1Password.

### How do I enable 2FA?
1. Go to **Settings → Security → Two-factor authentication**.
2. Click **Enable 2FA**.
3. Scan the QR code with your authenticator app.
4. Enter the 6-digit code to confirm.
5. Save the **backup codes** in a safe place (shown once).

### How do I sign in with 2FA?
After entering your password, enter the current 6-digit code from your authenticator app.

### Lost access to my authenticator?
Use one of your **backup codes**. Each backup code works only once.  
If you have no backup codes left, contact `support@clouddesk.example` from your account email. Identity verification is required before 2FA can be reset.

### Can my admin reset my 2FA?
Workspace admins can **request** a 2FA reset for a member, but CloudDesk support must approve it after verifying ownership. Admins cannot disable another user’s 2FA themselves.

---

## Locked accounts

Your account may lock after **5 failed login attempts** within 15 minutes.

### How do I unlock?
- Wait **30 minutes** for an automatic unlock, then try again, or
- Use **Forgot password** to reset credentials (recommended if you are unsure of the password)

If the account remains locked after waiting and resetting:

1. Confirm you are not hitting a corporate SSO issue (see SSO section).
2. Email `support@clouddesk.example` with your account email and approximate lock time.

Accounts locked for **security review** (suspicious activity) require support verification and may take up to 1 business day.

---

## Invites and joining a workspace

- New users join via an invite email from a workspace admin.
- Invite links expire after **7 days**.
- If an invite expired, ask an admin to resend it from **Settings → Members**.
- One email can belong to multiple workspaces; pick the workspace after login from the workspace switcher.

---

## Single sign-on (SSO)

- SSO (SAML) is available on the **Business** plan.
- When SSO is enforced, password login is disabled for that workspace.
- Use **Sign in with SSO** and enter your company email domain.
- SSO login issues are usually caused by an expired IdP certificate or incorrect ACS URL — ask your IT admin to re-check the CloudDesk SSO settings under **Settings → Security → SSO**.

---

## Session and device access

- You can view active sessions under **Settings → Security → Sessions**.
- Click **Sign out of all devices** to revoke every session except the current one.
- Sessions expire after **14 days** of inactivity, or immediately when you change your password.
