# importing the libraries

import geopandas as gpd
import rasterio
from rasterio.plot import show
from rasterio.mask import mask
from rasterstats import zonal_stats
import matplotlib.pyplot as plt
import folium
import contextily as ctx
import numpy as np
import pandas as pd
from shapely.geometry import box
from pathlib import Path
import mapclassify
import webbrowser
import os

### Set paths and folders ###

base_dir = Path(__file__).resolve().parents[1]
data_dir = base_dir / "data"
raster =  data_dir / "uk_residential_population_2021.tif"
output_dir = base_dir / "outputs"

os.makedirs(data_dir, exist_ok=True)
os.makedirs(f"{output_dir}/maps", exist_ok=True)
os.makedirs(f"{output_dir}/tables", exist_ok=True)

print("Folders Ready :")
print("Data directory : ",data_dir )
print("Output directory : ",output_dir )
print("Raster : ", raster)

if os.path.exists(raster):
    print(f"The RASTER file exists at: {raster}")
else:
    print(f"Error: The RASTER file does NOT exist at: {raster}")
    print("Please verify the path in the 'raster' variable.")

### Getting CRS of raster ###

with rasterio.open(raster) as src:
  print("RASTER OPENED")
  print("CRS : ", src.crs)
  print("Resolution (x,y): ", src.res)
  print("Bounds:", src.bounds)
  print("Width x Height:", src.width, "x", src.height)

### Define AOI: Bristol, UK ###
minx, miny, maxx, maxy = 342606, 162021, 375378, 185404

aoi = gpd.GeoDataFrame(
   {"id": [1]},
   geometry=[box(minx, miny, maxx, maxy)],
   crs = "EPSG:27700"
)

aoi_proj = aoi.to_crs("EPSG:27700")

### Clip UK Population to AOI ###

clipped_raster = data_dir / "uk_residential_population_2021_clip.tif"

with rasterio.open(raster) as src:
    if aoi.crs != src.crs:
      aoi_raster = aoi.to_crs(src.crs)
      
    else:
      aoi_raster = aoi

    nodata_value = src.nodata
    geoms = [aoi_raster.geometry.iloc[0]]

    # perform clip
    out_image, out_transform = mask(src, geoms, crop=True)

    # update metadata for clipped raster
    out_meta = src.meta.copy()

    out_meta.update({
    "height": out_image.shape[1],
    "width": out_image.shape[2],
    "transform": out_transform
    })

    # Save the clipped raster to disk
    with rasterio.open(clipped_raster, "w", **out_meta) as dst:
        dst.write(out_image)

# Confirm file
print(f"Clipped raster saved at:{clipped_raster}")
print(f"The nodata value is {nodata_value}")

### Create fishnet grid over Bristol ###

def create_fishnet(aoi_gdf, cell_size_m):
   
   # Extract bounding box from AOI polygon in metres
    minx, miny, maxx, maxy = aoi_gdf.total_bounds
    xs = np.arange(minx, maxx, cell_size_m)
    ys = np.arange(miny, maxy, cell_size_m)

   # build square size grid cells
    cells = []
    for x in xs:
        for y in ys:
            cells.append(box(x, y, x + cell_size_m, y + cell_size_m))
        
    grid = gpd.GeoDataFrame(geometry=cells, crs=aoi_gdf.crs)
    grid_clip = gpd.overlay(grid, aoi_gdf, how="intersection")
    return grid_clip
   
cell_size = 1000
grid_proj = create_fishnet(aoi_proj, cell_size)

# Show grid count and preview
len(grid_proj), 
grid_proj.head()

### Zonal statistics: population per cell ###

grid_crs = grid_proj.crs
# use the clipped raster for stats
raster_clip = clipped_raster

# Perform zonal statistics using sum + mean on each grid cell
stats = zonal_stats(
    grid_proj,                # grid polygons
    clipped_raster,          # clipped Indirapuram raster
    stats=["sum", "mean"],   # population per cell
    nodata=nodata_value,     # UK Pops nodata value
    masked=True              # ignore nodata pixels
)

# Attach results to grid
grid_proj["pop_sum"] = [s["sum"] for s in stats]
grid_proj["pop_mean"] = [s["mean"] for s in stats]

print(grid_proj[["pop_sum", "pop_mean"]].head()) 

grid_proj["area_km2"] = grid_proj.geometry.area / 1e6
grid_proj["pop_density_km2"] = grid_proj["pop_sum"] / grid_proj["area_km2"]

grid_proj[["pop_sum", "area_km2", "pop_density_km2"]].head()

### Plot population per grid cell on a static map ###

fig, ax = plt.subplots(figsize=(8, 8))

#Plot grid using quantile-based colour scheme
grid_proj.plot(
   column="pop_sum",
   ax=ax,
   cmap="OrRd",
   legend=True,
   scheme="quantiles",
   k=5,
   alpha=0.6
)

# Add basemap
ctx.add_basemap(ax, crs=grid_proj.crs)

# Clean map appearance
ax.set_axis_off()
ax.set_title("Bristol - Population per 1km grid", fontsize=14)

# Save map to disk
map_path = f"{output_dir}/maps/bristol_pop_grid.png"
plt.tight_layout()
plt.savefig(map_path, dpi=300)
plt.close()

print("Static map saved at:", map_path)

### Interactive map ###

# convert grid to lat/lon for web display
grid_wgs84 = grid_proj.to_crs(epsg=4326)
centre = grid_wgs84.geometry.centroid
centre_y = centre.y.mean()
centre_x = centre.x.mean()

m = folium.Map(
   location=[centre_y, centre_x], 
   zoom_start=11,
   tiles="CartoDB Positron")

folium.GeoJson(
   grid_wgs84,
   tooltip=folium.GeoJsonTooltip(
      fields=["pop_sum", "pop_density_km2"],
      aliases=["Population:", "Density (per km2):"],
      localize=True
   )
).add_to(m)

# Save interactive map
interactive_map_path = output_dir / "maps" / "bristol_pop_grid_interactive.html"
m.save(interactive_map_path)

print("Interactive map saved at:", interactive_map_path)
webbrowser.open(interactive_map_path.as_uri())

### Summary table and export ###

summary = grid_proj["pop_sum"].describe()
print("Summary of population per grid:\n", summary)

# Top 10 most populated grid cells for hotspot analysis
top10 = grid_proj.nlargest(10, "pop_sum")[["pop_sum", "pop_density_km2"]]
print("\nTop 10 most populated cells:\n", top10)

# Define path for saving the CSV inside the outputs/tables folder
csv_path = f"{output_dir}/tables/indirapuram_population_grid_stats.csv"
grid_proj.drop(columns="geometry").to_csv(csv_path, index=False)

print("\n📄 CSV saved at:", csv_path)