"""Central configuration loaded from environment variables.

Values come from a local .env file (see .env.example) or the ambient
environment. No secrets are stored here; authentication is handled by
DefaultAzureCredential (run `az login` first).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv() -> None:
    """Minimal .env loader so the toolkit has no hard dependency on python-dotenv."""
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        # Do not overwrite values already present in the real environment.
        os.environ.setdefault(key, value)


_load_dotenv()


@dataclass(frozen=True)
class FoundryConfig:
    subscription_id: str
    resource_group: str
    resource_name: str
    project_name: str
    location: str
    project_endpoint: str

    @property
    def default_endpoint(self) -> str:
        return (
            f"https://{self.resource_name}.services.ai.azure.com"
            f"/api/projects/{self.project_name}"
        )


def load_config() -> FoundryConfig:
    resource_name = os.environ.get("FOUNDRY_RESOURCE_NAME", "foundry-ai-platform-dev")
    project_name = os.environ.get("FOUNDRY_PROJECT_NAME", "internal-agent-platform")
    endpoint = os.environ.get("FOUNDRY_PROJECT_ENDPOINT", "").strip()
    if not endpoint:
        endpoint = (
            f"https://{resource_name}.services.ai.azure.com"
            f"/api/projects/{project_name}"
        )
    return FoundryConfig(
        subscription_id=os.environ.get("AZURE_SUBSCRIPTION_ID", "<your-subscription-id>"),
        resource_group=os.environ.get("AZURE_RESOURCE_GROUP", "rg-ai-platform-dev"),
        resource_name=resource_name,
        project_name=project_name,
        location=os.environ.get("FOUNDRY_LOCATION", "eastus"),
        project_endpoint=endpoint,
    )
