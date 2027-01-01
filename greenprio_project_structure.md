# 🌿 greenprio: project structure and function plan

Install name: `greenprio` (`pip install greenprio`)
Import name: `greenprio` (`import greenprio`), the same name as the install name
Folder: `D:\greenprio` (created directly on drive D)
Created by: `create_package_structure.py` (safe to run again, never overwrites files)

The package prioritises where green infrastructure should go. Heat is the first hazard (from the MSc thesis, Greater Accra, 2016 to 2026), so the first modules follow the thesis research questions. Other hazards (e.g. flood) can be added later as new modules.

---

## 📁 1. Folder tree

```
greenprio/
├── src/greenprio/            the package code (what users import)
│   ├── __init__.py
│   ├── io.py
│   ├── area.py
│   ├── data.py
│   ├── gee.py
│   ├── grid.py
│   ├── classify.py
│   ├── change.py
│   ├── heat.py
│   ├── spatial_stats.py
│   ├── priority.py
│   ├── viz.py
│   ├── pipeline.py
│   ├── cli.py
│   └── utils.py
├── tests/                    automatic tests, one file per module
│   └── data/                 tiny test files
├── docs/                     documentation website (MkDocs)
│   └── api/
├── examples/                 tutorial notebooks
├── data/sample/              small sample data so examples run fast
├── .github/workflows/        GitHub Actions (tests on every push)
├── pyproject.toml            package name, version, dependencies
├── environment.yml           conda environment (greenprio-dev)
├── mkdocs.yml                docs website settings
├── README.md                 front page on GitHub and PyPI
├── CHANGELOG.md              what changed in each version
├── LICENSE                   MIT
└── .gitignore                files Git ignores (big rasters, caches)
```

---

## 🛰️ 2. The path every user follows

```python
import greenprio

# 1. Study area: own file OR country / region name
aoi = greenprio.area("accra_boundary.gpkg", buffer=500)   # buffer in metres: 0, 100, 200, 500, 1000 ...
aoi = greenprio.area(country="Ghana", admin1="Greater Accra")

# 2. Connect to Earth Engine (only if imagery comes from there)
greenprio.gee.init(project="my-gee-project")

# 3. Choose year, season, bands
lst = greenprio.get_lst(aoi, year=2026, months=(1, 3))
img = greenprio.get_imagery(aoi, year=2026, months=(1, 3), source="hls",
                            bands=["blue", "green", "red", "nir", "swir1", "swir2"])

# 4a. Keep it in Earth Engine ...
grid = greenprio.make_grid(aoi, cell_size=100)
grid = greenprio.add_raster(grid, lst, name="lst")

# 4b. ... or download it
greenprio.download(lst, "accra_lst_2026.tif", scale=30)

# 5. Own images: just pass the path
grid = greenprio.add_raster(grid, "my_own_lst.tif", name="lst")
```

Three ways in: **own files**, **Earth Engine in the cloud**, or **Earth Engine downloaded**. After that, every step is the same.

---

## 🧩 3. Modules (src/greenprio/) and what goes in each

### `__init__.py`
The front door of the package. Holds the version number and decides which functions users can call directly as `greenprio.make_grid(...)` instead of `greenprio.grid.make_grid(...)`.

### `io.py` (reading and writing)
| Function | Input | Output |
|---|---|---|
| `read_vector(path_or_gdf)` | GeoPackage, shapefile, GeoJSON path, or a GeoDataFrame | GeoDataFrame |
| `read_raster(path)` | GeoTIFF path | raster object |
| `save(gdf, path)` | GeoDataFrame | file on disk (format from extension) |

### `area.py` (study area, defined once and reused)
| Function | Input | Output |
|---|---|---|
| `area(path_or_gdf=None, country=None, admin1=None, admin2=None, crs=None, buffer=0)` | GeoPackage, shapefile, GeoJSON, GeoDataFrame, or a country / region name (FAO GAUL in Earth Engine) | `Area` object with `.gdf` (local) and `.ee` (Earth Engine geometry) |

The same area (with its buffer) is used for the imagery, the grid and the clipping, so the whole workflow stays consistent. The buffer lives here, not in `gee.py`, so it works for Earth Engine and for the user's own files.

