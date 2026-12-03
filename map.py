# ===== Colorado Snow Conditions + I-70 Traffic Heatmap (standalone cell) =====
# !pip install folium   # uncomment if folium isn't installed

import datetime
import numpy as np
import pandas as pd
import folium
from folium.plugins import HeatMap

# ---------- 1. Get live SNOTEL data (with station coordinates) ----------
url = (
    "https://wcc.sc.egov.usda.gov/reportGenerator/view_csv/customMultipleStationReport/"
    "daily/start_of_period/state=%22CO%22%20AND%20network=%22SNTL%22%20AND%20"
    "outServiceDate=%222100-01-01%22%7Cname/0,0/"
    "name,stationId,latitude,longitude,elevation,WTEQ::value,SNWD::value,SNWD::delta"
)
snow = pd.read_csv(url, comment="#")
snow.columns = ["name", "id", "lat", "lon", "elev_ft", "swe_in", "depth_in", "new_snow_in"]
for c in ["lat", "lon", "swe_in", "depth_in", "new_snow_in"]:
    snow[c] = pd.to_numeric(snow[c], errors="coerce")

# ---------- 2. Snow quality score (same weights as cell 3) ----------
ok = (snow["swe_in"] >= 0.5) & (snow["depth_in"] >= 2)
snow["SLR"] = np.where(ok, snow["depth_in"] / snow["swe_in"], np.nan)

slr_score   = (snow["SLR"] / 20 * 100).clip(0, 100).fillna(0)  # too little snow -> 0
depth_score = (snow["depth_in"] / 40 * 100).clip(0, 100)
fresh_score = (snow["new_snow_in"].clip(lower=0) / 12 * 100).clip(0, 100)
snow["score"] = 0.40 * slr_score + 0.30 * depth_score + 0.30 * fresh_score
snow = snow.dropna(subset=["lat", "lon", "score"])

# ---------- 3. Base map ----------
m = folium.Map(location=[39.0, -106.3], zoom_start=7, tiles=None)
folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Tiles &copy; Esri", name="Satellite", show=True
).add_to(m)

# ---------- 4. Snow conditions heatmap ----------
HeatMap(
    list(zip(snow["lat"], snow["lon"], snow["score"] / 100)),
    name="Snow conditions",
    radius=35, blur=25, min_opacity=0.3, max_zoom=9,
    gradient={0.2: "#c6dbef", 0.45: "#6baed6", 0.7: "#08306b"}
).add_to(m)

# Clickable station dots with the details
stations = folium.FeatureGroup(name="SNOTEL stations").add_to(m)
for _, r in snow.iterrows():
    folium.CircleMarker(
        [r["lat"], r["lon"]], radius=4, color="#08306b", fill=True, fill_opacity=0.8,
        tooltip=f"{r['name']}: score {r['score']:.0f}",
        popup=(f"<b>{r['name']}</b><br>Depth: {r['depth_in']:.0f} in<br>"
               f"SWE: {r['swe_in']} in<br>New snow: {r['new_snow_in']:.1f} in<br>"
               f"Score: {r['score']:.0f}/100"),
    ).add_to(stations)

# ---------- 5. I-70 traffic heatmap (SIMULATED) ----
# base = typical congestion (0-1). Heavier on weekends and after fresh snow.
i70 = [
    ("Denver / C-470",    39.700, -105.200, 0.6),
    ("Floyd Hill",        39.722, -105.430, 0.8),
    ("Idaho Springs",     39.742, -105.513, 0.9),
    ("Georgetown",        39.706, -105.697, 0.6),
    ("Eisenhower Tunnel", 39.679, -105.927, 0.9),
    ("Silverthorne",      39.630, -106.070, 0.7),
    ("Vail Pass",         39.531, -106.217, 0.6),
    ("Vail",              39.640, -106.374, 0.5),
 ]
weekend = datetime.date.today().weekday() >= 5
snow_factor = min(snow["new_snow_in"].clip(lower=0).mean() / 6, 1)  # 6"+ avg new snow = max

traffic = folium.FeatureGroup(name="I-70 traffic (simulated)").add_to(m)
traffic_pts = []
for place, lat, lon, base in i70:
    level = min(base * (1.3 if weekend else 0.8) + 0.2 * snow_factor, 1.0)
    traffic_pts.append([lat, lon, level])
    folium.Marker(
        [lat, lon], tooltip=f"{place}: traffic {level:.0%}",
        icon=folium.Icon(color="red" if level > 0.75 else "green",
                         icon="car", prefix="fa"),
    ).add_to(traffic)

HeatMap(traffic_pts, radius=25, blur=15, min_opacity=0.3,
        gradient={0.3: "yellow", 0.6: "orange", 1.0: "red"}).add_to(traffic)

# ---------- 6. Legend + layer toggle ----------
legend = f"""
<div style="position: fixed; bottom: 30px; left: 30px; z-index: 9999; background: white;
 padding: 10px 12px; border: 1px solid #888; border-radius: 6px; line-height: 1.6;">
<b>Snow conditions</b><br>
<span style="background:linear-gradient(to right,#c6dbef,#6baed6,#08306b);
 display:inline-block;width:120px;height:10px;"></span><br>
<span style="font-size:11px">Poor &nbsp;&rarr;&nbsp; Excellent</span><br>
<b>I-70 traffic</b> <span style="font-size:11px">(simulated)</span><br>
<span style="background:linear-gradient(to right,yellow,orange,red);
 display:inline-block;width:120px;height:10px;"></span><br>
<span style="font-size:11px">Light &nbsp;&rarr;&nbsp; Heavy</span><br>
<span style="font-size:11px;color:#555">{'Weekend' if weekend else 'Weekday'} &middot;
 Data: USDA SNOTEL, {datetime.date.today()}</span>
</div>"""
m.get_root().html.add_child(folium.Element(legend))
folium.LayerControl(collapsed=False).add_to(m)   # keep last

m.save("colorado_snow_traffic_heatmap.html")
print(f"{len(snow)} stations mapped | weekend={weekend} | avg new={snow['new_snow_in'].clip(lower=0).mean():.1f} in")
m
