import numpy as np
from pyproj import Geod

# Use WGS84 ellipsoid
geod = Geod(ellps="WGS84")

# Start (Bodø) and End (Svalbard)
lon1, lat1 = -13, 45
lon2, lat2 = -40, 45 

# Calculate constant forward azimuth (bearing) and distance
# Note: pyproj's inv() calculates geodesic (orthodrome); for a true loxodrome,
# interpolate linearly in Mercator space:
def loxodrome_points(lon1, lat1, lon2, lat2, n_points=50):
    # Convert latitudes to Mercator Y
    y1 = np.log(np.tan(np.pi / 4 + np.radians(lat1) / 2))
    y2 = np.log(np.tan(np.pi / 4 + np.radians(lat2) / 2))
    
    # Linear interpolation in Mercator space = Loxodrome
    lons = np.linspace(lon1, lon2, n_points)
    ys = np.linspace(y1, y2, n_points)
    
    # Convert Mercator Y back to latitude
    lats = np.degrees(2 * np.arctan(np.exp(ys)) - np.pi / 2)
    return list(zip(lons, lats))

coords = loxodrome_points(lon1, lat1, lon2, lat2)
print(f"Generated {len(coords)} loxodromic waypoints.", coords)
