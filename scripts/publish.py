"""Add one GitHub release of a provider fork to this registry.

Writes the provider registry protocol documents for the release:
v1/providers/<namespace>/<type>/versions and one
v1/providers/<namespace>/<type>/<version>/download/<os>/<arch> per zip.
The zips, SHA256SUMS and its signature stay on the release; the documents
point at them.

usage: publish.py <owner/repo> <tag> <namespace> <type>
"""

import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY = ROOT / "keys" / "signing-key.asc"


def fetch(url):
    request = urllib.request.Request(url)
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request) as response:
        return response.read()


def key_id():
    out = subprocess.run(
        ["gpg", "--with-colons", "--show-keys", str(KEY)],
        check=True, capture_output=True, text=True,
    ).stdout
    return next(line.split(":")[4] for line in out.splitlines() if line.startswith("pub:"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


def main(repo, tag, namespace, provider_type):
    release = json.loads(fetch(f"https://api.github.com/repos/{repo}/releases/tags/{tag}"))
    assets = {asset["name"]: asset["browser_download_url"] for asset in release["assets"]}
    version = tag.removeprefix("v")
    prefix = f"terraform-provider-{provider_type}_{version}"

    shasums_url = assets[f"{prefix}_SHA256SUMS"]
    signature_url = assets[f"{prefix}_SHA256SUMS.sig"]
    manifest = json.loads(fetch(assets[f"{prefix}_manifest.json"]))
    protocols = manifest["metadata"]["protocol_versions"]
    keys = {"gpg_public_keys": [{"key_id": key_id(), "ascii_armor": KEY.read_text()}]}

    provider_dir = ROOT / "v1" / "providers" / namespace / provider_type
    platforms = []
    for line in fetch(shasums_url).decode().splitlines():
        shasum, filename = line.split()
        match = re.fullmatch(re.escape(prefix) + r"_([a-z0-9]+)_([a-z0-9]+)\.zip", filename)
        if not match:
            continue
        os_name, arch = match.groups()
        platforms.append({"os": os_name, "arch": arch})
        write_json(provider_dir / version / "download" / os_name / arch, {
            "protocols": protocols,
            "os": os_name,
            "arch": arch,
            "filename": filename,
            "download_url": assets[filename],
            "shasums_url": shasums_url,
            "shasums_signature_url": signature_url,
            "shasum": shasum,
            "signing_keys": keys,
        })

    versions_path = provider_dir / "versions"
    versions = json.loads(versions_path.read_text())["versions"] if versions_path.exists() else []
    versions = [v for v in versions if v["version"] != version]
    versions.append({"version": version, "protocols": protocols, "platforms": platforms})
    write_json(versions_path, {"versions": versions})
    print(f"published {namespace}/{provider_type} {version}: {len(platforms)} platforms")


if __name__ == "__main__":
    main(*sys.argv[1:])
