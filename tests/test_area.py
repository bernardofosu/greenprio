"""Tests for greenprio.area (no Earth Engine needed)."""
import geopandas as gpd
import pytest
from shapely.geometry import box

from greenprio import area


@pytest.fixture
def two_boxes(tmp_path):
    g = gpd.GeoDataFrame(geometry=[box(-0.3, 5.5, -0.2, 5.6), box(-0.2, 5.5, -0.1, 5.6)], crs=4326)
    path = tmp_path / "accra_test.gpkg"
    g.to_file(path)
    return g, path


@pytest.mark.filterwarnings("ignore:The boundary was in degrees")
def test_from_file_is_projected_and_dissolved(two_boxes):
    _, path = two_boxes
    a = area(path)
    assert len(a.gdf) == 1
    assert not a.crs.is_geographic
    assert a.crs.to_epsg() == 32630          # UTM 30N chosen automatically for Accra
    assert a.name == "accra_test"


@pytest.mark.filterwarnings("ignore:The boundary was in degrees")
def test_buffer_grows_area(two_boxes):
    _, path = two_boxes
    a, b = area(path), area(path, buffer=500)
    assert b.area_km2 > a.area_km2
    assert b.buffer_m == 500


def test_from_geodataframe_with_crs(two_boxes):
    g, _ = two_boxes
    a = area(g, crs="EPSG:32630", name="Accra")
    assert a.name == "Accra"
    assert a.crs.to_epsg() == 32630


@pytest.mark.filterwarnings("ignore:The boundary was in degrees")
@pytest.mark.parametrize("kwargs", [{}, {"country": "Ghana", "path_or_gdf": "x.gpkg"}])
def test_needs_exactly_one_source(kwargs):
    with pytest.raises(ValueError):
        area(**kwargs)


def test_rejects_degrees_crs(two_boxes):
    _, path = two_boxes
    with pytest.raises(ValueError):
        area(path, crs=4326)


def test_warns_when_crs_chosen_automatically(two_boxes):
    _, path = two_boxes
    with pytest.warns(UserWarning, match="chosen from the boundary's centre"):
        area(path)


def test_no_warning_when_crs_given(two_boxes, recwarn):
    _, path = two_boxes
    area(path, crs="EPSG:32630")
    assert not [w for w in recwarn if issubclass(w.category, UserWarning)]