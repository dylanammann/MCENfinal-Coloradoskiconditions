import numpy as np
import matplotlib.pyplot as plt

WATER_DENSITY = 1000  # kg/m³

def swe(depth, snow_density):
    return depth * (snow_density / WATER_DENSITY)

depth = np.linspace(0, 60, 200)  # snow depth in inches, 0 → 60

snow_types = {
    "Fresh powder": 100,
    "Settled snow": 250,
    "Packed/old snow": 400,
}

fig, ax = plt.subplots(figsize=(8, 5))

for label, density in snow_types.items():
    ax.plot(depth, swe(depth, density), linewidth=2,
            label=f"{label} ({density} kg/m³)")

ax.set_xlabel("Snow depth (in)")
ax.set_ylabel("Snow water equivalent (in)")
ax.set_title("SWE as Snow Depth Increases")
ax.grid(alpha=0.3)
ax.legend()
plt.tight_layout()
plt.show()
