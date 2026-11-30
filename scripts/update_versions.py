#!/usr/bin/env python3
"""Check upstream releases and update version + SHA256 checksum in role defaults.

Usage:
  scripts/update_versions.py                 # dry run for all components except prometheus
  scripts/update_versions.py --apply         # write changes
  scripts/update_versions.py loki alloy      # only the named components
  scripts/update_versions.py prometheus      # prometheus is skipped unless named (we track the LTS line)

Needs the `gh` CLI (authenticated) for the latest release lookup.
"""
import argparse
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# name: (repo, defaults file, version var, checksum var, checksums file name, archive name)
# {v} is the version without the leading "v".
COMPONENTS = {
    "loki": ("grafana/loki", "roles/loki/defaults/main.yml", "loki_version",
             "loki_archive_checksum", "SHA256SUMS", "loki-linux-amd64.zip"),
    "alloy": ("grafana/alloy", "roles/alloy/defaults/main.yml", "alloy_version",
              "alloy_archive_checksum", "SHA256SUMS", "alloy-linux-amd64.zip"),
    "alertmanager": ("prometheus/alertmanager", "roles/alertmanager/defaults/main.yml", "alertmanager_version",
                     "alertmanager_archive_checksum", "sha256sums.txt", "alertmanager-{v}.linux-amd64.tar.gz"),
    "node_exporter": ("prometheus/node_exporter", "roles/node_exporter/defaults/main.yml", "node_exporter_version",
                      "node_exporter_archive_checksum", "sha256sums.txt", "node_exporter-{v}.linux-amd64.tar.gz"),
    "prometheus": ("prometheus/prometheus", "roles/prometheus/defaults/main.yml", "prometheus_version",
                   "prometheus_archive_checksum", "sha256sums.txt", "prometheus-{v}.linux-amd64.tar.gz"),
    "trivy": ("aquasecurity/trivy", "roles/vuln_scanner/defaults/main.yml", "vuln_scanner_trivy_version",
              "vuln_scanner_trivy_archive_checksum", "trivy_{v}_checksums.txt", "trivy_{v}_Linux-64bit.tar.gz"),
}
DEFAULT_SKIP = {"prometheus"}


def latest_tag(repo):
    out = subprocess.check_output(["gh", "api", f"repos/{repo}/releases/latest", "--jq", ".tag_name"], text=True)
    return out.strip()


def checksum(repo, tag, sums_name, archive):
    url = f"https://github.com/{repo}/releases/download/{tag}/{sums_name}"
    with urllib.request.urlopen(url, timeout=60) as r:
        for line in r.read().decode().splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[1].lstrip("*") == archive:
                return parts[0]
    raise RuntimeError(f"{archive} not found in {url}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("components", nargs="*", choices=list(COMPONENTS), help="default: all but prometheus")
    ap.add_argument("--apply", action="store_true", help="write changes (default is dry run)")
    args = ap.parse_args()
    names = args.components or [n for n in COMPONENTS if n not in DEFAULT_SKIP]
    changed = False
    for name in names:
        repo, rel, vvar, cvar, sums, archive = COMPONENTS[name]
        path = ROOT / rel
        text = path.read_text()
        m = re.search(rf'^{vvar}: "([^"]+)"', text, re.M)
        current = m.group(1)
        tag = latest_tag(repo)
        new = tag.lstrip("v")
        if new == current:
            print(f"{name}: {current} is up to date")
            continue
        digest = checksum(repo, tag, sums.format(v=new), archive.format(v=new))
        print(f"{name}: {current} -> {new}")
        changed = True
        if args.apply:
            text = re.sub(rf'^{vvar}: "[^"]+"', f'{vvar}: "{new}"', text, flags=re.M)
            text = re.sub(rf'^{cvar}: "[^"]+"', f'{cvar}: "sha256:{digest}"', text, flags=re.M)
            text = re.sub(rf'(releases/download/)v[^/]+(/\S*)', rf'\g<1>{tag}\g<2>', text)
            path.write_text(text)
    if changed and not args.apply:
        print("dry run, use --apply to write")


if __name__ == "__main__":
    sys.exit(main())
