#importing the libraries

import geopandas as gpd
import rasterio
from rasterio.plot import show
from rasterstats import zonal_stats
import matplotlib.pyplot as plt
import folium
import contextily as ctx
import numpy as np
import pandas as pd
from shapely.geometry import box
from pathlib import Path
import os

# Set paths and folders
base_dir = Path(__file__).parent.resolve()
data_dir = base_dir / "data" / "uk_residential_population_2021.tif"
output_dir = base_dir / "outputs"