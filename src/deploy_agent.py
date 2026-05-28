"""Deploy an agent into the Foundry project from a validated YAML definition.

This is the only sanctioned path to create an agent: validation runs first,
then the agent is created with the standard guardrail instructions prepended,
its tools wired up, and a new version published.

Usage:
    az login
    python -m src.deploy_agent agents/platform-standards-agent.yaml
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    AISearchIndexResource,
    AzureAISearchQueryType,
    AzureAISearchTool,
    AzureAISearchToolResource,
    FunctionTool,
    PromptAgentDefinition,
)

from .config import load_config
from .guardrails import compose_instructions
from .validate_schema import DEFAULT_SCHEMA, validate

_QUERY_TYPES = {
    "simple": AzureAISearchQueryType.SIMPLE,
    "semantic": AzureAISearchQueryType.SEMANTIC,
    "vector": AzureAISearchQueryType.VECTOR,
    "vector_simple_hybrid": AzureAISearchQueryType.VECTOR_SIMPLE_HYBRID,
    "vector_semantic_hybrid": AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID,
}


def _build_tools(tools_cfg: dict, search_connection_id: str) -> list:
    """Translate the YAML `tools` block into SDK tool objects."""
    allowed = tools_cfg.get("allowed", [])
    built: list = []

    if "azure_ai_search" in allowed:
        s = tools_cfg["azure_ai_search"]
        built.append(
            AzureAISearchTool(
                azure_ai_search=AzureAISearchToolResource(
                    indexes=[
                        AISearchIndexResource(
                            project_connection_id=search_connection_id,
                            index_name=s["index_name"],
                            query_type=_QUERY_TYPES[s["query_type"]],
                            top_k=s["top_k"],
                        )
                    ]
                )
            )
        )

    functions = tools_cfg.get("functions", {})
    for tool in allowed:
        if not tool.startswith("function."):
            continue
        fn_name = tool.split(".", 1)[1]
        fn = functions[fn_name]
        built.append(
            FunctionTool(
                name=fn_name,
                description=fn["description"],
                parameters=fn["parameters"],
            )
        )

    # code_interpreter is a built-in tool; it is enabled by name on the platform
    # and needs no extra configuration object here.
    return built


def deploy_agent(yaml_path: Path) -> None:
    cfg = load_config()

    # Gate: never deploy an unvalidated definition.
    errors = validate(yaml_path, DEFAULT_SCHEMA)
    if errors:
        print(f"Refusing to deploy: {yaml_path} failed validation ({len(errors)} issue(s)).")
        for e in errors:
            print(f"  - {e}")
        raise SystemExit(1)

    definition = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    agent_cfg = definition["agent"]
    tools_cfg = definition.get("tools", {})

    project_client = AIProjectClient(
        endpoint=cfg.project_endpoint,
        credential=DefaultAzureCredential(),
    )

    search_connection_id = (
        f"/subscriptions/{cfg.subscription_id}/resourceGroups/{cfg.resource_group}"
        f"/providers/Microsoft.CognitiveServices/accounts/{cfg.resource_name}"
        f"/projects/{cfg.project_name}/connections/"
        f"{tools_cfg.get('azure_ai_search', {}).get('connection_name', '')}"
    )

    tools = _build_tools(tools_cfg, search_connection_id)

    agent = project_client.agents.create_version(
        agent_name=agent_cfg["name"],
        definition=PromptAgentDefinition(
            model=agent_cfg["model"],
            instructions=compose_instructions(agent_cfg["instructions"]),
            tools=tools,
        ),
    )

    print("Agent deployed:")
    print("  Name:   ", agent.name)
    print("  Version:", agent.version)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    yaml_path = Path(argv[1])
    if not yaml_path.exists():
        print(f"ERROR: agent definition not found: {yaml_path}")
        return 2
    deploy_agent(yaml_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
