#!/usr/bin/env python3
"""
Demo script: Demonstrating thermal comfort chart functionality with detailed docstrings

This script demonstrates how to use the newly added detailed docstrings to understand
and use ModelTypeInfo, ModelDefaults, ChartConfig, and plot_t_rh_chart functions.
"""

import matplotlib.pyplot as plt
from pythermalcomfort.models import pmv_ppd_iso, set_tmp
from pmv_contours import (
    ChartConfig, 
    ModelType, 
    ModelDefaults, 
    ModelTypeInfo, 
    FillMode,
    plot_t_rh_chart
)

def demo_model_defaults():
    """Demonstrate ModelDefaults and ModelTypeInfo usage"""
    print("=== ModelDefaults and ModelTypeInfo Demo ===\n")
    
    # Get PMV model defaults
    pmv_defaults = ModelDefaults.get(ModelType.PMV)
    print(f"PMV default thresholds: {pmv_defaults.default_thresholds}")
    print(f"PMV default temperature range: {pmv_defaults.default_t_range}")
    print(f"PMV default humidity range: {pmv_defaults.default_rh_range}")
    print()
    
    # Get SET model defaults
    set_defaults = ModelDefaults.get(ModelType.SET)
    print(f"SET default thresholds: {set_defaults.default_thresholds}")
    print(f"SET default temperature range: {set_defaults.default_t_range}")
    print(f"SET default humidity range: {set_defaults.default_rh_range}")
    print()

def demo_chart_config_basic():
    """Demonstrate basic ChartConfig usage"""
    print("=== Basic ChartConfig Demo ===\n")
    
    # Simple configuration using defaults
    config = ChartConfig(
        model_func=pmv_ppd_iso,
        model_params={"met": 1.2, "clo": 0.5, "v": 0.1},
        model_type=ModelType.PMV
    )
    
    print("PMV configuration with defaults:")
    print(f"  Thresholds: {config.thresholds}")
    print(f"  Temperature range: {config.t_range}")
    print(f"  Humidity range: {config.rh_range}")
    print(f"  Figure size: {config.figsize}")
    print(f"  Fill mode: {config.fill_mode}")
    print()

def demo_chart_config_custom():
    """Demonstrate custom ChartConfig usage"""
    print("=== Custom ChartConfig Demo ===\n")
    
    # Custom configuration showing thresholds vs plotting ranges distinction
    config = ChartConfig(
        model_func=set_tmp,
        model_params={"met": 1.0, "clo": 0.3, "v": 0.2, "tr": 25.0},
        model_type=ModelType.SET,
        # Custom thresholds: define comfort zone boundaries
        thresholds=[22, 24, 26, 28],  # SET comfort levels
        # Custom plotting ranges: define chart display ranges
        t_range=(10, 35),             # Show wider temperature range
        rh_range=(20, 80),            # Show narrower humidity range
        # Visual styling
        figsize=(10, 8),              # Larger figure
        alpha=0.7,                    # More transparent
        palette=["lightblue", "green", "yellow", "orange", "red"]
    )
    
    print("Custom SET configuration:")
    print(f"  Thresholds (comfort zone boundaries): {config.thresholds}")
    print(f"  Temperature range (chart display range): {config.t_range}")
    print(f"  Humidity range (chart display range): {config.rh_range}")
    print(f"  Figure size: {config.figsize}")
    print(f"  Alpha: {config.alpha}")
    print(f"  Palette: {config.palette}")
    print()

def demo_plotting():
    """Demonstrate plotting functionality"""
    print("=== Plotting Demo ===\n")
    
    # Create PMV chart
    print("1. Creating PMV comfort chart...")
    pmv_config = ChartConfig(
        model_func=pmv_ppd_iso,
        model_params={"met": 1.2, "clo": 0.5, "v": 0.1},
        model_type=ModelType.PMV,
        thresholds=[-1.0, -0.5, 0.5, 1.0],  # Multiple comfort levels
        t_range=(15, 35),
        rh_range=(10, 90),
        figsize=(8, 6)
    )
    
    fig1, ax1 = plot_t_rh_chart(pmv_config)
    ax1.set_title("PMV Comfort Zones (Multiple Levels)")
    ax1.set_xlabel("Temperature [°C]")
    ax1.set_ylabel("Relative Humidity [%]")
    
    # Create SET chart
    print("2. Creating SET comfort chart...")
    set_config = ChartConfig(
        model_func=set_tmp,
        model_params={"met": 1.0, "clo": 0.3, "v": 0.2, "tr": 25.0},
        model_type=ModelType.SET,
        thresholds=[22, 24, 26, 28, 30],  # SET comfort levels
        t_range=(15, 35),
        rh_range=(30, 80),
        figsize=(8, 6),
        alpha=0.8
    )
    
    fig2, ax2 = plot_t_rh_chart(set_config)
    ax2.set_title("SET Comfort Zones")
    ax2.set_xlabel("Temperature [°C]")
    ax2.set_ylabel("Relative Humidity [%]")
    
    print("Charts created successfully!")
    print()
    
    return fig1, fig2

def main():
    """Main function: run all demonstrations"""
    print("Thermal Comfort Chart Docstring Demo")
    print("=" * 50)
    print()
    
    # Demonstrate components
    demo_model_defaults()
    demo_chart_config_basic()
    demo_chart_config_custom()
    
    # Create charts
    fig1, fig2 = demo_plotting()
    
    print("Demo completed!")
    print("\nTip: Check the generated charts to see the effects of different configurations")
    
    # Show charts
    plt.show()

if __name__ == "__main__":
    main()





