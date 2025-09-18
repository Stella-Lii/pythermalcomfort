"""
Simple test script for the simplified comfort wrapper
Direct calls to plot_t_rh_chart with different parameters
"""

import matplotlib.pyplot as plt
from comfort_wrapper import plot_t_rh_chart
from pythermalcomfort.models import set_tmp

# Test 1: Default SET bands chart
fig1 = plot_t_rh_chart(set_tmp)
plt.show()

# Test 2: Custom temperature and humidity ranges
fig2 = plot_t_rh_chart(
    set_tmp,
    t_range=(20, 35),
    rh_range=(30, 80),
    resolution=(150, 150)
)
plt.show()

# Test 3: Custom thresholds and labels
fig3 = plot_t_rh_chart(
    set_tmp,
    thresholds=[20, 23, 26, 29, 32],
    threshold_labels=["Very Cold", "Cold", "Cool", "Warm", "Hot", "Very Hot"]
)
plt.show()

# Test 4: Custom model parameters - direct parameter passing, no dictionary needed
fig4 = plot_t_rh_chart(
    set_tmp,
    clo=0.8,
    met=1.5,
    v=0.2
)
plt.show()