### `data.py` (getting imagery)
| Function | Purpose |
|---|---|
| `get_lst(area, year, months=(1, 3), sensor="landsat", cloud_max=20)` | land surface temperature for a year and season |
| `get_imagery(area, year, months=(1, 3), source="hls", bands=None, cloud_max=20)` | cloud-masked composite with the chosen bands |
| `get_ndvi(area, year, months=(1, 3), source="hls")` | NDVI |
| `get_population(area, year, source="worldpop")` | population per cell |
| `download(image, path, scale=30, crs=None)` | saves an Earth Engine image as GeoTIFF; splits large areas into tiles (geedim), since direct downloads are limited to about 32 MB per request |
| `export_to_drive(image, name, scale=30)` | for very large areas |

### `grid.py` (shared base for all steps)
| Function | Input | Output |
|---|---|---|
| `make_grid(boundary, cell_size=100, crs=None, buffer=200, rule="centroid")` | boundary file or GeoDataFrame | grid GeoDataFrame with `cell_id` |
| `add_raster(grid, raster, name, stat="mean")` | grid + raster as a **file path or Earth Engine image** (LST, NDVI, population) | grid with a new column |
| `add_class_share(grid, lulc_raster, name, class_value)` | grid + LULC map | grid with share of a class (e.g. built-up %) |

### `gee.py` (Earth Engine connection and helpers, optional: `pip install greenprio[gee]`)
| Function | Purpose |
|---|---|
| `init(project)` | sign in to Earth Engine once |
| `is_connected()` | check the connection |
| `mask_clouds_hls(image)`, `mask_clouds_landsat(image)` | cloud masking used by `data.py` |
| `zonal(grid, image, name, stat)` | zonal statistics on the grid via `reduceRegions` |
| `sample(training, image)` | pixel values at training points via `sampleRegions` |

Users mostly call `data.py`; `gee.py` does the Earth Engine work behind it.

### `classify.py` (RQ1: land use and land cover classification)
| Function or class | Purpose |
|---|---|
| `extract_training(training, imagery, class_field)` | pixel values at the training points |
| `classify(training, imagery, class_field, models=["rf","svm","xgboost"], compare=True, backend="local")` | trains the chosen models, returns a `ClassificationResult` |
| `class ClassificationResult` | keeps the models and results: `.report()` accuracy, precision, recall, F1 for all models side by side; `.compare()`; `.mcnemar()`; `.save_map(path, model=...)` |

Backends: `"gee"` (RF, SVM, gradient boosting run in Earth Engine) or `"local"` (any scikit-learn model and XGBoost, which Earth Engine does not have).

### `change.py` (RQ1: land cover change)
| Function | Purpose |
|---|---|
| `transition_matrix(lulc_t1, lulc_t2, pixel_area_ha=0.09)` | from-to table in hectares (30 m pixel = 0.09 ha) |
| `change_summary(...)` | gains, losses, net change per class |

### `heat.py` (RQ2: land surface temperature)
| Function | Purpose |
|---|---|
| `lst_by_class(lst, lulc)` | mean LST per land cover class |
| `lst_change_by_transition(lst_t1, lst_t2, lulc_t1, lulc_t2)` | LST change for each change type (e.g. vegetation to built-up) |

### `spatial_stats.py` (RQ2 and RQ3: spatial statistics)
| Function | Purpose |
|---|---|
| `weights(grid, method="queen")` | spatial weights (queen, rook, distance band, k nearest) |
| `moran(grid, field)` | Global Moran's I |
| `lisa(grid, field, fdr=0.05)` | local clusters HH, LL, HL, LH |
| `gi_star(grid, field, fdr=0.05)` | hot and cold spots |
| `correlation(grid, y, xs, method="pearson")` | Pearson or Spearman |
| `ols(grid, y, xs)` | ordinary least squares with VIF |
| `residual_moran(model, w)` | Moran's I on OLS residuals |
| `lm_tests(model, w)` | Lagrange Multiplier tests (SAR or SEM?) |
| `spatial_regression(grid, y, xs, model="sar")` | SAR or SEM |

