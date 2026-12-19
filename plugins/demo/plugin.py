"""Example plugin entrypoint. Add trusted plugin code here and register it from the core when needed."""

def register(app):
    @app.get("/api/plugin/demo/ping")
    async def ping():
        return {"plugin": "demo", "ok": True}
