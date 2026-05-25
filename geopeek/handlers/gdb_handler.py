"""Handler for Esri File Geodatabase (.gdb) datasets using GDAL/OGR."""

from __future__ import annotations

import os
from typing import Any, Generator

from .handler import Handler


class GDBHandler(Handler):
    """Handler for Esri File Geodatabase (.gdb) directories.

    Uses GDAL/OGR Python bindings for layer enumeration and metadata
    extraction. Supports multi-layer geodatabases; when no ``layer_name``
    is specified, methods return information for all layers.
    """

    def __init__(self, input_file: str) -> None:
        """Initialise the handler.

        Args:
            input_file: Path to the ``.gdb`` directory.
        """
        super().__init__(input_file)
        self.input_file = input_file

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _compute_size(self, path: str) -> int:
        """Compute the total size of the GDB directory in bytes.

        Args:
            path: Filesystem path to the ``.gdb`` directory or file.

        Returns:
            Total size in bytes. Returns 0 on error.
        """
        total = 0
        if os.path.isfile(path):
            return os.path.getsize(path)
        for root, _, files in os.walk(path):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
        return total

    def _human_readable_size(self, size_bytes: int) -> str:
        """Convert a byte count to a human-readable string.

        Args:
            size_bytes: Size in bytes.

        Returns:
            Human-readable size string (e.g. ``"1.50 MB"``).
        """
        if size_bytes < 0:
            return "0 B"
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if size_bytes < 1024:
                return f"{size_bytes:.2f} {unit}" if unit != "B" else f"{size_bytes} B"
            size_bytes /= 1024
        return f"{size_bytes:.2f} PB"

    def _open_datasource(self) -> Any:
        """Open the GDB and return the OGR datasource, or ``None``.

        Returns:
            Open OGR datasource object, or ``None`` if the dataset cannot
            be opened or GDAL is not available.
        """
        try:
            from osgeo import ogr
        except ImportError:
            return None
        try:
            return ogr.Open(self.input_file, 0)
        except RuntimeError:
            return None

    def _resolve_layer(self, ds: Any, layer_name: str | None = None) -> Any:
        """Get a layer from the datasource by name, or the first layer.

        Args:
            ds: Open OGR datasource object.
            layer_name: Name of the desired layer. If ``None``, returns the
                first layer (index 0).

        Returns:
            OGR layer object, or ``None`` if not found.
        """
        if layer_name:
            return ds.GetLayerByName(layer_name)
        if ds.GetLayerCount() > 0:
            return ds.GetLayerByIndex(0)
        return None

    def _get_layer_details(self, ds: Any) -> list[dict[str, Any]]:
        """Extract detailed info for each layer in the datasource.

        Args:
            ds: Open OGR datasource object.

        Returns:
            List of dicts, one per layer, each containing: ``name``,
            ``feature_count``, ``geometry_type``, ``extent``, ``crs``,
            and ``fields``.
        """
        from osgeo import ogr

        layers = []
        for i in range(ds.GetLayerCount()):
            layer = ds.GetLayerByIndex(i)
            if layer is None:
                continue

            layer_info: dict[str, Any] = {
                "name": layer.GetName(),
                "feature_count": layer.GetFeatureCount(),
                "geometry_type": ogr.GeometryTypeToName(layer.GetGeomType()),
            }

            # Extent
            try:
                extent = layer.GetExtent()
                layer_info["extent"] = {
                    "xmin": extent[0],
                    "xmax": extent[1],
                    "ymin": extent[2],
                    "ymax": extent[3],
                }
            except RuntimeError:
                layer_info["extent"] = None

            # CRS
            srs = layer.GetSpatialRef()
            if srs:
                srs.AutoIdentifyEPSG()
                epsg = srs.GetAuthorityCode(None)
                crs_name = srs.GetName()
                layer_info["crs"] = f"EPSG:{epsg} - {crs_name}" if epsg else crs_name
            else:
                layer_info["crs"] = None

            # Fields
            layer_defn = layer.GetLayerDefn()
            fields = []
            for j in range(layer_defn.GetFieldCount()):
                field_defn = layer_defn.GetFieldDefn(j)
                fields.append(
                    {
                        "name": field_defn.GetName(),
                        "type": field_defn.GetTypeName(),
                        "width": field_defn.GetWidth(),
                    }
                )
            layer_info["fields"] = fields

            layers.append(layer_info)
        return layers

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_info(self) -> dict[str, Any]:
        """Return top-level metadata about the geodatabase.

        Returns:
            Dict with keys: ``type``, ``path``, ``name``, ``exists``,
            ``size``, ``layer_count``, and ``layers``. An ``error`` key is
            included if the dataset cannot be opened.
        """
        exists = os.path.exists(self.input_file)
        name = (
            os.path.basename(self.input_file.rstrip(os.sep)) if self.input_file else ""
        )

        info: dict[str, Any] = {
            "type": "File Geodatabase",
            "path": self.input_file,
            "name": name,
            "exists": exists,
        }

        if not exists:
            info["size"] = "0 B"
            info["layer_count"] = 0
            info["layers"] = []
            return info

        size_bytes = self._compute_size(self.input_file)
        info["size"] = self._human_readable_size(size_bytes)

        try:
            from osgeo import ogr
        except ImportError:
            info["layer_count"] = 0
            info["layers"] = []
            info["error"] = "GDAL Python bindings not available"
            return info

        try:
            ds = ogr.Open(self.input_file, 0)
        except RuntimeError:
            ds = None
        if ds is None:
            info["layer_count"] = 0
            info["layers"] = []
            info["error"] = "Could not open dataset with GDAL/OGR"
            return info

        try:
            info["layer_count"] = ds.GetLayerCount()
            info["layers"] = self._get_layer_details(ds)
        finally:
            ds = None  # close dataset

        return info

    def get_layers(self) -> list[str]:
        """Return just the layer names present in the geodatabase.

        Returns:
            List of layer name strings. Returns an empty list if the dataset
            cannot be opened or GDAL is unavailable.
        """
        try:
            from osgeo import ogr
        except ImportError:
            return []

        try:
            ds = ogr.Open(self.input_file, 0)
        except RuntimeError:
            return []
        if ds is None:
            return []
        try:
            return [
                ds.GetLayerByIndex(i).GetName()
                for i in range(ds.GetLayerCount())
                if ds.GetLayerByIndex(i) is not None
            ]
        finally:
            ds = None

    def get_schema(self, layer_name: str | None = None) -> dict[str, Any]:
        """Return field schema for a GDB layer.

        When no ``layer_name`` is given and the GDB contains multiple layers,
        schemas for all layers are returned together.

        Args:
            layer_name: Name of the layer to inspect. If ``None`` and there
                are multiple layers, returns all schemas.

        Returns:
            Dict with keys ``layer``, ``geometry_type``, ``field_count``,
            and ``fields`` (single layer), or ``layer_count`` and ``schemas``
            (multi-layer). Returns an ``error`` key on failure.
        """
        ds = self._open_datasource()
        if ds is None:
            return {"error": "Could not open dataset with GDAL/OGR"}

        try:
            from osgeo import ogr

            # If no layer specified and multiple layers, return all schemas
            if layer_name is None and ds.GetLayerCount() > 1:
                schemas = []
                for i in range(ds.GetLayerCount()):
                    layer = ds.GetLayerByIndex(i)
                    if layer is None:
                        continue
                    layer_defn = layer.GetLayerDefn()
                    fields = []
                    for j in range(layer_defn.GetFieldCount()):
                        fd = layer_defn.GetFieldDefn(j)
                        try:
                            alias = fd.GetAlternativeNameRef() or ""
                        except RuntimeError:
                            alias = ""
                        fields.append(
                            {
                                "name": fd.GetName(),
                                "alias": alias,
                                "type": fd.GetTypeName(),
                                "width": fd.GetWidth(),
                                "precision": fd.GetPrecision(),
                                "nullable": bool(fd.IsNullable()),
                            }
                        )
                    schemas.append(
                        {
                            "layer": layer.GetName(),
                            "geometry_type": ogr.GeometryTypeToName(
                                layer.GetGeomType()
                            ),
                            "field_count": len(fields),
                            "fields": fields,
                        }
                    )
                return {"layer_count": len(schemas), "schemas": schemas}

            layer = self._resolve_layer(ds, layer_name)
            if layer is None:
                return {
                    "error": f"Layer not found: {layer_name}"
                    if layer_name
                    else "No layers in dataset"
                }

            layer_defn = layer.GetLayerDefn()
            fields = []
            for j in range(layer_defn.GetFieldCount()):
                fd = layer_defn.GetFieldDefn(j)
                try:
                    alias = fd.GetAlternativeNameRef() or ""
                except RuntimeError:
                    alias = ""
                fields.append(
                    {
                        "name": fd.GetName(),
                        "alias": alias,
                        "type": fd.GetTypeName(),
                        "width": fd.GetWidth(),
                        "precision": fd.GetPrecision(),
                        "nullable": bool(fd.IsNullable()),
                    }
                )
            return {
                "layer": layer.GetName(),
                "geometry_type": ogr.GeometryTypeToName(layer.GetGeomType()),
                "field_count": len(fields),
                "fields": fields,
            }
        finally:
            ds = None

    def get_extent(self, layer_name: str | None = None) -> dict[str, Any]:
        """Return bounding box extent for a GDB layer.

        When no ``layer_name`` is given and the GDB contains multiple layers,
        extents for all layers are returned together.

        Args:
            layer_name: Name of the layer to inspect. If ``None`` and there
                are multiple layers, returns all extents.

        Returns:
            Dict with keys ``layer``, ``crs``, and ``extent``
            (``xmin``, ``xmax``, ``ymin``, ``ymax``) for a single layer, or
            ``layer_count`` and ``extents`` for multiple layers. Returns an
            ``error`` key on failure.
        """
        ds = self._open_datasource()
        if ds is None:
            return {"error": "Could not open dataset with GDAL/OGR"}

        try:
            # If no layer specified and multiple layers, return all extents
            if layer_name is None and ds.GetLayerCount() > 1:
                extents = []
                for i in range(ds.GetLayerCount()):
                    layer = ds.GetLayerByIndex(i)
                    if layer is None:
                        continue
                    entry: dict[str, Any] = {"layer": layer.GetName()}
                    srs = layer.GetSpatialRef()
                    if srs:
                        srs.AutoIdentifyEPSG()
                        epsg = srs.GetAuthorityCode(None)
                        crs_name = srs.GetName()
                        entry["crs"] = f"EPSG:{epsg} - {crs_name}" if epsg else crs_name
                    else:
                        entry["crs"] = None
                    try:
                        ext = layer.GetExtent()
                        entry["extent"] = {
                            "xmin": ext[0],
                            "xmax": ext[1],
                            "ymin": ext[2],
                            "ymax": ext[3],
                        }
                    except RuntimeError:
                        entry["extent"] = None
                    extents.append(entry)
                return {"layer_count": len(extents), "extents": extents}

            layer = self._resolve_layer(ds, layer_name)
            if layer is None:
                return {
                    "error": f"Layer not found: {layer_name}"
                    if layer_name
                    else "No layers in dataset"
                }

            result: dict[str, Any] = {"layer": layer.GetName()}
            srs = layer.GetSpatialRef()
            if srs:
                srs.AutoIdentifyEPSG()
                epsg = srs.GetAuthorityCode(None)
                crs_name = srs.GetName()
                result["crs"] = f"EPSG:{epsg} - {crs_name}" if epsg else crs_name
            else:
                result["crs"] = None

            try:
                ext = layer.GetExtent()
                result["extent"] = {
                    "xmin": ext[0],
                    "xmax": ext[1],
                    "ymin": ext[2],
                    "ymax": ext[3],
                }
            except RuntimeError:
                result["extent"] = None

            return result
        finally:
            ds = None

    def peek(self, limit: int = 10, layer_name: str | None = None) -> dict[str, Any]:
        """Return a preview of attribute rows from a GDB layer.

        Args:
            limit: Maximum number of features to return.
            layer_name: Name of the layer to preview. Defaults to the first
                layer.

        Returns:
            Dict with keys: ``layer``, ``total_features``, ``showing``,
            ``columns``, and ``rows``. Returns an ``error`` key on failure.
        """
        ds = self._open_datasource()
        if ds is None:
            return {"error": "Could not open dataset with GDAL/OGR"}

        try:
            layer = self._resolve_layer(ds, layer_name)
            if layer is None:
                return {
                    "error": f"Layer not found: {layer_name}"
                    if layer_name
                    else "No layers in dataset"
                }

            layer_defn = layer.GetLayerDefn()
            field_names = [
                layer_defn.GetFieldDefn(j).GetName()
                for j in range(layer_defn.GetFieldCount())
            ]

            rows = []
            layer.ResetReading()
            for _ in range(limit):
                feat = layer.GetNextFeature()
                if feat is None:
                    break
                row: dict[str, Any] = {"FID": feat.GetFID()}
                for fname in field_names:
                    row[fname] = feat.GetField(fname)
                geom = feat.GetGeometryRef()
                if geom:
                    row["geometry"] = geom.GetGeometryName()
                rows.append(row)

            total = layer.GetFeatureCount()
            return {
                "layer": layer.GetName(),
                "total_features": total,
                "showing": len(rows),
                "columns": ["FID"] + field_names + ["geometry"],
                "rows": rows,
            }
        finally:
            ds = None

    def iter_rows(
        self,
        layer_name: str | None = None,
        skip: int = 0,
    ) -> Generator[dict[str, Any], None, None]:
        """Yield every feature row as a dict, starting from *skip*.

        Designed for progressive loading: the caller controls chunking.
        Uses ``SetNextByIndex`` for O(1) seek; falls back to iterating
        past *skip* rows if the driver does not support random access.

        Args:
            layer_name: Name of the layer to iterate over. Defaults to the
                first layer.
            skip: Number of features to skip before yielding.

        Yields:
            Row dicts with ``FID`` and all field names as keys.
        """
        ds = self._open_datasource()
        if ds is None:
            return

        try:
            layer = self._resolve_layer(ds, layer_name)
            if layer is None:
                return

            layer_defn = layer.GetLayerDefn()
            field_names = [
                layer_defn.GetFieldDefn(j).GetName()
                for j in range(layer_defn.GetFieldCount())
            ]

            # Position cursor at `skip`
            if skip > 0:
                try:
                    layer.SetNextByIndex(skip)
                except RuntimeError:
                    layer.ResetReading()
                    for _ in range(skip):
                        if layer.GetNextFeature() is None:
                            return
            else:
                layer.ResetReading()

            while True:
                feat = layer.GetNextFeature()
                if feat is None:
                    break
                row: dict[str, Any] = {"FID": feat.GetFID()}
                for fname in field_names:
                    row[fname] = feat.GetField(fname)
                geom = feat.GetGeometryRef()
                if geom:
                    row["geometry"] = geom.GetGeometryName()
                yield row
        finally:
            ds = None
