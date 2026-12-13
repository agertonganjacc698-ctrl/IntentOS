from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class CoreModules(BuildHookInterface):
    """Ship the same workspace and routing code as the CLI, in a private namespace."""

    def initialize(self, version, build_data):
        package = Path("src/intentos_mcp/_core")
        root = Path(self.root)
        if (root / package / "routing.py").is_file():
            return  # A source distribution already contains the core.
        repository = root.parents[1]
        core = repository / "src" / "intentos"
        if not (core / "routing.py").is_file():
            raise FileNotFoundError("Build from the IntentOS repository or its MCP source distribution")
        license_path = "LICENSE" if self.target_name == "sdist" else "intentos_mcp/LICENSE"
        build_data["force_include"][str(repository / "LICENSE")] = license_path
        destination = package if self.target_name == "sdist" else Path("intentos_mcp/_core")
        for module in sorted(core.glob("*.py")):
            if module.name not in {"api.py", "cli.py"}:
                build_data["force_include"][str(module)] = (destination / module.name).as_posix()
