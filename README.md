# GARIK SHOP

Private control panel for personal FunPay tooling.

## Current features
- Dark premium dashboard with gold visual identity and responsive layout.
- Owner-only login using a signed session cookie.
- Live overview for plugin, FunPay-key configuration, Telegram configuration and uptime.
- Plugin manifest discovery and enable/disable state.
- Telegram long-polling control bot restricted to the configured owner ID.
- Secret values are never returned by the API.
- Health endpoint at /healthz.

## Deploy on Render
Runtime: Python. Build: `pip install -r requirements.txt`. Start:
`uvicorn main:app --host 0.0.0.0 --port $PORT`

Set environment variables in Render:
- `ADMIN_PASSWORD`: unique dashboard password.
- `SESSION_SECRET`: long random value.
- `GOLDEN_KEY`: only if you have a supported and authorized FunPay integration adapter.
- `TG_TOKEN` and `USER_ID`: optional Telegram owner-control bot.

## Plugin status
Add a folder under `plugins/` containing `plugin.json`. The plugin manager discovers manifests and persists enabled state in `data/plugins.json`. The current panel does not execute plugin Python code or install/upload plugins through the browser. Add only trusted modules.

## FunPay status
This starter does not claim that a Golden Key is connected. A key being present is only a configuration check. Implement an adapter against a supported, authorized integration method before enabling account actions. Never share the key or put it in logs.
