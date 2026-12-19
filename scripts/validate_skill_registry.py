"""Validate the public skill-intake registry without installing or executing skills."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

REGISTRY = Path(__file__).resolve().parents[1] / "governance" / "skill-registry.json"
STATUSES = {"discovered", "reviewed", "approved", "installed", "verified", "enabled", "suspended", "retired"}
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def validate_registry(data: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["registry must be an object"]
    if data.get("schema_version") != 1:
        errors.append("schema_version must equal 1")

    policy = data.get("policy")
    if not isinstance(policy, dict):
        errors.append("policy must be an object")
        policy = {}
    for key in (
        "allow_bulk_install",
        "allow_paid_services",
        "allow_production_activation",
        "allow_trading_integration",
    ):
        if policy.get(key) is not False:
            errors.append(f"policy.{key} must remain false")
    if policy.get("default_permissions") != []:
        errors.append("policy.default_permissions must be an empty list")

    candidates = data.get("candidates")
    if not isinstance(candidates, list):
        return errors + ["candidates must be a list"]

    seen: set[str] = set()
    for index, item in enumerate(candidates):
        prefix = f"candidates[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix} must be an object")
            continue
        candidate_id = item.get("id")
        if not isinstance(candidate_id, str) or not ID_PATTERN.fullmatch(candidate_id):
            errors.append(f"{prefix}.id must be a lowercase kebab-case identifier")
        elif candidate_id in seen:
            errors.append(f"duplicate candidate id: {candidate_id}")
        else:
            seen.add(candidate_id)

        source = item.get("source", "")
        parsed = urlparse(source if isinstance(source, str) else "")
        path_parts = [part for part in parsed.path.split("/") if part]
        if (
            parsed.scheme != "https"
            or parsed.netloc != "github.com"
            or len(path_parts) != 2
            or not all(part not in {".", ".."} for part in path_parts)
        ):
            errors.append(f"{prefix}.source must identify an HTTPS GitHub owner/repository path")

        status = item.get("status")
        if status not in STATUSES:
            errors.append(f"{prefix}.status is invalid")

        permissions = item.get("permissions")
        if not isinstance(permissions, list):
            errors.append(f"{prefix}.permissions must be a list")
        elif status == "discovered" and permissions:
            errors.append(f"{prefix}: discovered candidates cannot request permissions")

        if status == "discovered":
            for key in ("reviewed_commit", "approval_reference", "test_evidence"):
                if item.get(key):
                    errors.append(f"{prefix}: discovered candidates cannot claim {key}")

        if status in {"reviewed", "approved", "installed", "verified", "enabled"}:
            for key in ("reviewed_commit", "test_evidence"):
                if not isinstance(item.get(key), str) or not item[key].strip():
                    errors.append(f"{prefix}: {status} candidates require {key}")

        if status in {"approved", "installed", "verified", "enabled"}:
            key = "approval_reference"
            if not isinstance(item.get(key), str) or not item[key].strip():
                errors.append(f"{prefix}: {status} candidates require {key}")

        if status == "enabled":
            if item.get("cost") not in {"free", "known_paid"}:
                errors.append(f"{prefix}: enabled candidates require a known cost classification")
            if policy.get("allow_production_activation") is not True:
                errors.append(f"{prefix}: enabled status is blocked by production policy")

    return errors


def main() -> int:
    try:
        data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Registry could not be read: {exc}", file=sys.stderr)
        return 2
    errors = validate_registry(data)
    if errors:
        print("\n".join(f"ERROR: {error}" for error in errors), file=sys.stderr)
        return 1
    print(f"Skill registry valid: {len(data['candidates'])} discovered candidate(s); no skills executed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
