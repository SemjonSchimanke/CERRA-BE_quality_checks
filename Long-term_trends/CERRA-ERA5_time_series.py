#!/usr/bin/env python
# coding: utf-8

# In[1]:


import os
import glob
import numpy as np
import pandas as pd
import xarray as xr


# In[2]:


DIR_ERA5 = "/ec/res4/scratch/smos/Long-term/ERA5/"
DIR_CERRA = "/ec/res4/scratch/smos/Long-term/CERRA/"
DIR_OUT = "/ec/res4/scratch/smos/Long-term/processed_data"

### Choose T2M or SI10
process_variable = "T2M"

files_ERA5 = glob.glob(
    os.path.join(DIR_ERA5, "ERA5_monthly_????-????.grb") )

files_CERRA = glob.glob(
    os.path.join(DIR_CERRA, "CERRA_monthly_????-????.grb") )

# Hamburg to Kiew
region_CE = {
    "lon_min": 10,
    "lon_max": 30,
    "lat_min": 51,
    "lat_max": 54,
    "name": "Central Europe",
    "savename": f"CentralEurope_{process_variable}",
}

# Iberian Peninsula
region_IP = {
    "lon_min": -9,
    "lon_max":  3,
    "lat_min": 37,
    "lat_max": 43,
    "name": "Iberian Peninsula",
    "savename": f"IberianPeninsula_{process_variable}",
}

region=region_IP

variables = {
    "T2M": {
        "ERA5": {
            "shortName": "2t",
            "typeOfLevel": "surface",
            "level": 0
        },
        "CERRA": {
            "shortName": "2t",
            "typeOfLevel": "heightAboveGround",
            "level": 2
        },
        "longname": "2-m temperature",
        "units": "°C",
    },

    "SI10": {
        "ERA5": {
            "shortName": "10si",
            "typeOfLevel": "surface",
            "level": 0
        },
        "CERRA": {
            "shortName": "10si",
            "typeOfLevel": "heightAboveGround",
            "level": 10
        },
        "longname": "10-m wind speed",
        "units": "m/s",
    },
}

varinfo = variables[process_variable]


# In[3]:


def regional_mean(files, region, grib_filter):

    series = []

    for filename in sorted(files):

        print(f"Processing {filename}")

        with xr.open_dataset(
            filename,
            engine="cfgrib",
            backend_kwargs={
                "indexpath": "",
                "filter_by_keys": grib_filter
            }
        ) as ds:

            var = list(ds.data_vars)[0]
            da = ds[var]

            # Identify time coordinate
            if "valid_time" in da.dims and "time" not in da.dims:
                da = da.rename({"valid_time": "time"})

            if "time" not in da.dims:
                raise ValueError(f"No time dimension in {filename}")

            # Identify geographical coordinates
            lat_name = next(
                c for c in ["latitude", "lat"] if c in da.coords
            )
            lon_name = next(
                c for c in ["longitude", "lon"] if c in da.coords
            )

            lat = da[lat_name]
            lon = da[lon_name]

            # Normalize longitude to -180 ... 180
            lon_normalized = (lon + 180) % 360 - 180

            # Select region
            mask = (
                (lat >= region["lat_min"]) &
                (lat <= region["lat_max"]) &
                (lon_normalized >= region["lon_min"]) &
                (lon_normalized <= region["lon_max"])
            )

            da_region = da.where(mask)

            # Cosine latitude weighting
            weights = np.cos(np.deg2rad(lat))
            weights = weights.where(mask, 0).fillna(0)

            spatial_dims = tuple(
                dict.fromkeys(lat.dims + lon.dims)
            )

            regional_mean = (
                da_region
                .weighted(weights)
                .mean(dim=spatial_dims)
                .load()
            )

            # Convert Kelvin to Celsius if necessary
            units = da.attrs.get("units", "").lower()

            if units in ["k", "kelvin"]:
                regional_mean = regional_mean - 273.15

            regional_mean.attrs["units"] = "degC"

            series.append(regional_mean)

    # Combine all files
    result = xr.concat(series, dim="time")
    result = result.sortby("time")

    # Remove duplicate timestamps, if any
    _, unique_indices = np.unique(
        result.time.values,
        return_index=True
    )

    result = result.isel(time=np.sort(unique_indices))

    return result


# In[4]:


infile = os.path.join(
    DIR_OUT,
    f"ERA5_CERRA_{region['savename']}.nc"
)

if os.path.exists(infile):
    print(f"Loading existing data: {infile}")
    ds = xr.open_dataset(infile).load()

