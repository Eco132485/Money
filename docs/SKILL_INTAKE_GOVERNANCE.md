# Skill Intake Governance

This repository is public. This document describes a generic, read-only intake process; it contains no private RELION architecture, credentials, or trading configuration.

## Current boundary

The registry at `governance/skill-registry.json` is a discovery list, not an installer. Entries remain `discovered`. The validator reads local JSON only: it makes no network requests, installs no packages, and never imports or executes a candidate skill.

## Required review before adoption

For each candidate, a human reviewer must record:

1. Exact source repository and reviewed commit or release.
2. Repository licence and any separate licence covering bundled skill content.
3. Dependencies, install scripts, build hooks, and runtime behaviour.
4. Requested filesystem, shell, network, browser, and credential permissions.
5. Network destinations and data that may leave the environment.
6. Cost classification, including model/API quotas and paid-tier traps.
7. Isolated test evidence, rollback method, and named approval reference.

Do not infer the licence of every bundled skill from the parent repository's licence.

## Lifecycle

`discovered → reviewed → approved → installed → verified → enabled`

Candidates may also be suspended or retired. A transition is not automatic. Discovery never grants execution permission.

## Hard defaults

- No bulk installation.
- No paid services or paid overages.
- No production activation.
- No integration with trading execution.
- Empty permission list by default.
- No credentials in source control, registry entries, test fixtures, or issue comments.

The validator deliberately rejects attempts to relax these policy flags. It also rejects permission requests or review claims on discovered entries and requires evidence for enabled entries. Enabling remains blocked while production activation is disabled.

## Validation

Run:

```bash
python scripts/validate_skill_registry.py
pytest -q tests/test_skill_registry.py
```

These checks validate governance metadata only. They are not a malware scanner, dependency audit, sandbox, or substitute for source review.

## Scope separation

This public repository is not a mirror of any private repository. Keep private source code, internal architecture, credentials, user data, and proprietary documentation out of this repository. The paper-trading application and its risk controls are outside the scope of this governance utility.
