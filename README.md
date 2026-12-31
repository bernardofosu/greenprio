# greenprio

Install with `pip install greenprio`, use with `import greenprio`.

Grid-based urban heat analysis and green infrastructure (GI) prioritisation.
Built alongside my MSc thesis on Greater Accra, Ghana.

## Planned features
- Study area from a file or a country / region name
- Imagery from your own files or Google Earth Engine (in the cloud or downloaded): LST, HLS bands, NDVI, population
- Analysis grid of any cell size from any boundary file
- Zonal statistics for LST, NDVI, built-up share, population
- Global Moran's I, LISA, Getis-Ord Gi*, OLS, SAR / SEM
- GI prioritisation index (equal or custom weights) with percentile classes
- LULC classification with RF, SVM and XGBoost, accuracy comparison, change matrix

## Install (development)
```bash
conda env create -f environment.yml
conda activate greenprio-dev
pip install -e ".[dev,gee]"
```
