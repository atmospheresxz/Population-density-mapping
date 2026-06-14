# Bristol Population Density Mapping

A geospatial analysis project that clips UK population raster data to the Bristol AOI, 
generates a 1 km grid, computes population and density per cell, and visualises the 
results using both static and interactive maps.

## Features
- Raster clipping with Rasterio
- 1 km fishnet grid generation
- Zonal statistics (sum, mean)
- Population density calculation
- Static map (Matplotlib + Contextily)
- Interactive map (Folium)

## Project Structure
Population-density-mapping/
│
├── data/
│   └── README.md
│
├── outputs/
│   ├── maps/
│   └── tables/
│
├── src/
│   └── population_density.py
│
├── requirements.txt
├── .gitignore
└── README.md


## Data
Download the UK residential population raster from WorldPop:
https://www.data.gov.uk/dataset/076cef76-337c-4e5f-8123-ef660e53a836/uk-gridded-population-at-1-km-resolution-for-2021-based-on-census-2021-2022-and-land-cover-2021

Place it in the `data/` folder.

Note: The raster is not included in this repository due to size and licensing.

