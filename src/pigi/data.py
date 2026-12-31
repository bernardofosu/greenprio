"""Getting imagery: user's own files OR Earth Engine (kept in the cloud or downloaded)."""

# Planned functions:
#   get_lst(area, year, months=(1, 3), sensor='landsat', cloud_max=20)
#   get_imagery(area, year, months=(1, 3), source='hls', bands=None, cloud_max=20)
#   get_ndvi(area, year, months=(1, 3), source='hls')
#   get_population(area, year, source='worldpop')
#   download(image, path, scale=30, crs=None)   # tiles large areas automatically (geedim)
#   export_to_drive(image, name, scale=30)      # for very large areas
#   Every function in grid.py accepts either a file path or an Earth Engine image.