### `priority.py` (RQ4: green infrastructure prioritisation index)
| Function | Purpose |
|---|---|
| `normalise(grid, fields)` | min-max scaling to 0 to 1 |
| `priority_index(grid, components, weights="equal", name="pi_gi")` | PI_GI with equal weights or a dict of custom weights |
| `classify_percentile(grid, field, breaks=(25, 50, 75))` | low, moderate, high, very high |
| `district_summary(grid, districts, field)` | values per district (for horizontal bar charts) |

### `viz.py` (maps and charts)
| Function | Purpose |
|---|---|
| `map(grid, field)` | quick interactive map (leafmap) |
| `bar_chart_districts(summary)` | sorted horizontal bar chart |
| `moran_scatter(...)` | Moran scatterplot |

Final maps for publications stay in QGIS; `viz.py` is for quick checks.

### `pipeline.py` (everything in one run)
`class Pipeline` reads `config.yaml` (boundary, rasters, cell size, weights) and runs all steps in order: `Pipeline.from_yaml("config.yaml").run()`

### `cli.py` (command line)
`greenprio run config.yaml` from the terminal, without opening Python.

### `utils.py` (helpers)
CRS checks, input validation, logging, small shared functions.

---

## ✍️ 4. How to write each function

Rules for every function:
- **Functions by default.** Data in, data out (usually a GeoDataFrame in and a GeoDataFrame out).
- **Classes only when something must keep state** (`ClassificationResult`, `Pipeline`).
- **No hardcoded values.** Cell size, CRS, weights and thresholds are parameters with sensible defaults.
- **Accept a path or an object.** `read_vector()` handles both, so every function can take either. Raster inputs can be a file path or an Earth Engine image.
- **A docstring for each function.** It becomes the documentation website automatically.

Template:

```python
def make_grid(boundary, cell_size=100, crs=None, buffer=200, rule="centroid"):
    """Create a square analysis grid over a study area.

    Parameters
    ----------
    boundary : str or GeoDataFrame
        Study area boundary (GeoPackage, shapefile, GeoJSON or GeoDataFrame).
    cell_size : float, default 100
        Cell size in metres.
    crs : str, optional
        Projected CRS, e.g. "EPSG:32630". If None, the boundary CRS is used.
    buffer : float, default 200
        Buffer in metres around the boundary before building the grid.
    rule : {"centroid", "intersect"}, default "centroid"
        Which cells to keep.

    Returns
    -------
    GeoDataFrame
        Grid with a unique `cell_id` column.

    Examples
    --------
    >>> grid = greenprio.make_grid("accra_boundary.gpkg", cell_size=100)
    """
    ...
```

---

## 🔁 5. Workflow: from thesis code to package

1. Write the thesis step in the notebook as a **function** (not loose cells).
2. When it works, move the function into the right module (table above).
3. Write one small test in `tests/test_<module>.py`.
4. Call it from the notebook with `import greenprio` (editable install picks up changes at once).
5. Commit to GitHub; GitHub Actions runs the tests automatically.

---

## 🚀 6. Build order (versions)

| Version | Content | Thesis part |
|---|---|---|
| 0.0.1 | empty structure, reserves the name on PyPI | |
| 0.1.0 | `io`, `grid`, `spatial_stats`, `priority` | RQ2 to RQ4, GI side |
| 0.2.0 | `change`, `heat` | RQ1 change, RQ2 |
| 0.3.0 | `classify` (local backend) | RQ1 classification |
| 0.4.0 | `area`, `data`, `gee`, `pipeline`, `cli` | full workflow, imagery from Earth Engine |
| later | new modules (e.g. `flood.py`, `vulnerability.py`) | PhD and other projects |

Each release: raise the version in `pyproject.toml`, add a line to `CHANGELOG.md`. To remove a function, warn first, remove it in a later version.

---

## ⚙️ 7. Setup commands

```bash
python create_package_structure.py
cd D:/greenprio
conda env create -f environment.yml
conda activate greenprio-dev
pip install -e ".[dev,gee]"      # editable install with tests, docs and Earth Engine
earthengine authenticate         # once, to connect your Google account
pytest                           # run the tests
mkdocs serve                     # preview the docs website
```

To add a new folder or file later: add it to `FOLDERS` or `FILES` in `create_package_structure.py` and run it again.