# GARIK SHOP

Private owner control panel for personal FunPay tooling.

## Current features
- Premium responsive dashboard with GARIK SHOP branding.
- Owner login using a signed session cookie.
- Live overview for plugin, FunPay configuration, Telegram configuration and uptime.
- Plugin manifest discovery and enable/disable state.
- Telegram long-polling control bot restricted to the configured owner ID.
- Telegram Bot API token verification endpoint and dashboard button (does not reveal the token).
- Dashboard reports whether ADMIN_PASSWORD and SESSION_SECRET are configured.
- Read-only FunPay session verification using the account page.
- Displays the authenticated FunPay username, account ID when available, visible balance and active-sales badge.
- Secrets are never returned by the API or written to logs.
- Health endpoint at /healthz.

## Deploy on Render
Runtime: Python. Build: `pip install -r requirements.txt`. Start:
`uvicorn main:app --host 0.0.0.0 --port $PORT`

Set environment variables in Render:
- `ADMIN_PASSWORD`: unique dashboard password.
- `SESSION_SECRET`: persistent random value; generate locally with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Keep it private and do not commit it.
- `GOLDEN_KEY`: FunPay session cookie, stored only in Render Environment.
- `FUNPAY_USER_AGENT`: optional browser User-Agent matching the browser session.
- `TG_TOKEN` and `USER_ID`: optional Telegram owner-control bot.

## FunPay integration scope
The current adapter makes a read-only request to the FunPay account page and checks whether the session is authenticated. It does not create, edit, bump, buy, sell, refund, message, or withdraw. FunPay does not provide a stable official public API; page structure may change, so the parser may need maintenance. Do not use this tool to automate prohibited listings or gambling-related activity, and follow FunPay's rules.

## Plugin status
Add a folder under `plugins/` containing `plugin.json`. The plugin manager discovers manifests and persists enabled state in `data/plugins.json`. The current panel does not execute plugin Python code or install/upload plugins through the browser. Add only trusted modules.

## Security
Never paste `GOLDEN_KEY` or `TG_TOKEN` into chat, commit them to GitHub, or include them in logs. If a key is exposed, revoke the session in FunPay and create a fresh one.


## Telegram verification
The Integrations page can call Telegram's `getMe` endpoint to validate `TG_TOKEN` and display the bot username. The bot starts polling only when both `TG_TOKEN` and `USER_ID` are configured and the token validates. The token is never returned to the browser.
