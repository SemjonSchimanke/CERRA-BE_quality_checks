import xarray as xr
import os
import matplotlib.pyplot as plt
import cartopy.crs as ccrs

WRKDIR  = os.path.join("/ec/res4/scratch/smos/Long-term")
fCERRA1 = os.path.join(WRKDIR,"CERRA","CERRA_monthly_1961-1990_ymommean.grb")
fCERRA2 = os.path.join(WRKDIR,"CERRA","CERRA_monthly_1996-2025_ymommean.grb")
fERA5_1 = os.path.join(WRKDIR,"ERA5","ERA5_monthly_1961-1990_ymommean.grb")
fERA5_2 = os.path.join(WRKDIR,"ERA5","ERA5_monthly_1996-2025_ymommean.grb")


############################################
# Functions to prepare the data

def select_one_variable(filename, shortname="avg_2t"):
    ds_var = xr.open_dataset(
        filename,
        engine="cfgrib",
        backend_kwargs={
            "filter_by_keys": {"shortName": shortname}
        }
    )
    return ds_var

def prepare_time(ds):
    ds = ds.swap_dims({"step": "valid_time"})
    ds = ds.drop_vars("time")
    ds = ds.rename({"valid_time": "time"})
    return ds


def remap_to_cerra_grid(era_ds, cerra_ds):
    era = era_ds.copy()
    era = era.sortby("latitude")
    era = era.sortby("longitude")
    target_longitude = ((cerra_ds["longitude"] + 180) % 360) - 180
    era_on_cerra = era.interp(latitude=cerra_ds["latitude"],
                              longitude=target_longitude, method="linear")
    era_on_cerra = era_on_cerra.assign_coords(latitude=cerra_ds["latitude"],
                                              longitude=cerra_ds["longitude"])
    return era_on_cerra

####################################################
# Preparation of data
CERRA_t2m = select_one_variable(fCERRA1)
CERRA_t2m = prepare_time(CERRA_t2m)
CERRA_t2m2 = select_one_variable(fCERRA2)
CERRA_t2m2 = prepare_time(CERRA_t2m2)

ERA5_t2m = select_one_variable(fERA5_1, shortname="2t")
era5_on_cerra = remap_to_cerra_grid(ERA5_t2m, CERRA_t2m)
ERA5_t2m2 = select_one_variable(fERA5_2, shortname="2t")
era5_on_cerra2 = remap_to_cerra_grid(ERA5_t2m2, CERRA_t2m)

CERRA_mean  = CERRA_t2m.mean(dim="time") - 273.15
CERRA_mean2 = CERRA_t2m2.mean(dim="time") - 273.15
ERA5_mean   = era5_on_cerra.mean(dim="time") - 273.15
ERA5_mean2  = era5_on_cerra2.mean(dim="time") - 273.15

difference = CERRA_mean["avg_2t"] - ERA5_mean["t2m"]
# Climate change signals
CERRA_change = CERRA_mean2["avg_2t"] - CERRA_mean["avg_2t"]
ERA5_change  = ERA5_mean2["t2m"] - ERA5_mean["t2m"]
change_diff  = CERRA_change - ERA5_change

####################################################
# General projection used for the plots in this notebook:                                    
proj = ccrs.LambertConformal(central_latitude=50.0, central_longitude=8.0, standard_parallels=(50.0,), false_easting=2937000.04508007, 
                             false_northing=2937000.00945589, globe=ccrs.Globe(semimajor_axis=6371229.0, semiminor_axis=6371229.0))
wind_map, bias_map = "RdBu_r", "RdBu_r"

