"""Shared configuration for all MCP servers."""

import os
import json
from pathlib import Path

MOCK_MODE = os.getenv("MOCK_MODE", "false").lower() == "true"
MOCK_DATA_DIR = Path(__file__).parent / "mock_data"


def load_mock_data(filename: str) -> list | dict:
    """Load mock data from a JSON file."""
    path = MOCK_DATA_DIR / filename
    with open(path) as f:
        return json.load(f)
