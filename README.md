# procode-foundry-provision

Enterprise provisioning toolkit for **Microsoft Foundry** projects and agents,
built on the Azure Python SDKs. Teams do **not** create agents by hand: every
agent is declared as YAML, validated against a schema and policy gate, then
deployed by a single sanctioned script with standard guardrails applied.

## The flow

```
Developer team
   ↓
agent-definition.yaml            (agents/*.yaml)
   ↓
Schema validation                (schemas/agent.schema.json)
   ↓
Policy validation                (src/validate_schema.py)
   ↓
Security review / approval gate  (PR review)
   ↓
Python deployment script         (src/deploy_agent.py)
   ↓
Foundry Project + Agent + Tools + Guardrails
   ↓
Monitoring / audit / evaluation  (observability block)
```

This gives the platform team control over: model allowed, tools allowed,
guardrails required, logging required, approval gates required, and
deployment consistency.

## Layout

| Path | Purpose |
| --- | --- |
| `requirements.txt` | SDK + tooling dependencies |
| `.env.example` | Configuration template (copy to `.env`) |
| `schemas/agent.schema.json` | JSON Schema for an agent definition |
| `agents/platform-standards-agent.yaml` | Example validated agent definition |
| `guardrails/enterprise-default-rai-policy.json` | Layer 2 RAI policy (ARM/REST source of truth) |
| `src/config.py` | Loads configuration from env / `.env` |
| `src/guardrails.py` | Layer 1 standard instruction guardrails |
| `src/create_foundry_project.py` | Creates the Foundry resource + project (mgmt plane) |
| `src/validate_schema.py` | Layer 3 schema + policy validation gate |
| `src/deploy_agent.py` | Deploys an agent from a validated YAML definition |

## Guardrails — three layers

1. **Agent instructions** — `src/guardrails.py` prepends a standard block to
   every agent at deploy time.
2. **RAI policy** — `guardrails/enterprise-default-rai-policy.json` is applied
   to model deployments and agents via the Foundry portal or REST/ARM RAI
   policy APIs.
3. **CI/CD validation** — `src/validate_schema.py` enforces the platform
   allow-lists before anything reaches Foundry.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env          # then fill in AZURE_SUBSCRIPTION_ID etc.
az login
```

## Usage

Create the Foundry resource + project once per environment:

```bash
python -m src.create_foundry_project
```

Validate, then deploy an agent:

```bash
python -m src.validate_schema agents/platform-standards-agent.yaml
python -m src.deploy_agent     agents/platform-standards-agent.yaml
```

`deploy_agent` re-runs validation itself and refuses to deploy a definition
that does not pass, so the gate cannot be skipped.

## Notes

- Authentication uses `DefaultAzureCredential` — run `az login` (or set up a
  managed identity / service principal in CI). No secrets are stored in this repo.
- The `model` named in each YAML must match a model **deployment** that exists
  in the Foundry project.
- Pin SDK versions in `requirements.txt` before using this in CI for
  reproducible deployments.
