"""News sources configuration loader."""

import json
from pathlib import Path

_SOURCES_PATH = Path(__file__).parent / "sources.json"


def load_sources() -> list[dict]:
    """Load enabled RSS sources from sources.json."""
    with open(_SOURCES_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return [s for s in data["sources"] if s.get("enabled")]
