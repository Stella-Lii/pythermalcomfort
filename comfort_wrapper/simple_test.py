"""
Simple test script for comfort wrapper
Demonstrates different parameter configurations for both band and scatter plots
"""
import os
import sys

# Ensure parent directory is on sys.path so that 'comfort_wrapper' package is importable
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(CURRENT_DIR)
if PARENT_DIR not in sys.path:
    sys.path.insert(0, PARENT_DIR)

from comfort_wrapper import generate_chart
import matplotlib.pyplot as plt

# 1. Default risk band chart (using default fixed parameters)
fig1 = generate_chart()
plt.show()

# 2. Custom threshold risk band chart (using different fixed parameters)
custom_axes = {"x": "tdb", "y": "rh", "range": {"tdb": (10, 40), "rh": (15, 95)}}
custom_thresholds = [18, 21, 24, 27, 31]

fig2 = generate_chart(
    mode="band",
    thresholds=custom_thresholds,
    axes=custom_axes,
    fixed_params={  # Different fixed parameters
        "met": 1.5,    # Metabolic rate: 1.5 met (vs default 1.2)
        "clo": 0.8,    # Clothing insulation: 0.8 clo (vs default 0.5)
        "v": 0.1       # Air speed: 0.1 m/s (vs default 0.15)
    }
)
plt.show()

# 3. Basic scatter plot (default parameters)
fig3 = generate_chart(mode="scatter")
fig3.show()

# 4. Custom parameter scatter plot (significantly different parameters)
fig4 = generate_chart(
    mode="scatter",
    axes=custom_axes,
    thresholds=custom_thresholds,
    n_points=500,
    fixed_params={  # Different fixed parameters
        "met": 1.5,    # Metabolic rate: 1.5 met (vs default 1.2)
        "clo": 1,      # Clothing insulation: 1.0 clo (vs default 0.5)
        "v": 0.2       # Air speed: 0.2 m/s (vs default 0.15)
    }
)
fig4.show()
