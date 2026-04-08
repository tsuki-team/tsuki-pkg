#!/usr/bin/env python3
"""
validate_packages.py — tsuki-pkg CI

Validates every entry in packages.json:
  - libs/<name>/v<version>/godotinolib.toml must exist and be valid TOML.
  - At least one example directory must contain a main.go file.
  - No duplicate package names.

Exit code: 0 = all OK, 1 = one or more errors.
"""

import json
import sys
import os

try:
    import tomllib          # Python 3.11+
except ImportError:
    try:
        import tomli as tomllib  # pip install tomli
    except ImportError:
        tomllib = None

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PACKAGES_JSON = os.path.join(REPO_ROOT, "packages.json")
LIBS_DIR = os.path.join(REPO_ROOT, "libs")

errors = []

# ── Load packages.json ────────────────────────────────────────────────────────

if not os.path.exists(PACKAGES_JSON):
    print("ERROR: packages.json not found at repo root", file=sys.stderr)
    sys.exit(1)

with open(PACKAGES_JSON) as f:
    index = json.load(f)

packages = index.get("packages", {})

# ── Check for duplicate names (JSON keys are unique by spec, but guard anyway)
seen = set()
for name in packages:
    if name in seen:
        errors.append(f"duplicate package name in packages.json: {name!r}")
    seen.add(name)

# ── Validate each package ─────────────────────────────────────────────────────

for name, meta in packages.items():
    latest = meta.get("latest", "")
    versions = meta.get("versions", {})

    if not latest:
        errors.append(f"[{name}] missing 'latest' field")
        continue
    if latest not in versions:
        errors.append(f"[{name}] 'latest' version {latest!r} not in versions map")

    for version in versions:
        # Path: libs/<name>/v<version>/godotinolib.toml
        toml_path = os.path.join(LIBS_DIR, name, f"v{version}", "godotinolib.toml")
        if not os.path.exists(toml_path):
            errors.append(f"[{name}@{version}] godotinolib.toml not found at {toml_path}")
            continue

        # Validate TOML is parseable
        if tomllib is not None:
            try:
                with open(toml_path, "rb") as f:
                    tomllib.load(f)
            except Exception as e:
                errors.append(f"[{name}@{version}] invalid TOML in godotinolib.toml: {e}")

        # At least one example with a main.go
        examples_dir = os.path.join(LIBS_DIR, name, f"v{version}", "examples")
        found_example = False
        if os.path.isdir(examples_dir):
            for ex in os.listdir(examples_dir):
                main_go = os.path.join(examples_dir, ex, "main.go")
                if os.path.exists(main_go):
                    found_example = True
                    break
        if not found_example:
            errors.append(
                f"[{name}@{version}] no example with main.go found under {examples_dir}"
            )

# ── Report ────────────────────────────────────────────────────────────────────

if errors:
    print(f"\n❌ {len(errors)} validation error(s) in packages.json:\n", file=sys.stderr)
    for e in errors:
        print(f"  • {e}", file=sys.stderr)
    print(file=sys.stderr)
    sys.exit(1)

print(f"✅ packages.json OK — {len(packages)} package(s) validated.")
sys.exit(0)