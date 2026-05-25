"""JSON output formatter for geopeek metadata."""

from __future__ import annotations

import json
from typing import Any

from rich.console import Console

_console = Console()


def print_json(metadata: dict[str, Any]) -> None:
    """Print metadata as indented JSON to stdout.

    Uses a Rich ``Console`` so that output is routed through the same
    channel as all other geopeek output (respects ``--no-color``, piping,
    etc.).

    Args:
        metadata: Arbitrary metadata dict to serialise.
    """
    _console.print(json.dumps(metadata, indent=2))
