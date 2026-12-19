import json
from pathlib import Path

class PluginManager:
    def __init__(self, root: Path, state_file: Path):
        self.root = root
        self.state_file = state_file
        self.plugins = {}
        self.state_file.parent.mkdir(parents=True, exist_ok=True)

    def _state(self):
        try:
            return json.loads(self.state_file.read_text("utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save(self, state):
        self.state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2), "utf-8")

    def discover(self):
        state = self._state()
        self.plugins = {}
        self.root.mkdir(parents=True, exist_ok=True)
        for folder in self.root.iterdir():
            manifest = folder / "plugin.json"
            if not folder.is_dir() or not manifest.exists():
                continue
            try:
                data = json.loads(manifest.read_text("utf-8"))
                name = str(data["name"])
                self.plugins[name] = {
                    "name": name,
                    "title": str(data.get("title", name)),
                    "description": str(data.get("description", "")),
                    "version": str(data.get("version", "1.0.0")),
                    "enabled": bool(state.get(name, data.get("enabled", False))),
                    "folder": folder.name
                }
            except (ValueError, KeyError, OSError):
                continue

    def list_plugins(self):
        return list(self.plugins.values())

    def summary(self):
        items = self.list_plugins()
        return {"total": len(items), "enabled": sum(1 for x in items if x["enabled"])}

    def set_enabled(self, name, enabled):
        if name not in self.plugins:
            raise KeyError(name)
        state = self._state()
        state[name] = enabled
        self._save(state)
        self.plugins[name]["enabled"] = enabled
        return {"ok": True, "name": name, "enabled": enabled}
