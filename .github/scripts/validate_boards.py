#!/usr/bin/env python3
"""
validate_boards.py — tsuki-pkg CI

Validates every entry in boards.json:
  - boards/<id>/v<version>/tsuki_board.toml must exist and be valid TOML.
  - No duplicate board IDs.

Exit code: 0 = all OK, 1 = one or more errors.
"""

import json
import sys
import os

try:
    import tomllib
except ImportError:
    try:
        import tomli as tomllib
    except ImportError:
        tomllib = None

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOARDS_JSON = os.path.join(REPO_ROOT, "boards.json")
BOARDS_DIR = os.path.join(REPO_ROOT, "boards")

errors = []

# ── Load boards.json ──────────────────────────────────────────────────────────

if not os.path.exists(BOARDS_JSON):
    print("ERROR: boards.json not found at repo root", file=sys.stderr)
    sys.exit(1)

with open(BOARDS_JSON) as f:
    index = json.load(f)

boards = index.get("boards", {})

# ── Check for duplicates ──────────────────────────────────────────────────────

seen = set()
for board_id in boards:
    if board_id in seen:
        errors.append(f"duplicate board ID in boards.json: {board_id!r}")
    seen.add(board_id)

# ── Validate each board ───────────────────────────────────────────────────────

for board_id, meta in boards.items():
    latest = meta.get("latest", "")
    versions = meta.get("versions", {})

    if not latest:
        errors.append(f"[{board_id}] missing 'latest' field")
        continue
    if latest not in versions:
        errors.append(f"[{board_id}] 'latest' version {latest!r} not in versions map")

    for version in versions:
        # Path: boards/<id>/v<version>/tsuki_board.toml
        toml_path = os.path.join(BOARDS_DIR, board_id, f"v{version}", "tsuki_board.toml")
        if not os.path.exists(toml_path):
            errors.append(
                f"[{board_id}@{version}] tsuki_board.toml not found at {toml_path}"
            )
            continue

        if tomllib is not None:
            try:
                with open(toml_path, "rb") as f:
                    tomllib.load(f)
            except Exception as e:
                errors.append(f"[{board_id}@{version}] invalid TOML in tsuki_board.toml: {e}")

# ── Report ────────────────────────────────────────────────────────────────────

if errors:
    print(f"\n❌ {len(errors)} validation error(s) in boards.json:\n", file=sys.stderr)
    for e in errors:
        print(f"  • {e}", file=sys.stderr)
    print(file=sys.stderr)
    sys.exit(1)

print(f"✅ boards.json OK — {len(boards)} board(s) validated.")
sys.exit(0)