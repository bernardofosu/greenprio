"""Analysis grid: build the grid and attach raster values to each cell. Shared base for all steps."""

# Planned functions:
#   make_grid(boundary, cell_size=100, crs=None, buffer=200, rule='centroid')
#   add_raster(grid, raster, name, stat='mean')   # raster = file path OR Earth Engine image
#   add_class_share(grid, lulc_raster, name, class_value)
