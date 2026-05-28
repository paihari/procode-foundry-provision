"""Layer 3 (CI/CD) validation gate.

Two checks run before any agent is allowed to deploy:
  1. Schema validation  - the YAML matches schemas/agent.schema.json
  2. Policy validation   - the definition stays inside the platform allow-lists
                           (model allowed, tools allowed, guardrails required,
                           logging required, approval gates required,
                           deployment consistency)

Usage:
    python -m src.validate_schema agents/platform-standards-agent.yaml
    python -m src.validate_schema agents/platform-standards-agent.yaml schemas/agent.schema.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml
from jsonschema import Draft7Validator

# ---------------------------------------------------------------------------
# Platform allow-lists. In a real deployment these would come from a governed
# source (a central policy repo, Key Vault, or a service). Keeping them here
# makes the gate self-contained and reviewable.
# ---------------------------------------------------------------------------
APPROVED_MODELS = {"gpt-4.1-mini", "gpt-4.1", "gpt-4o", "gpt-4o-mini"}
APPROVED_TOOLS = {"azure_ai_search", "code_interpreter"}  # plus any "function.*"
APPROVED_GUARDRAIL_PROFILES = {"enterprise-default"}
REQUIRED_APPROVAL_GATES = {"production_change", "access_grant", "data_export"}

DEFAULT_SCHEMA = Path(__file__).resolve().parent.parent / "schemas" / "agent.schema.json"


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def validate_schema(definition: dict, schema: dict) -> list[str]:
    validator = Draft7Validator(schema)
    errors = []
    for err in sorted(validator.iter_errors(definition), key=lambda e: list(e.path)):
        location = "/".join(str(p) for p in err.path) or "(root)"
        errors.append(f"[schema] {location}: {err.message}")
    return errors


def validate_policy(definition: dict) -> list[str]:
    errors: list[str] = []
    agent = definition.get("agent", {})
    tools = definition.get("tools", {})
    guardrails = definition.get("guardrails", {})
    observability = definition.get("observability", {})

    # Model allowed
    model = agent.get("model")
    if model not in APPROVED_MODELS:
        errors.append(f"[policy] model '{model}' is not in the approved list {sorted(APPROVED_MODELS)}")

    # Tools allowed
    allowed = tools.get("allowed", [])
    for tool in allowed:
        if tool.startswith("function."):
            continue
        if tool not in APPROVED_TOOLS:
            errors.append(f"[policy] tool '{tool}' is not in the approved catalog {sorted(APPROVED_TOOLS)}")

    # Guardrails required
    if guardrails.get("profile") not in APPROVED_GUARDRAIL_PROFILES:
        errors.append(
            f"[policy] guardrail profile '{guardrails.get('profile')}' is not approved "
            f"{sorted(APPROVED_GUARDRAIL_PROFILES)}"
        )
    for required_flag in ("require_grounding", "block_secrets", "prompt_shield"):
        if guardrails.get(required_flag) is not True:
            errors.append(f"[policy] guardrails.{required_flag} must be true")
    if guardrails.get("pii_policy") == "open":
        errors.append("[policy] guardrails.pii_policy must be 'restricted' or 'blocked'")

    # Approval gates required
    gates = set(guardrails.get("human_approval_required_for", []))
    missing_gates = REQUIRED_APPROVAL_GATES - gates
    if missing_gates:
        errors.append(f"[policy] missing required human-approval gates: {sorted(missing_gates)}")

    # Logging required
    if observability.get("app_insights") != "enabled":
        errors.append("[policy] observability.app_insights must be 'enabled'")
    if observability.get("audit_tool_calls") is not True:
        errors.append("[policy] observability.audit_tool_calls must be true")

    # Deployment consistency: every allowed tool must have its config present
    if "azure_ai_search" in allowed and "azure_ai_search" not in tools:
        errors.append("[policy] 'azure_ai_search' is allowed but has no configuration block")
    declared_functions = set(tools.get("functions", {}).keys())
    for tool in allowed:
        if tool.startswith("function."):
            fn = tool.split(".", 1)[1]
            if fn not in declared_functions:
                errors.append(f"[policy] function tool '{fn}' is allowed but not defined under tools.functions")

    return errors


def validate(yaml_path: Path, schema_path: Path) -> list[str]:
    definition = _load_yaml(yaml_path)
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = validate_schema(definition, schema)
    # Only run policy checks if the structure is valid, to avoid noisy cascades.
    if not errors:
        errors = validate_policy(definition)
    return errors


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    yaml_path = Path(argv[1])
    schema_path = Path(argv[2]) if len(argv) > 2 else DEFAULT_SCHEMA

    if not yaml_path.exists():
        print(f"ERROR: agent definition not found: {yaml_path}")
        return 2
    if not schema_path.exists():
        print(f"ERROR: schema not found: {schema_path}")
        return 2

    errors = validate(yaml_path, schema_path)
    if errors:
        print(f"FAILED: {yaml_path} ({len(errors)} issue(s))")
        for e in errors:
            print(f"  - {e}")
        return 1

    print(f"OK: {yaml_path} passed schema + policy validation")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
