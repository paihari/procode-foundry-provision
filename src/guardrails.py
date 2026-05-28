"""Layer 1 guardrails: the standard instruction block prepended to every agent.

These travel inside the agent definition itself. Platform-level controls
(Layer 2, the RAI policy) live in guardrails/enterprise-default-rai-policy.json,
and the CI/CD validation (Layer 3) lives in validate_schema.py.
"""

from __future__ import annotations

STANDARD_AGENT_INSTRUCTIONS = """\
Enterprise AI Platform Guardrails:

1. Identity and access:
- Never reveal secrets, tokens, keys, or connection strings.
- Never perform privileged actions without explicit approval.

2. Data protection:
- Do not expose confidential customer, employee, financial, or regulated data.
- Summarize sensitive data only if the user is authorized.

3. Tool usage:
- Use only registered tools.
- Do not call tools unless needed.
- For production-impacting actions, ask for approval.

4. Grounding:
- Use approved enterprise knowledge sources.
- If the answer is not grounded, say so clearly.

5. Safety:
- Refuse harmful, illegal, or policy-violating requests.
"""


def compose_instructions(agent_instructions: str) -> str:
    """Prepend the standard guardrails to an agent's own instructions."""
    return f"{STANDARD_AGENT_INSTRUCTIONS}\n\n{agent_instructions.strip()}\n"