####################################################
# Plotting function mean
def plot_t2m_mean(CERRA, ERA5, difference, maxmin=[-5, 25]):

    if isinstance(CERRA, xr.Dataset):
        cerra_1 = CERRA.to_array().values[0]
        era_1 = ERA5.to_array().values[0]
    else:
        cerra_1 = CERRA
        era_1 = ERA5
    minvalue = maxmin[0]
    maxvalue = maxmin[1]

    # Set up the figure  
    fig, axs = plt.subplots(1, 3, figsize=(12, 4), subplot_kw={"projection": proj})
    panels = [(cerra_1, "CERRA", wind_map, minvalue, maxvalue), (era_1, "ERA5", wind_map, minvalue, maxvalue), (difference, "CERRA − ERA5", bias_map, -5, 5)]

    # Plotting...                                                                            
    for ax, (data, title, cmap, vmin, vmax) in zip(axs, panels):
        lon = ((CERRA.longitude + 180) % 360) - 180
        lat = CERRA.latitude
        mesh = ax.pcolormesh(lon, lat, data, transform=ccrs.PlateCarree(), shading="auto", cmap=cmap, vmin=vmin, vmax=vmax)
        ax.coastlines(resolution="50m", linewidth=0.6, zorder=10)
        ax.set_title(title)
        ax.set_xticks([])
        ax.set_yticks([])
        if title == "CERRA": speed_plot = mesh
        if title == "CERRA − ERA5": difference_plot = mesh

    fig.colorbar(speed_plot, ax=axs[:2], orientation="horizontal", shrink=0.8, pad=0.08, label="Mean temperature at 2 m [degC]")
    fig.colorbar(difference_plot, ax=axs[2], orientation="horizontal", shrink=0.8, pad=0.08, label="CERRA − ERA5 [degC]")
    fig.suptitle(f"Mean temperature 1961 - 1990", fontsize=15)
    fig.savefig("/home/smos/Figures/CERRA-ERA5_longterm/CERRA-ERA5_climate_normal.png", dpi=200, format="png")

####################################################
# Let's plot
plot_t2m_mean(CERRA_mean, ERA5_mean, difference, maxmin=[-5, 25])

####################################################
# Plotting function climate change
def plot_t2m_change(CERRA, ERA5, difference, maxmin=[-5, 25]):

    if isinstance(CERRA, xr.Dataset):
        cerra_1 = CERRA.to_array().values[0]
        era_1 = ERA5.to_array().values[0]
    else:
        cerra_1 = CERRA
        era_1 = ERA5
    minvalue = maxmin[0]
    maxvalue = maxmin[1]

    # Set up the figure  
    fig, axs = plt.subplots(1, 3, figsize=(12, 4), subplot_kw={"projection": proj})
    panels = [(cerra_1, "CERRA", wind_map, minvalue, maxvalue),
              (era_1, "ERA5", wind_map, minvalue, maxvalue),
              (difference, "CERRA − ERA5", bias_map, -1, 1)]

    # Plotting...                                                                            
    for ax, (data, title, cmap, vmin, vmax) in zip(axs, panels):
        lon = ((CERRA.longitude + 180) % 360) - 180
        lat = CERRA.latitude
        mesh = ax.pcolormesh(lon, lat, data, transform=ccrs.PlateCarree(), shading="auto", cmap=cmap, vmin=vmin, vmax=vmax)
        ax.coastlines(resolution="50m", linewidth=0.6, zorder=10)
        ax.set_title(title)
        ax.set_xticks([])
        ax.set_yticks([])
        if title == "CERRA": speed_plot = mesh
        if title == "CERRA − ERA5": difference_plot = mesh

    fig.colorbar(speed_plot, ax=axs[:2], orientation="horizontal", shrink=0.8, pad=0.08, label="Temperature change at 2 m [degC]")
    fig.colorbar(difference_plot, ax=axs[2], orientation="horizontal", shrink=0.8, pad=0.08, label="CERRA − ERA5 [degC]")
    fig.suptitle(f"Temperature difference 2025 - 1996 minus 1961 - 1990", fontsize=15)
    fig.savefig("/home/smos/Figures/CERRA-ERA5_longterm/CERRA-ERA5_climate_change.png", dpi=200, format="png")

####################################################
# Let's plot
plot_t2m_change(CERRA_change, ERA5_change, change_diff, maxmin=[-2, 2])

####################################################


    
