"""Abstract base class for all geopeek dataset handlers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Generator


class Handler(ABC):
    """Abstract base class for all geospatial dataset handlers.

    Subclasses must implement all abstract methods to support the full
    geopeek CLI surface (info, layers, schema, extent, peek, iter_rows).
    """

    def __init__(self, input_file: str) -> None:
        """Initialise the handler with the path to the dataset.

        Args:
            input_file: Filesystem path to the dataset file or directory.
        """
        self.input_file = input_file

    @abstractmethod
    def get_info(self) -> dict[str, Any]:
        """Return top-level metadata about the dataset.

        Returns:
            Dict containing at minimum ``type``, ``path``, and ``size``.
        """

    @abstractmethod
    def get_layers(self) -> list[str]:
        """Return a list of layer names within the dataset.

        Returns:
            List of layer name strings. Empty list if the format is
            single-layer or the dataset cannot be opened.
        """

    @abstractmethod
    def get_schema(self, layer_name: str | None = None) -> dict[str, Any]:
        """Return field/band schema for the dataset or a specific layer.

        Args:
            layer_name: Optional layer to inspect. Defaults to the first
                layer (or the only layer for single-layer formats).

        Returns:
            Dict with keys such as ``layer``, ``geometry_type``,
            ``field_count``, and ``fields`` (vector) or ``bands`` (raster).
        """

    @abstractmethod
    def get_extent(self, layer_name: str | None = None) -> dict[str, Any]:
        """Return bounding box extent for the dataset or a specific layer.

        Args:
            layer_name: Optional layer to inspect. Defaults to the first
                layer (or the only layer for single-layer formats).

        Returns:
            Dict with keys ``layer``, ``crs``, and ``extent``
            (``xmin``, ``xmax``, ``ymin``, ``ymax``).
        """

    @abstractmethod
    def peek(self, limit: int = 10, layer_name: str | None = None) -> dict[str, Any]:
        """Return a preview of the data (attribute rows or band stats).

        Args:
            limit: Maximum number of rows/features to return.
            layer_name: Optional layer to preview.

        Returns:
            Dict containing ``layer``, ``total_features``, ``showing``,
            ``columns``, and ``rows``.
        """

    def iter_rows(
        self,
        layer_name: str | None = None,
        skip: int = 0,
    ) -> Generator[dict[str, Any], None, None]:
        """Yield every feature row as a dict, starting from *skip*.

        Designed for progressive loading in the TUI; the caller controls
        chunking. The default implementation yields nothing — override in
        handlers that support random-access iteration.

        Args:
            layer_name: Optional layer to iterate over.
            skip: Number of features to skip before yielding.

        Yields:
            Row dicts with field names as keys and feature values as values.
        """
        return
        yield  # make this a generator
