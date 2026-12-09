import pandas as pd
import cartopy.crs as ccrs
import json

# added 2026-12-09
# TODO: create a list on the FIR boundaries to iterate over them instead of hardcoding each one
# TODO: center the map based on the FIR boundaries, based on the filename, instead of hardcoding the extent

def plot_firs(ax):
    """Plot all FIR (Flight Information Region) boundaries on the map.
    
    Args:
        ax: Matplotlib axes object with cartopy projection
    """
    # Add LPPO FIR (shapefile)
    lppo_fir = pd.read_csv(r'./shp/santa_maria.csv', delimiter=';')
    ax.plot(lppo_fir['Long'].tolist(), lppo_fir['Lat'].tolist(), 
            transform=ccrs.PlateCarree(), color="black", linewidth=2, zorder=-1)
    
    # Add Gander FIR (CSV)
    gander_fir = pd.read_csv(r'./shp/gander.csv', delimiter=';')
    ax.plot(gander_fir['Long'].tolist(), gander_fir['Lat'].tolist(), 
            transform=ccrs.PlateCarree(), color="red", linewidth=1.2, zorder=2)
    
    # Add Bodø FIR (CSV)
    bodo_fir = pd.read_csv('./shp/bodo.csv', delimiter=';')
    ax.plot(bodo_fir['Long'].tolist(), bodo_fir['Lat'].tolist(), 
            transform=ccrs.PlateCarree(), color="purple", linewidth=1.2, zorder=1)
    
    # Add BIRD FIR (CSV)
    bird_fir = pd.read_csv(r'./shp/reykjavik.csv', delimiter=';')
    ax.plot(bird_fir['Long'].tolist(), bird_fir['Lat'].tolist(), 
            transform=ccrs.PlateCarree(), color="blue", linewidth=1.2, zorder=1)
    
    # Add Nuuk FIR (shapefile)
    nuuk_fir = pd.read_csv(r'./shp/nuuk.csv', delimiter=';')
    ax.plot(nuuk_fir['Long'].tolist(), nuuk_fir['Lat'].tolist(), 
            transform=ccrs.PlateCarree(), color="green", linewidth=1.2, zorder=1)

    # Add EGGX FIR (CSV)
    eggx = pd.read_csv(r'./shp/shanwick.csv', delimiter=';')
    ax.plot(eggx['Long'].tolist(), eggx['Lat'].tolist(), 
            transform=ccrs.PlateCarree(), color="magenta", linewidth=1.2, zorder=1)
    
    # Add KZWY FIR (CSV)
    kzwy = pd.read_csv(r'./shp/new_york.csv', delimiter=';')
    ax.plot(kzwy['Long'].tolist(), kzwy['Lat'].tolist(), 
            transform=ccrs.PlateCarree(), color="purple", linewidth=1.2, zorder=1)
