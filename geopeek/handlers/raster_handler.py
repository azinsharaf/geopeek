"""Handler for raster datasets using GDAL Python bindings."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .handler import Handler


class RasterHandler(Handler):
    """Handler for raster datasets.

    Supports common raster formats via GDAL. The ``peek`` command is not
    applicable to rasters — use ``info`` or ``schema`` instead.
    """

    _RASTER_EXTS = {
        ".tif",
        ".tiff",
        ".img",
        ".vrt",
        ".nc",
        ".grd",
        ".bil",
        ".asc",
        ".jp2",
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".dem",
    }

    def __init__(self, input_file: str) -> None:
        """Initialise the handler.

        Args:
            input_file: Path to a raster file or a directory containing one.
        """
        super().__init__(input_file)
        self.input_file = input_file

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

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

    def _compute_size(self, path: str) -> int:
        """Compute the total size of a file or directory in bytes.

        Args:
            path: Filesystem path to a file or directory.

        Returns:
            Total size in bytes. Returns 0 if the path does not exist or
            cannot be stat-ed.
        """
        p = Path(path)
        if p.is_dir():
            total = 0
            for f in p.rglob("*"):
                if f.is_file():
                    try:
                        total += f.stat().st_size
                    except OSError:
                        pass
            return total
        elif p.is_file():
            try:
                return p.stat().st_size
            except OSError:
                return 0
        return 0

    def _find_raster_path(self) -> str | None:
        """Resolve the path to the raster file to open.

        Returns:
            Absolute path string to the raster file, or ``None`` if no
            supported raster is found at ``self.input_file``.
        """
        p = Path(self.input_file)
        if p.is_file():
            return str(p)
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                if f.is_file() and f.suffix.lower() in self._RASTER_EXTS:
                    return str(f)
        return None

    def _detect_layers(self) -> list[str]:
        """Detect raster layer/file names at the input path.

        Returns:
            List of stem names for every supported raster file found.
        """
        p = Path(self.input_file)
        if p.is_dir():
            return [
                f.stem
                for f in sorted(p.glob("*"))
                if f.is_file() and f.suffix.lower() in self._RASTER_EXTS
            ]
        elif p.is_file() and p.suffix.lower() in self._RASTER_EXTS:
            return [p.stem]
        return []

    def _open_dataset(self) -> Any:
        """Open the raster with GDAL and return the dataset, or ``None``.

        Returns:
            Open GDAL dataset object, or ``None`` if the file cannot be
            opened or GDAL is not available.
        """
        raster_path = self._find_raster_path()
        if raster_path is None:
            return None

        try:
            from osgeo import gdal
        except ImportError:
            return None

        return gdal.Open(raster_path, gdal.GA_ReadOnly)

    def _get_raster_detail(self, ds: Any) -> dict[str, Any]:
        """Extract detailed raster metadata from an open GDAL dataset.

        Args:
            ds: An open GDAL dataset object (``gdal.Dataset``).

        Returns:
            Dict with keys: ``columns``, ``rows``, ``band_count``,
            ``cell_size_x``, ``cell_size_y``, ``origin_x``, ``origin_y``,
            ``extent``, ``crs``, ``bands``, and ``driver``.
        """
        from osgeo import gdal, osr

        detail: dict[str, Any] = {}

        # Dimensions
        detail["columns"] = ds.RasterXSize
        detail["rows"] = ds.RasterYSize
        detail["band_count"] = ds.RasterCount

        # GeoTransform and cell size
        gt = ds.GetGeoTransform()
        if gt:
            cell_x = abs(gt[1])
            cell_y = abs(gt[5])
            detail["cell_size_x"] = cell_x
            detail["cell_size_y"] = cell_y
            detail["origin_x"] = gt[0]
            detail["origin_y"] = gt[3]

        # Extent
        if gt:
            xmin = gt[0]
            ymax = gt[3]
            xmax = xmin + gt[1] * ds.RasterXSize
            ymin = ymax + gt[5] * ds.RasterYSize
            detail["extent"] = {
                "xmin": xmin,
                "xmax": xmax,
                "ymin": ymin,
                "ymax": ymax,
            }

        # CRS
        proj = ds.GetProjection()
        if proj:
            srs = osr.SpatialReference()
            srs.ImportFromWkt(proj)
            srs.AutoIdentifyEPSG()
            epsg = srs.GetAuthorityCode(None)
            crs_name = srs.GetName()
            detail["crs"] = f"EPSG:{epsg} - {crs_name}" if epsg else crs_name

            # Units
            if srs.IsProjected():
                detail["linear_unit"] = srs.GetLinearUnitsName()
            elif srs.IsGeographic():
                detail["angular_unit"] = srs.GetAngularUnitsName()
        else:
            detail["crs"] = None

        # Band info
        bands = []
        for i in range(1, ds.RasterCount + 1):
            band = ds.GetRasterBand(i)
            if band is None:
                continue
            band_info: dict[str, Any] = {
                "band": i,
                "data_type": gdal.GetDataTypeName(band.DataType),
                "nodata": band.GetNoDataValue(),
            }
            stats = band.GetStatistics(True, False)
            if stats and stats != [0, 0, 0, 0]:
                band_info["min"] = stats[0]
                band_info["max"] = stats[1]
                band_info["mean"] = stats[2]
                band_info["stddev"] = stats[3]
            bands.append(band_info)
        detail["bands"] = bands

        # Driver
        driver = ds.GetDriver()
        if driver:
            detail["driver"] = driver.ShortName

        return detail

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_info(self) -> dict[str, Any]:
        """Return top-level metadata about the raster dataset.

        Returns:
            Dict with keys: ``type``, ``path``, ``size``, ``layers``, and
            merged raster detail (``columns``, ``rows``, ``band_count``,
            ``extent``, ``crs``, ``bands``, ``driver``). An ``error`` key is
            included if the dataset cannot be opened.
        """
        size_bytes = self._compute_size(self.input_file)
        raster_path = self._find_raster_path()

        info: dict[str, Any] = {
            "type": "Raster",
            "path": str(self.input_file),
            "size": self._human_readable_size(size_bytes),
            "layers": self._detect_layers(),
        }

        if raster_path is None:
            return info

        try:
            from osgeo import gdal
        except ImportError:
            info["error"] = "GDAL Python bindings not available"
            return info

        ds = gdal.Open(raster_path, gdal.GA_ReadOnly)
        if ds is None:
            info["error"] = "Could not open dataset with GDAL"
            return info

        try:
            detail = self._get_raster_detail(ds)
            info.update(detail)
        finally:
            ds = None

        return info

    def get_layers(self) -> list[str]:
        """Return the layer/file names detected at the input path.

        Returns:
            List of raster file stem names.
        """
        return self._detect_layers()

    def get_schema(self, layer_name: str | None = None) -> dict[str, Any]:
        """Return band schema for the raster dataset.

        Args:
            layer_name: Unused for rasters (single-file datasets only).

        Returns:
            Dict with keys: ``path``, ``driver``, ``columns``, ``rows``,
            ``band_count``, and ``bands``. Returns an ``error`` key on
            failure.
        """
        ds = self._open_dataset()
        if ds is None:
            return {"error": "Could not open raster dataset"}

        try:
            from osgeo import gdal

            bands = []
            for i in range(1, ds.RasterCount + 1):
                band = ds.GetRasterBand(i)
                if band is None:
                    continue
                band_info: dict[str, Any] = {
                    "band": i,
                    "data_type": gdal.GetDataTypeName(band.DataType),
                    "nodata": band.GetNoDataValue(),
                    "color_interp": gdal.GetColorInterpretationName(
                        band.GetColorInterpretation()
                    ),
                }
                # Block size
                block_x, block_y = band.GetBlockSize()
                band_info["block_size"] = f"{block_x}x{block_y}"
                bands.append(band_info)

            driver = ds.GetDriver()
            return {
                "path": str(self.input_file),
                "driver": driver.ShortName if driver else None,
                "columns": ds.RasterXSize,
                "rows": ds.RasterYSize,
                "band_count": ds.RasterCount,
                "bands": bands,
            }
        finally:
            ds = None

    def get_extent(self, layer_name: str | None = None) -> dict[str, Any]:
        """Return bounding box extent for the raster.

        Args:
            layer_name: Unused for rasters (single-file datasets only).

        Returns:
            Dict with keys: ``path``, ``extent`` (``xmin``, ``xmax``,
            ``ymin``, ``ymax``), ``cell_size_x``, ``cell_size_y``, and
            ``crs``. Returns an ``error`` key on failure.
        """
        ds = self._open_dataset()
        if ds is None:
            return {"error": "Could not open raster dataset"}

        try:
            from osgeo import osr

            result: dict[str, Any] = {"path": str(self.input_file)}

            gt = ds.GetGeoTransform()
            if gt:
                xmin = gt[0]
                ymax = gt[3]
                xmax = xmin + gt[1] * ds.RasterXSize
                ymin = ymax + gt[5] * ds.RasterYSize
                result["extent"] = {
                    "xmin": xmin,
                    "xmax": xmax,
                    "ymin": ymin,
                    "ymax": ymax,
                }
                result["cell_size_x"] = abs(gt[1])
                result["cell_size_y"] = abs(gt[5])
            else:
                result["extent"] = None

            # CRS
            proj = ds.GetProjection()
            if proj:
                srs = osr.SpatialReference()
                srs.ImportFromWkt(proj)
                srs.AutoIdentifyEPSG()
                epsg = srs.GetAuthorityCode(None)
                crs_name = srs.GetName()
                result["crs"] = f"EPSG:{epsg} - {crs_name}" if epsg else crs_name
            else:
                result["crs"] = None

            return result
        finally:
            ds = None

    def peek(self, limit: int = 10, layer_name: str | None = None) -> dict[str, Any]:
        """Peek is not supported for raster datasets.

        Args:
            limit: Unused.
            layer_name: Unused.

        Returns:
            Dict with an ``error`` key explaining the limitation.
        """
        return {
            "error": "Peek is not supported for raster datasets. "
            "Use 'geopeek info' or 'geopeek schema' instead."
        }
