"""Release helper for the Molpro Input Generator plugin.

Subcommands (invoked by .github/workflows/release.yml):
  verify  -- check that a version string matches PLUGIN_VERSION in the source
  package -- build the deterministic release ZIP
  publish -- create (or update) the GitHub release for the version tag
  notify  -- send a repository_dispatch to the moleditpy-plugins registry

The layout/policy comes from scripts/release-config.json.
"""

import argparse
import ast
import fnmatch
import json
import os
import re
import subprocess
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "scripts" / "release-config.json").read_text("utf-8"))
VERSION_RE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:a[0-9]+|b[0-9]+|rc[0-9]+)?")


def plugin_version():
    tree = ast.parse((ROOT / CONFIG["source"]).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "PLUGIN_VERSION"
            for t in node.targets
        ):
            return ast.literal_eval(node.value)
    raise ValueError("PLUGIN_VERSION not found in " + CONFIG["source"])


def verify(version):
    if not VERSION_RE.fullmatch(version):
        raise ValueError(f"Invalid release version: {version}")
    actual = plugin_version()
    if actual != version:
        raise ValueError(
            f"Requested version {version} does not match PLUGIN_VERSION {actual}"
        )
    print(f"Version OK: {version}")


def package(version):
    verify(version)
    package_dir = ROOT / CONFIG["package"]
    output = ROOT / CONFIG["archive"].format(version=version)
    excluded = ["*/__pycache__/*", "*/settings.json", "*.pyc",
                *CONFIG.get("exclude", [])]
    entries = {}
    for path in sorted(package_dir.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT).as_posix()
        if any(fnmatch.fnmatch(relative, pat) for pat in excluded):
            continue
        if path.is_symlink():
            raise ValueError(f"Symlinks are not release inputs: {path}")
        entries[relative] = path
    for name in CONFIG.get("include", []):
        path = ROOT / name
        if not path.is_file():
            raise FileNotFoundError(path)
        entries[(Path(CONFIG["package"]) / name).as_posix()] = path
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, path in sorted(entries.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    print(output.name)
    return output


def publish(version):
    verify(version)
    assets = [CONFIG["archive"].format(version=version)]
    for name in assets:
        if not (ROOT / name).is_file():
            raise FileNotFoundError(name)
    tag = "v" + version
    exists = subprocess.run(
        ["gh", "release", "view", tag], cwd=ROOT,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
    ).returncode == 0
    if exists:
        command = ["gh", "release", "upload", tag, *assets, "--clobber"]
    else:
        command = ["gh", "release", "create", tag, "--verify-tag",
                   "--title", f"{CONFIG['title']} {version}",
                   "--generate-notes", *assets]
    subprocess.run(command, cwd=ROOT, check=True)


def notify(version):
    verify(version)
    token = os.environ.get("REGISTRY_PAT")
    if not token:
        print("REGISTRY_PAT not set; skipping registry notification")
        return
    repo = subprocess.run(
        ["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.strip()
    payload = json.dumps({
        "event_type": "plugin-release",
        "client_payload": {"repo": repo, "tag": "v" + version},
    }).encode("utf-8")
    request = urllib.request.Request(
        f"https://api.github.com/repos/{CONFIG['registry_repo']}/dispatches",
        data=payload, method="POST",
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(request) as response:
        print(f"Registry dispatch sent: HTTP {response.status}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("verify", "package", "publish", "notify"):
        sub.add_parser(name).add_argument("--version", required=True)
    args = parser.parse_args()
    {"verify": verify, "package": package,
     "publish": publish, "notify": notify}[args.command](args.version)


if __name__ == "__main__":
    main()
