"""Step 1 of the pipeline: create the Foundry (AI Services) resource and project.

Management plane — uses azure-mgmt-cognitiveservices. Run once per environment;
agents are deployed into the resulting project by deploy_agent.py.

Usage:
    az login
    python -m src.create_foundry_project
"""

from __future__ import annotations

from azure.identity import DefaultAzureCredential
from azure.mgmt.cognitiveservices import CognitiveServicesManagementClient

from .config import load_config


def create_foundry_project() -> None:
    cfg = load_config()
    credential = DefaultAzureCredential()

    client = CognitiveServicesManagementClient(
        credential=credential,
        subscription_id=cfg.subscription_id,
        api_version="2025-04-01-preview",
    )

    # 1. Create Foundry / AI Services resource
    resource_poller = client.accounts.begin_create(
        resource_group_name=cfg.resource_group,
        account_name=cfg.resource_name,
        account={
            "location": cfg.location,
            "kind": "AIServices",
            "sku": {"name": "S0"},
            "identity": {"type": "SystemAssigned"},
            "properties": {
                "allowProjectManagement": True,
                "customSubDomainName": cfg.resource_name,
            },
        },
    )
    resource = resource_poller.result()
    print("Foundry resource created:", resource.name)

    # 2. Create Foundry project
    project_poller = client.projects.begin_create(
        resource_group_name=cfg.resource_group,
        account_name=cfg.resource_name,
        project_name=cfg.project_name,
        project={
            "location": cfg.location,
            "identity": {"type": "SystemAssigned"},
            "properties": {},
        },
    )
    project = project_poller.result()
    print("Foundry project created:", project.name)
    print("Project endpoint:", cfg.default_endpoint)


if __name__ == "__main__":
    create_foundry_project()
