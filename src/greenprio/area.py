"""Study area: one area object from a file or a country / region name.

The same ``Area`` is reused for imagery, the analysis grid and clipping, so
the whole workflow works on exactly the same boundary (and buffer).

Examples
--------
>>> import greenprio
>>> aoi = greenprio.area("accra_boundary.gpkg", buffer=500)
>>> aoi = greenprio.area(country="Ghana", admin1="Greater Accra")   # needs Earth Engine
>>> aoi.gdf        # GeoDataFrame (projected, in metres)
>>> aoi.ee         # Earth Engine geometry (WGS 84)
"""

import warnings
from pathlib import Path
from typing import Optional, Union

import geopandas as gpd
from pyproj import CRS

PathLike = Union[str, Path]

# FAO GAUL boundaries in Google Earth Engine
_GAUL = {
    0: "FAO/GAUL/2015/level0",
    1: "FAO/GAUL/2015/level1",
    2: "FAO/GAUL/2015/level2",
}


class Area:
    """A study area: one (dissolved) boundary in a projected CRS in metres.

    Create it with :func:`area` rather than directly.

    Attributes
    ----------
    gdf : GeoDataFrame
        The boundary as a one-row GeoDataFrame in a projected CRS (metres).
    name : str
        Label used in messages and file names.
    buffer_m : float
        Buffer (metres) already applied to the boundary.
    """

    def __init__(self, gdf: gpd.GeoDataFrame, name: str = "area", buffer_m: float = 0.0):
        if gdf.crs is None:
            raise ValueError("The boundary has no CRS. Set one before creating an Area.")
        if CRS.from_user_input(gdf.crs).is_geographic:
            raise ValueError(
                "Area needs a projected CRS in metres. Pass crs=... with a projected CRS, "
                "or leave crs=None to choose the UTM zone automatically."
            )
        self.gdf = gdf
        self.name = name
        self.buffer_m = float(buffer_m)
        self._ee = None

    # ------------------------------------------------------------------ info
    @property
    def crs(self):
        """Coordinate reference system of the area (projected, metres)."""
        return self.gdf.crs

    @property
    def geometry(self):
        """The boundary as one shapely geometry."""
        return self.gdf.geometry.iloc[0]

    @property
    def bounds(self):
        """(xmin, ymin, xmax, ymax) in the area's CRS."""
        return tuple(float(v) for v in self.gdf.total_bounds)

    @property
    def area_km2(self) -> float:
        """Size of the area in square kilometres."""
        return float(self.geometry.area / 1e6)

    def __repr__(self) -> str:
        return (
            f"Area(name='{self.name}', crs='{self.crs.to_string()}', "
            f"area_km2={self.area_km2:,.1f}, buffer_m={self.buffer_m:g})"
        )

    # ------------------------------------------------------------- changes
    def buffer(self, distance: float) -> "Area":
        """Return a new Area grown (or shrunk, if negative) by ``distance`` metres."""
        if distance == 0:
            return self
        g = self.gdf.copy()
        g["geometry"] = g.geometry.buffer(distance)
        return Area(g, self.name, self.buffer_m + distance)

    def to_crs(self, crs) -> "Area":
        """Return the same Area in another projected CRS."""
        return Area(self.gdf.to_crs(crs), self.name, self.buffer_m)

    def to_file(self, path: PathLike, **kwargs) -> Path:
        """Save the boundary (format from the extension, e.g. .gpkg, .shp, .geojson)."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.gdf.to_file(path, **kwargs)
        return path

    # -------------------------------------------------------- Earth Engine
    @property
    def ee(self):
        """The boundary as an ``ee.Geometry`` in WGS 84 (needs ``pip install greenprio[gee]``)."""
        if self._ee is None:
            ee = _import_ee()
            geom = self.gdf.to_crs(4326).geometry.iloc[0]
            self._ee = ee.Geometry(geom.__geo_interface__)
        return self._ee


# ---------------------------------------------------------------- factory
def area(
    path_or_gdf: Optional[Union[PathLike, gpd.GeoDataFrame, gpd.GeoSeries]] = None,
    country: Optional[str] = None,
    admin1: Optional[str] = None,
    admin2: Optional[str] = None,
    crs=None,
    buffer: float = 0.0,
    name: Optional[str] = None,
    layer: Optional[str] = None,
) -> Area:
    """Create the study area once and reuse it everywhere.

    Give either a file / GeoDataFrame, or a country (and optionally a region).

    Parameters
    ----------
    path_or_gdf : str, Path, GeoDataFrame or GeoSeries, optional
        Boundary file (GeoPackage, shapefile, GeoJSON, ...) or an object already loaded.
        All features are dissolved into one boundary.
    country : str, optional
        Country name as in FAO GAUL, e.g. "Ghana". Needs Earth Engine.
    admin1 : str, optional
        First-level region, e.g. "Greater Accra".
    admin2 : str, optional
        Second-level district within ``admin1``.
    crs : str or int, optional
        Projected CRS in metres, e.g. "EPSG:32630". If None, the boundary's own CRS
        is kept when it is projected; otherwise the matching UTM zone is chosen.
    buffer : float, default 0
        Buffer in metres added around the boundary (e.g. 100, 200, 500, 1000).
    name : str, optional
        Label for the area. Defaults to the file name or the region name.
    layer : str, optional
        Layer name inside a GeoPackage with several layers.

    Returns
    -------
    Area

    Examples
    --------
    >>> aoi = area("accra_boundary.gpkg", buffer=500)
    >>> aoi = area(country="Ghana", admin1="Greater Accra", crs="EPSG:32630")
    """
    from_file = path_or_gdf is not None
    from_name = country is not None
    if from_file == from_name:
        raise ValueError("Give either path_or_gdf OR country (with optional admin1/admin2), not both or neither.")
    if buffer < 0 and from_name:
        raise ValueError("A negative buffer is only allowed for file boundaries.")

    if from_file:
        gdf, default_name = _read_boundary(path_or_gdf, layer)
    else:
        gdf = _gaul_boundary(country, admin1, admin2)
        default_name = admin2 or admin1 or country

    if gdf.empty:
        raise ValueError("The boundary is empty.")
    if gdf.crs is None:
        raise ValueError(
            "The boundary has no CRS. Set it first, e.g. gdf.set_crs('EPSG:4326'), "
            "or fix the file's projection."
        )

    gdf = _to_projected(gdf, crs)
    geom = gdf.geometry.union_all() if hasattr(gdf.geometry, "union_all") else gdf.geometry.unary_union
    one = gpd.GeoDataFrame({"name": [name or default_name]}, geometry=[geom], crs=gdf.crs)
    one["geometry"] = one.geometry.make_valid() if hasattr(one.geometry, "make_valid") else one.geometry.buffer(0)

    return Area(one, name or default_name).buffer(buffer)


# ---------------------------------------------------------------- helpers
def _read_boundary(src, layer):
    if isinstance(src, gpd.GeoSeries):
        return gpd.GeoDataFrame(geometry=src), "area"
    if isinstance(src, gpd.GeoDataFrame):
        return src, "area"
    path = Path(src)
    if not path.exists():
        raise FileNotFoundError(f"Boundary file not found: {path}")
    gdf = gpd.read_file(path, layer=layer) if layer else gpd.read_file(path)
    return gdf, path.stem


def _to_projected(gdf, crs):
    if crs is not None:
        target = CRS.from_user_input(crs)
        if target.is_geographic:
            raise ValueError(f"crs={crs} is in degrees. Use a projected CRS in metres (for example a UTM zone).")
        return gdf.to_crs(target)
    if CRS.from_user_input(gdf.crs).is_geographic:
        utm = gdf.estimate_utm_crs()
        warnings.warn(
            f"The boundary was in degrees, so it was projected to EPSG:{utm.to_epsg()} "
            f"({utm.name}, chosen from the boundary's centre). "
            "To use a different projected CRS, pass crs=...",
            UserWarning,
            stacklevel=3,
        )
        return gdf.to_crs(utm)
    return gdf


def _import_ee():
    try:
        import ee  # noqa: F401
    except ImportError as err:
        raise ImportError(
            "Earth Engine is not installed. Run: pip install greenprio[gee]  "
            "and then greenprio.gee.init(project='your-project')."
        ) from err
    return ee


def _gaul_boundary(country, admin1, admin2):
    ee = _import_ee()
    level = 2 if admin2 else 1 if admin1 else 0
    fc = ee.FeatureCollection(_GAUL[level]).filter(ee.Filter.eq("ADM0_NAME", country))
    if admin1:
        fc = fc.filter(ee.Filter.eq("ADM1_NAME", admin1))
    if admin2:
        fc = fc.filter(ee.Filter.eq("ADM2_NAME", admin2))
    try:
        feats = fc.getInfo()["features"]
    except Exception as err:  # not initialised, no access, network ...
        raise RuntimeError(
            "Could not read the boundary from Earth Engine. Run greenprio.gee.init(project=...) first."
        ) from err
    if not feats:
        wanted = " / ".join(x for x in (country, admin1, admin2) if x)
        raise ValueError(f"No FAO GAUL boundary found for '{wanted}'. Check the spelling used in GAUL.")
    return gpd.GeoDataFrame.from_features(feats, crs="EPSG:4326")