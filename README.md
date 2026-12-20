# geopeek

Explore geospatial data without leaving the terminal.

geopeek is a terminal-based tool for inspecting Shapefiles, File Geodatabases, and raster datasets. It provides both an interactive TUI for visual browsing and a CLI for scripting and quick lookups -- all powered by GDAL.

## Installation

geopeek depends on [GDAL](https://gdal.org/), which needs C libraries. The easiest route is a conda environment from [conda-forge](https://conda-forge.org/), which installs GDAL for you.

```bash
git clone https://github.com/azinsharaf/geopeek.git
cd geopeek

conda env create -f environment.yml
conda activate geopeek

geopeek --help
```

> **Which conda?** Use [Miniforge](https://github.com/conda-forge/miniforge) (conda-forge is its default channel). With Anaconda/Miniconda, `conda env create` may stop and ask you to accept Anaconda's Terms of Service for its default channels; accept them with `conda tos accept ...` as the message says, or switch to Miniforge.

<details>
<summary>Using pip instead</summary>

Requires GDAL (C library) and its Python bindings of the same version to be installed first (e.g. via your system package manager):

```bash
pip install -e .
```

</details>

Python 3.9+ is supported; the conda environment uses 3.12.

## Interactive TUI

The main way to use geopeek. Launch it and browse your datasets visually.

```bash
# Open the explorer to navigate your filesystem
geopeek

# Jump straight to a dataset
geopeek browse path/to/data.shp
geopeek browse path/to/data.gdb
geopeek browse path/to/raster.tif
```

<img src="docs/images/tui_overview.png" alt="geopeek TUI overview" width="800">

### What the TUI gives you

- **File explorer** -- persistent sidebar filtered to geospatial files only. Navigate your filesystem without the noise.
- **Expandable geodatabases** -- click a `.gdb` to expand it and see all layers inside. Select any layer to inspect it.
- **Metadata panel** -- CRS, extent, geometry type, feature count, and field summary at a glance. Displayed in a compact two-line card.
- **Attribute grid** -- all attribute rows for vector datasets streamed progressively (first 200 shown immediately, remainder loaded in the background). Band info for rasters.
- **Tabbed interface** -- Attributes and Fields tabs (field names, types and widths for vectors; band info for rasters). A Preview tab is planned.
- **Catppuccin Mocha theme** -- a dark color scheme that's easy on the eyes during long sessions.

### Keybindings

#### General

| Key | Action |
| --- | --- |
| `q` | Quit |
| `r` | Refresh current dataset |
| `Tab` / `Shift+Tab` | Cycle focus: explorer, Attributes grid, Fields grid |
| `Enter` | Select file or layer (focus then moves to the Attributes grid) |

#### File explorer (left panel)

| Key | Action |
| --- | --- |
| `j` / `k` | Move cursor down / up |
| `l` | Expand node (or enter first child if already expanded) |
| `h` | Collapse node (or move to parent if already collapsed) |
| `g,g` | Jump to top |
| `G` | Jump to bottom |
| `Ctrl+d` / `Ctrl+u` | Half-page down / up |
| `z,z` | Centre cursor in viewport |
| `/` | Open inline search bar |
| `n` / `N` | Next / previous search match |
| `Escape` | Dismiss search bar |
| Arrow keys | Navigate (alternative to vim keys) |

#### Data grid (right panel)

| Key | Action |
| --- | --- |
| `j` / `k` | Move cursor down / up |
| `h` / `l` | Scroll left / right |
| `g,g` | Jump to first row |
| `G` | Jump to last row |
| `Ctrl+d` / `Ctrl+u` | Half-page down / up |
| `z,z` | Centre cursor row in viewport |
| `/` | Open inline search bar |
| `n` / `N` | Next / previous search match |
| `Escape` | Dismiss search bar |
| Arrow keys | Navigate (alternative to vim keys) |

> **Search highlighting** -- matched rows get a subtle background tint and the matched substring is bolded in yellow.

### Supported formats

| Format | Extensions |
| --- | --- |
| Shapefile | `.shp` |
| File Geodatabase | `.gdb` (expandable -- browse individual layers) |
| Raster | `.tif`, `.tiff`, `.jp2`, `.png`, `.jpg`, `.jpeg`, `.img`, `.vrt`, `.dem` |

---

## CLI

For quick lookups, scripting, and piping into other tools.

### `geopeek info` -- dataset metadata

```bash
geopeek info path/to/data.shp
geopeek info path/to/data.gdb
geopeek info path/to/raster.tif

# JSON output
geopeek info path/to/data.shp --format json

# List layer names only
geopeek info path/to/data.gdb --layers
geopeek info path/to/data.gdb --layers --format json
```

### `geopeek peek` -- preview attribute rows

```bash
geopeek peek path/to/data.shp
geopeek peek path/to/data.gdb

# More rows
geopeek peek path/to/data.shp --limit 50

# Specific layer
geopeek peek path/to/data.gdb --layer buildings

# JSON output
geopeek peek path/to/data.shp --format json
```

### `geopeek schema` -- field/band schema

```bash
geopeek schema path/to/data.shp
geopeek schema path/to/raster.tif

# Specific layer
geopeek schema path/to/data.gdb --layer parcels

# JSON output
geopeek schema path/to/data.gdb --format json
```

### `geopeek extent` -- bounding box

```bash
geopeek extent path/to/data.shp
geopeek extent path/to/raster.tif

# Specific layer
geopeek extent path/to/data.gdb --layer roads

# JSON output
geopeek extent path/to/data.shp --format json
```

### CLI summary

| Command | What it shows |
| --- | --- |
| `info` | CRS, extent, feature count, geometry type, field schema, band info |
| `peek` | First N attribute rows for vector datasets |
| `schema` | Field name/type/width (vector) or band type/nodata/block size (raster) |
| `extent` | Bounding box (xmin, xmax, ymin, ymax) with CRS |

---

## Screenshots

### Shapefile info (CLI)

<img src="docs/images/info_shapefile.png" alt="Shapefile info output" width="600">

### Raster info (CLI)

<img src="docs/images/info_rasters_dem.png" alt="Raster info output" width="600">

## Development

```bash
# Run tests (inside the conda env)
python -m pytest tests/ -v

# TUI in Textual dev mode on sample_data/ (run `textual console` in another terminal)
./dev.sh

# Run as module
python -m geopeek info path/to/data.shp
```

## License

MIT
