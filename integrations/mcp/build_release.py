"""Build the wheel and its shareable installation bundle from the current core."""

import argparse
import subprocess
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


def main() -> None:
    project = Path(__file__).resolve().parent
    with (project / "pyproject.toml").open("rb") as manifest:
        version = tomllib.load(manifest)["project"]["version"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=project.parents[1] / "dist")
    output = parser.parse_args().out_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    destination = output / f"IntentOS-MCP-{version}.zip"
    with TemporaryDirectory(dir=output) as staging:
        subprocess.run(["uv", "build", "--out-dir", staging, str(project)], check=True)
        stage = Path(staging)
        wheel, = stage.glob("*.whl")
        bundle = stage / destination.name
        with ZipFile(bundle, "w", compression=ZIP_DEFLATED) as archive:
            archive.write(wheel, wheel.name)
            archive.write(project.parents[1] / "LICENSE", "LICENSE")
            archive.write(project / "README.md", "使用说明.md")
            archive.write(project / "assets/workflow-v2.webp", "assets/workflow-v2.webp")
            archive.write(project / "dsh.patch.yml", "dsh.patch.yml")
            archive.write(project / "skills/intentos/SKILL.md", "skills/intentos/SKILL.md")
        bundle.replace(destination)
    print(destination)


if __name__ == "__main__":
    main()
