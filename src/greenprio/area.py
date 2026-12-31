"""Study area: one area object from a file or a country / region name, reused for imagery, grid and clipping."""

# Planned functions:
#   area(path_or_gdf=None, country=None, admin1=None, admin2=None, crs=None)
#     - path_or_gdf: GeoPackage, shapefile, GeoJSON or GeoDataFrame
#     - country / admin1 / admin2: boundary from FAO GAUL in Earth Engine
#     - returns an Area object with .gdf (local) and .ee (Earth Engine geometry)
