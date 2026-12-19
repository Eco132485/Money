import copy
import json
import subprocess
import sys
from pathlib import Path

from scripts.validate_skill_registry import REGISTRY, validate_registry


def registry():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def test_committed_registry_is_valid():
    assert validate_registry(registry()) == []


def test_duplicate_ids_are_rejected():
    data = registry()
    data["candidates"].append(copy.deepcopy(data["candidates"][0]))
    assert any("duplicate candidate id" in error for error in validate_registry(data))


def test_default_deny_policy_cannot_be_relaxed():
    data = registry()
    data["policy"]["allow_paid_services"] = True
    data["policy"]["allow_bulk_install"] = True
    assert len(validate_registry(data)) >= 2


def test_discovered_candidate_cannot_request_permissions_or_claim_review():
    data = registry()
    data["candidates"][0]["permissions"] = ["shell"]
    data["candidates"][0]["reviewed_commit"] = "abc123"
    errors = validate_registry(data)
    assert any("cannot request permissions" in error for error in errors)
    assert any("cannot claim reviewed_commit" in error for error in errors)


def test_reviewed_candidate_requires_commit_and_test_evidence():
    data = registry()
    data["candidates"][0]["status"] = "reviewed"
    errors = validate_registry(data)
    assert any("reviewed candidates require reviewed_commit" in error for error in errors)
    assert any("reviewed candidates require test_evidence" in error for error in errors)


def test_approved_candidate_requires_all_review_and_approval_evidence():
    data = registry()
    data["candidates"][0]["status"] = "approved"
    errors = validate_registry(data)
    assert any("approved candidates require reviewed_commit" in error for error in errors)
    assert any("approved candidates require test_evidence" in error for error in errors)
    assert any("approved candidates require approval_reference" in error for error in errors)


def test_github_source_must_identify_owner_and_repository():
    data = registry()
    data["candidates"][0]["source"] = "https://github.com/"
    assert any("owner/repository path" in error for error in validate_registry(data))
    data["candidates"][0]["source"] = "https://github.com/example"
    assert any("owner/repository path" in error for error in validate_registry(data))


def test_enabled_candidate_requires_evidence_and_policy_approval():
    data = registry()
    candidate = data["candidates"][0]
    candidate["status"] = "enabled"
    candidate["cost"] = "free"
    errors = validate_registry(data)
    assert any("enabled candidates require reviewed_commit" in error for error in errors)
    assert any("enabled candidates require approval_reference" in error for error in errors)
    assert any("enabled candidates require test_evidence" in error for error in errors)
    assert any("blocked by production policy" in error for error in errors)


def test_validator_cli_is_read_only_and_passes():
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, str(root / "scripts" / "validate_skill_registry.py")],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "no skills executed" in result.stdout