else:
    print("Processing GRIB files...")
    print(varinfo["ERA5"])
    ERA5 = regional_mean(
        files_ERA5,
        region,
        grib_filter=varinfo["ERA5"]
    )

    CERRA = regional_mean(
        files_CERRA,
        region,
        grib_filter=varinfo["CERRA"]
    )


    df = pd.concat(
        [
            ERA5.to_series().rename("ERA5"),
            CERRA.to_series().rename("CERRA")
        ],
        axis=1
    )

    df.index = pd.to_datetime(df.index)
    df = df.sort_index()

    ###################################
    # Number of days per month
    days = pd.Series(
        df.index.days_in_month,
        index=df.index
    )

    # Weighted monthly values
    weighted = df.mul(days, axis=0)

    # Annual means
    annual_num = weighted.groupby(df.index.year).sum()

    annual_den = (
        df.notna()
        .mul(days, axis=0)
        .groupby(df.index.year)
        .sum()
    )

    annual = annual_num / annual_den

    # Seasonal means
    season = df.index.month.map({
        12: "DJF",
        1: "DJF",
        2: "DJF",
        3: "MAM",
        4: "MAM",
        5: "MAM",
        6: "JJA",
        7: "JJA",
        8: "JJA",
        9: "SON",
        10: "SON",
        11: "SON"
    })

    # Assign December to the following winter year
    season_year = (
        df.index.year + (df.index.month == 12)
    )

    seasonal_num = weighted.groupby(
        [season_year, season]
    ).sum()

    seasonal_den = (
        df.notna()
        .mul(days, axis=0)
        .groupby([season_year, season])
        .sum()
    )

    seasonal = seasonal_num / seasonal_den


    ################################ Prepare datasets
    monthly_ds = df.to_xarray().rename({
        "ERA5": "monthly_ERA5",
        "CERRA": "monthly_CERRA"
    })

    annual_ds = annual.rename_axis("year").to_xarray().rename({
        "ERA5": "annual_ERA5",
        "CERRA": "annual_CERRA"
    }).rename({"year": "annual_year"})

    seasonal_save = seasonal.copy()
    seasonal_save.index = seasonal_save.index.set_names(
        ["season_year", "season"]
    )

    seasonal_ds = seasonal_save.to_xarray().rename({
        "ERA5": "seasonal_ERA5",
        "CERRA": "seasonal_CERRA"
    })

    # Combine everything
    ds = xr.merge([
        monthly_ds,
        annual_ds,
        seasonal_ds
    ])

    # Add metadata
    ds.attrs["region"] = region["name"]
    ds.attrs["lon_min"] = region["lon_min"]
    ds.attrs["lon_max"] = region["lon_max"]
    ds.attrs["lat_min"] = region["lat_min"]
    ds.attrs["lat_max"] = region["lat_max"]
    ds.attrs["variable"] = process_variable
    ds.attrs["longname"] = varinfo["longname"]
    ds.attrs["units"] = varinfo["units"]

    # Save
    os.makedirs(DIR_OUT, exist_ok=True)

    outfile = os.path.join(
        DIR_OUT,
        f"ERA5_CERRA_{region['savename']}.nc"
    )

    ds.to_netcdf(outfile)

    print(f"Saved: {outfile}")


# Extract data for plotting

df = pd.DataFrame({
    "ERA5": ds["monthly_ERA5"].to_series(),
    "CERRA": ds["monthly_CERRA"].to_series()
})

annual = pd.DataFrame({
    "ERA5": ds["annual_ERA5"].to_series(),
    "CERRA": ds["annual_CERRA"].to_series()
})

seasonal = pd.DataFrame({
    "ERA5": ds["seasonal_ERA5"].to_series(),
    "CERRA": ds["seasonal_CERRA"].to_series()
})


# In[5]:


import matplotlib.pyplot as plt

fig, axes = plt.subplots(
    3, 2,
    figsize=(14, 12),
    sharex=False
)

axes = axes.flatten()

# Annual means
for dataset in ["ERA5", "CERRA"]:
    axes[0].plot(
        annual.index,
        annual[dataset],
        label=dataset
    )

axes[0].set_title("Annual mean")
axes[0].set_ylabel("Temperature (°C)")
axes[0].legend()
axes[0].grid()

# Seasonal means
seasons = ["DJF", "MAM", "JJA", "SON"]

for i, s in enumerate(seasons):

    ax = axes[i + 1]

    seasonal_data = seasonal.xs(s, level=1)

    for dataset in ["ERA5", "CERRA"]:
        ax.plot(
            seasonal_data.index,
            seasonal_data[dataset],
            label=dataset
        )

    ax.set_title(s)
    ax.set_ylabel(f"{varinfo['units']}")
    ax.grid()

    if i == 0:
        ax.legend()

# Remove unused subplot
fig.delaxes(axes[5])

fig.suptitle(
    f"{varinfo['longname']}, {region['name']}: ERA5 vs CERRA",
    fontsize=15
)

axes[0].set_ylabel(varinfo["units"])

plt.tight_layout()
fig.savefig(f"/home/smos/Figures/CERRA-ERA5_longterm/CERRA-ERA5_series_{region["savename"]}.png", dpi=200, format="png")


# In[6]:


# Annual difference
annual_diff = annual["ERA5"] - annual["CERRA"]

# Seasonal difference
seasonal_diff = (
    seasonal["ERA5"] - seasonal["CERRA"]
)


# In[7]:


fig, axes = plt.subplots(
    3, 2,
    figsize=(14, 12)
)

axes = axes.flatten()

# Annual differences
axes[0].plot(
    annual_diff.index,
    annual_diff,
    label="ERA5 - CERRA"
)

axes[0].axhline(0, color="black", linewidth=0.8)
axes[0].set_title("Annual mean")
axes[0].set_ylabel(f"Difference ({varinfo['units']})")
axes[0].grid()

# Seasonal differences
seasons = ["DJF", "MAM", "JJA", "SON"]

for i, s in enumerate(seasons):

    ax = axes[i + 1]

    data = seasonal_diff.xs(s, level=1)

    ax.plot(data.index, data, label="ERA5 - CERRA")

    ax.axhline(0, color="black", linewidth=0.8)

    ax.set_title(s)
    ax.set_ylabel(f"Difference ({varinfo['units']})")
    ax.grid()

for ax in axes[:5]:
    ax.set_ylim(-0.5, 0.5)
if region["name"] == "Iberian Peninsula" and process_variable == "T2M":
    for ax in axes[:5]:
        ax.set_ylim(-0.3, 1)


# Remove unused subplot
fig.delaxes(axes[5])

fig.suptitle(
    f"{varinfo['longname']}, {region['name']}: ERA5 vs CERRA",
    fontsize=15
)

plt.tight_layout()
fig.savefig(f"/home/smos/Figures/CERRA-ERA5_longterm/CERRA-ERA5_series_diff_{region["savename"]}.png", dpi=200, format="png")


# In[ ]:




