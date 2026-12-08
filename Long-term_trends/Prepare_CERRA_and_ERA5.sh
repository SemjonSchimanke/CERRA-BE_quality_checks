#!/bin/bash -e
#SBATCH --job-name=prep
#SBATCH --qos=nf
#SBATCH --time=0-1

echo "Preparing climate reference periods for ERA5..."
cd /ec/res4/scratch/smos/Long-term/ERA5
cdo -O mergetime \
    ERA5_monthly_19??-????.grb \
    ERA5_monthly_1961-1999.grb
cdo -O selyear,1961/1990 \
    ERA5_monthly_1961-1999.grb \
    ERA5_monthly_1961-1990.grb
cdo -O ymonmean \
    ERA5_monthly_1961-1990.grb \
    ERA5_monthly_1961-1990_ymommean.grb
cdo settaxis,1975-01-15,12:00:00,1mon \
    ERA5_monthly_1961-1990_ymommean.grb \
    ERA5_monthly_1961-1990_ymommean_taxis.grb
mv ERA5_monthly_1961-1990_ymommean_taxis.grb ERA5_monthly_1961-1990_ymommean.grb
rm -f ERA5_monthly_1961-1999.grb ERA5_monthly_1961-1990.grb

cdo -O mergetime \
    ERA5_monthly_1990-????.grb ERA5_monthly_20??-20??.grb \
    ERA5_monthly_1990-2025.grb
cdo -O selyear,1996/2025 \
    ERA5_monthly_1990-2025.grb \
    ERA5_monthly_1996-2025.grb
cdo -O ymonmean \
    ERA5_monthly_1996-2025.grb \
    ERA5_monthly_1996-2025_ymommean.grb
cdo settaxis,2015-01-15,12:00:00,1mon \
    ERA5_monthly_1996-2025_ymommean.grb \
    ERA5_monthly_1996-2025_ymommean_taxis.grb
mv ERA5_monthly_1996-2025_ymommean_taxis.grb ERA5_monthly_1996-2025_ymommean.grb
rm -f ERA5_monthly_1990-2025.grb ERA5_monthly_1996-2025.grb 


echo "Preparing climate reference periods for CERRA..."
cd /ec/res4/scratch/smos/Long-term/CERRA
cdo -O mergetime \
    CERRA_monthly_19??-????.grb \
    CERRA_monthly_1961-1999.grb
cdo -O selyear,1961/1990 \
    CERRA_monthly_1961-1999.grb \
    CERRA_monthly_1961-1990.grb
cdo -O ymonmean \
    CERRA_monthly_1961-1990.grb \
    CERRA_monthly_1961-1990_ymommean.grb
cdo settaxis,1975-01-15,12:00:00,1mon \
    CERRA_monthly_1961-1990_ymommean.grb \
    CERRA_monthly_1961-1990_ymommean_taxis.grb
mv CERRA_monthly_1961-1990_ymommean_taxis.grb CERRA_monthly_1961-1990_ymommean.grb
rm -f CERRA_monthly_1961-1999.grb CERRA_monthly_1961-1990.grb

cdo -O mergetime \
    CERRA_monthly_1990-????.grb CERRA_monthly_20??-20??.grb \
    CERRA_monthly_1990-2025.grb
cdo -O selyear,1996/2025 \
    CERRA_monthly_1990-2025.grb \
    CERRA_monthly_1996-2025.grb
cdo -O ymonmean \
    CERRA_monthly_1996-2025.grb \
    CERRA_monthly_1996-2025_ymommean.grb
cdo settaxis,2015-01-15,12:00:00,1mon \
    CERRA_monthly_1996-2025_ymommean.grb \
    CERRA_monthly_1996-2025_ymommean_taxis.grb
mv CERRA_monthly_1996-2025_ymommean_taxis.grb CERRA_monthly_1996-2025_ymommean.grb
rm -f CERRA_monthly_1990-2025.grb CERRA_monthly_1996-2025.grb 


echo "All data prepared."



