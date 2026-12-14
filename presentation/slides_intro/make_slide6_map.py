"""Slide 6: positions of the 75,184 BGC-Argo profiles used in the fits (one dot per profile)."""
import matplotlib
matplotlib.use("Agg")
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.pyplot as plt
import pandas as pd

prof = pd.read_csv("presentation/fits/profiles_used.csv")
fig = plt.figure(figsize=(9, 4.8))
ax = plt.axes(projection=ccrs.Robinson(central_longitude=105))
ax.set_global()
ax.add_feature(cfeature.LAND, facecolor="#D9DCE0", edgecolor="none")
ax.scatter(prof["lon"], prof["lat"], s=0.6, color="#2E5F9E", alpha=0.6, lw=0, transform=ccrs.PlateCarree())
ax.spines["geo"].set_edgecolor("#9AA3AE")
fig.tight_layout()
fig.savefig("presentation/slides_intro/fig_slide6_map.png", dpi=220, facecolor="white")
print("saved")
