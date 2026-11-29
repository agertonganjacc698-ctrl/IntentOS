from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class CoreModules(BuildHookInterface):
    """Ship the same workspace and routing code as the CLI, in a private namespace."""

    def initialize(self, version, build_data):
        package = Path("src/intentos_mcp/_core")
        root = Path(self.root)
        if (root / package / "routing.py").is_file():
            return  # A source distribution already contains the core.
        core = root.parents[1] / "src" / "intentos"
        destination = package if self.target_name == "sdist" else Path("intentos_mcp/_core")
        for name in ("__init__", "domain", "routing", "workspace", "project", "profile", "translate", "handoff", "review", "model", "codex_model"):
            filename = f"{name}.py"
            build_data["force_include"][str(core / filename)] = (destination / filename).as_posix()
