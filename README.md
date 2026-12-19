# Cardinal X

Independent control panel foundation for personal FunPay tooling.

## Features
- Owner-only web dashboard with signed session cookie.
- Plugin discovery and enable/disable state.
- Telegram long-polling control bot restricted to USER_ID.
- Environment-only secret configuration; Golden Key and bot token are never returned by API.
- Health endpoint at /healthz.

## Deploy on Render
Runtime: Python. Build: `pip install -r requirements.txt`. Start:
`uvicorn main:app --host 0.0.0.0 --port $PORT`

Set environment variables in Render:
- `ADMIN_PASSWORD`: unique dashboard password.
- `SESSION_SECRET`: long random value.
- `GOLDEN_KEY`: only if you have a supported and authorized FunPay integration adapter.
- `TG_TOKEN` and `USER_ID`: optional Telegram owner-control bot.

## Plugins
Add a folder under `plugins/` containing `plugin.json`. The plugin manager discovers manifests and persists enabled state in `data/plugins.json`. Add only trusted code. Plugin execution and route registration must be explicitly wired into the core before a module can run code.

## FunPay integration status
This starter does not claim that a Golden Key is connected. A key being present is only a configuration check. Implement an adapter against a supported, authorized integration method before enabling account actions. Never share the key or put it in logs.
