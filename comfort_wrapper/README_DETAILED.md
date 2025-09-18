# Comfort Wrapper Detailed Documentation

## 📁 File Structure Overview

```
comfort_wrapper/
├── __init__.py              # Package initialization file
├── base_renderer.py         # Renderer base class definition
├── computation_registry.py  # Computation function registry
├── core_engine.py          # Core computation engine
├── infrastructure.py       # Infrastructure layer (styling, caching, threshold management)
├── main_wrapper.py         # Main wrapper (unified entry point)
├── renderers.py            # Concrete renderer implementations
└── simple_test.py          # Test example file
```

---

## 🔍 Detailed Description of Each File

### 1. `__init__.py` - Package Initialization File
**Purpose**: Defines the public interface of the package, controls what users can import

**Content**:
- Import core functionality
- Define `__all__` list, specifying the public API

**Public API**:
```python
__all__ = [
    'generate_chart',           # Unified entry function
    'generate_set_bands',       # SET risk band chart convenience function
    'generate_set_scatter',     # SET scatter plot convenience function
    'analyze_comfort',          # Comprehensive analysis function
    'get_available_options'     # Get available options function
]
```

---

### 2. `base_renderer.py` - Renderer Base Class Definition
**Purpose**: Defines the interface that all renderers must implement

**Class**: `ComfortRenderer` (Abstract Base Class)

**Methods**:
- `render(data, axes, fixed_params, **kwargs)` - Render chart (abstract method)
- `get_supported_functions()` - Get list of supported thermal comfort functions
- `get_required_axes()` - Get required coordinate axis configuration
- `get_renderer_name()` - Get renderer name

**Class**: `RendererRegistry` (Renderer Registry)

**Methods**:
- `register(renderer)` - Register renderer
- `get_renderer(name)` - Get renderer by name
- `list_renderers()` - List all registered renderers

---

### 3. `computation_registry.py` - Computation Function Registry
**Purpose**: Manages all thermal comfort computation functions

**Class**: `ComputationRegistry`

**Methods**:
- `compute_set(tdb, rh, **fixed_params)` - Compute SET values
- `get_available_functions()` - Get list of available computation functions
- `get_default_thresholds(func_name)` - Get default thresholds for a function

**Currently Supported Computation Functions**:
- `compute_set`: Standard Effective Temperature

**Future Model Integration**:
- `pmv_ppd_iso`: PMV-PPD (ISO 7730)
- `utci`: Universal Thermal Climate Index
- `wbgt`: Wet Bulb Globe Temperature
- `adaptive_ashrae`: Adaptive Comfort (ASHRAE 55)

---

### 4. `core_engine.py` - Core Computation Engine
**Purpose**: Coordinates grid generation, thermal comfort value computation, and caching

**Class**: `ComfortComputationEngine`

**Methods**:
- `compute_comfort_grid(func_name, axes_config, resolution, fixed_params)` - Compute thermal comfort grid
- `validate_axes_config(axes)` - Validate coordinate axis configuration

**Workflow**:
1. Generate grid based on coordinate axis configuration
2. Call corresponding thermal comfort function to compute values for each grid point
3. Manage computation result caching

---

### 5. `infrastructure.py` - Infrastructure Layer
**Purpose**: Provides infrastructure services such as style management, caching, threshold mapping, etc.

**Class**: `GridGenerator`
- `generate_grid(axes_config, resolution)` - Generate computation grid

**Class**: `StyleManager`
- `get_theme(theme_name)` - Get style theme
- `get_colors(theme_name, function_name)` - Get color configuration
- `get_background_color(theme_name)` - Get background color
- `get_grid_color(theme_name)` - Get grid line color

**Class**: `CacheManager`
- `get(key)` - Get cached value
- `put(key, value)` - Store cached value
- `clear()` - Clear cache

**Class**: `ThresholdMapper`
- `get_default_thresholds(func_name)` - Get default thresholds
- `get_default_labels(func_name)` - Get default labels
- `validate_thresholds(thresholds)` - Validate thresholds
- `get_band_count(thresholds)` - Get number of bands

---

### 6. `main_wrapper.py` - Main Wrapper
**Purpose**: Provides unified API entry point and convenience functions

**Core Function**: `generate_chart()`
- **Parameters**:
  - `mode`: Chart type ("band" or "scatter")
  - `func`: Thermal comfort function ("compute_set")
  - `axes`: Coordinate axis configuration
  - `fixed_params`: Fixed parameters
  - `thresholds`: Threshold list
  - `resolution`: Grid resolution
  - `theme`: Style theme

**Convenience Functions**:
- `generate_set_bands(**kwargs)` - Generate SET risk band chart
- `generate_set_scatter(**kwargs)` - Generate SET scatter plot

**Other Functions**:
- `analyze_comfort()` - Comprehensive analysis
- `get_available_options()` - Get available options

---

### 7. `renderers.py` - Concrete Renderer Implementations
**Purpose**: Implements specific chart rendering logic

**Class**: `TdbRhBandRenderer` (Risk Band Chart Renderer)
- **Method**: `render()` - Render risk band chart
- **Output**: Matplotlib chart object
- **Features**: Uses contourf for filled contours, contour for boundary lines

**Class**: `ScatterRenderer` (Scatter Plot Renderer)
- **Method**: `render()` - Render scatter plot
- **Output**: Plotly chart object
- **Features**: Supports interactive display, hover information, color mapping

---

## ⚙️ Default Settings for Thresholds and Parameters

### Default Thresholds Location
**File**: `ThresholdMapper` class in `infrastructure.py`

```python
_default_thresholds = {
    'compute_set': [22, 24, 26, 28, 30]
}
```

### Default Labels Location
**File**: `ThresholdMapper` class in `infrastructure.py`

```python
_default_labels = {
    'compute_set': ["Cold", "Cool", "Comfort", "Warm", "Hot", "Very Hot"]
}
```

### Default Colors Location
**File**: `StyleManager` class in `infrastructure.py`

```python
'colors': {
    'set': ["#08519c", "#3182bd", "#74c476", "#feb24c", "#fd8d3c", "#d7301f"]
}
```

### Default Coordinate Axis Range Location
**File**: `generate_chart()` function in `main_wrapper.py`

```python
if axes is None:
    axes = {
        "x": "tdb",
        "y": "rh",
        "range": {"tdb": (15, 40), "rh": (20, 90)}
    }
```

---

## 📊 Default Values for All Parameters

### 1. Coordinate Axis Configuration (axes)
```python
{
    "x": "tdb",                    # X-axis variable: Dry Bulb Temperature
    "y": "rh",                     # Y-axis variable: Relative Humidity
    "range": {
        "tdb": (15, 40),          # Temperature range: 15°C to 40°C
        "rh": (20, 90)            # Humidity range: 20% to 90%
    }
}
```

### 2. Threshold Configuration (thresholds)
```python
[22, 24, 26, 28, 30]            # 5 thresholds, forming 6 intervals
```

### 3. Label Configuration (labels)
```python
["Cold", "Cool", "Comfort", "Warm", "Hot", "Very Hot"]
# Corresponding intervals:
# < 22°C: Cold
# 22-24°C: Cool
# 24-26°C: Comfort
# 26-28°C: Warm
# 28-30°C: Hot
# > 30°C: Very Hot
```

### 4. Color Configuration (colors)
```python
["#08519c", "#3182bd", "#74c476", "#feb24c", "#fd8d3c", "#d7301f"]
# Dark blue → Light blue → Green → Light orange → Orange → Red
```

### 5. Fixed Parameters (fixed_params)
```python
{
    "met": 1.2,                   # Metabolic rate: 1.2 met
    "clo": 0.5,                   # Clothing insulation: 0.5 clo
    "tr": 25.0,                   # Radiant temperature: 25.0°C
    "v": 0.15,                    # Air speed: 0.15 m/s
    "wme": 0.0,                   # External mechanical work: 0.0 W/m²
    "body_surface_area": 1.8258,  # Body surface area: 1.8258 m²
    "p_atm": 101325.0,            # Atmospheric pressure: 101325.0 Pa
    "position": "standing"         # Position: Standing
}
```

### 6. Grid Resolution (resolution)
```python
(100, 100)                       # 100×100 grid points
```

### 7. Style Theme (theme)
```python
"default"                         # Default theme
```

---

## 📖 User Manual

### 🚀 Quick Start

#### 1. Basic Import
```python
from comfort_wrapper import generate_chart
```

#### 2. Generate Default SET Risk Band Chart
```python
# Simplest way
fig = generate_chart()
plt.show()

# Or explicitly specify
fig = generate_chart(mode="band")
plt.show()
```

#### 3. Generate Default SET Scatter Plot
```python
fig = generate_chart(mode="scatter")
fig.show()  # Display in browser
```

### 🎯 Custom Parameters

#### 1. Custom Thresholds and Ranges
```python
fig = generate_chart(
    mode="band",
    thresholds=[18, 23, 26, 29, 32],  # Custom thresholds
    axes={
        "x": "tdb", 
        "y": "rh", 
        "range": {
            "tdb": (10, 40),    # Temperature range: 10-40°C
            "rh": (15, 95)      # Humidity range: 15-95%
        }
    }
)
plt.show()
```

#### 2. Custom Fixed Parameters
```python
fig = generate_chart(
    mode="band",
    fixed_params={
        "met": 1.5,    # Metabolic rate: 1.5 met
        "clo": 0.7,    # Clothing insulation: 0.7 clo
        "v": 0.2       # Air speed: 0.2 m/s
    }
)
plt.show()
```

#### 3. Custom Grid Resolution
```python
fig = generate_chart(
    mode="band",
    resolution=(200, 200)  # 200×200 grid, more detailed
)
plt.show()
```

### 🎨 Style Customization

#### 1. Use Different Themes
```python
fig = generate_chart(
    mode="band",
    theme="professional"  # Professional theme
)
plt.show()
```

#### 2. Custom Colors and Labels
```python
fig = generate_chart(
    mode="band",
    thresholds=[20, 25, 30],
    colors=["#ff0000", "#00ff00", "#0000ff", "#ffff00"],  # Red, Green, Blue, Yellow
    labels=["Cold", "Cool", "Warm", "Hot"]  # Custom labels
)
plt.show()
```

### 📊 Scatter Plot Customization

#### 1. Custom Scatter Data
```python
import numpy as np

# Generate custom data
custom_data = {
    'tdb': np.random.uniform(15, 35, 100),
    'rh': np.random.uniform(30, 80, 100),
    'set': np.random.uniform(20, 30, 100)
}

fig = generate_chart(
    mode="scatter",
    scatter_data=custom_data
)
fig.show()
```

#### 2. Adjust Scatter Plot Parameters
```python
fig = generate_chart(
    mode="scatter",
    # Data generation parameters
    n_points=500,           # Number of points to generate
    
    # Marker appearance parameters
    marker_size=8,          # Marker size (default: 6)
    marker_opacity=0.9,     # Marker opacity 0-1 (default: 0.8)
    
    # Chart dimensions
    width=800,              # Chart width in pixels (default: 1000)
    height=600,             # Chart height in pixels (default: 700)
    
    # Custom data (optional)
    scatter_data=custom_data,  # Use your own data instead of generated data
    
    # Fixed parameters for SET calculation
    fixed_params={
        "met": 1.5,         # Metabolic rate
        "clo": 0.7,         # Clothing insulation
        "v": 0.2            # Air speed
    }
)
fig.show()
```

#### 3. Advanced Scatter Plot Customization
```python
# Custom data with specific ranges
custom_data = {
    'tdb': np.random.uniform(10, 45, 200),    # Custom temperature range
    'rh': np.random.uniform(15, 95, 200),     # Custom humidity range
    'set': np.random.uniform(18, 35, 200)     # Custom SET values
}

fig = generate_chart(
    mode="scatter",
    scatter_data=custom_data,      # Use custom data
    n_points=200,                  # Override n_points when using custom data
    marker_size=10,                # Larger markers
    marker_opacity=0.95,           # More opaque
    width=1200,                    # Wider chart
    height=800,                    # Taller chart
    fixed_params={
        "met": 1.8,               # High activity level
        "clo": 1.0,               # Heavy clothing
        "v": 0.05                 # Low air speed
    }
)
fig.show()
```

### 📋 Complete Scatter Plot Parameter Reference

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| **Data Generation** |
| `n_points` | int | 1000 | Number of random points to generate |
| `scatter_data` | dict | None | Custom data dictionary with 'tdb', 'rh', 'set' keys |
| **Marker Appearance** |
| `marker_size` | int | 6 | Size of scatter plot markers |
| `marker_opacity` | float | 0.8 | Opacity of markers (0.0 to 1.0) |
| **Chart Dimensions** |
| `width` | int | 1000 | Chart width in pixels |
| `height` | int | 700 | Chart height in pixels |
| **SET Calculation** |
| `fixed_params` | dict | Default values | Parameters for SET calculation (met, clo, v, etc.) |
| **Styling** |
| `title` | str | Auto-generated | Custom chart title |
| `color_continuous_scale` | str | 'plasma' | Color scale for SET values |

### 🎨 Additional Styling Options
```python
# You can also customize these aspects through the renderer:
# - Grid appearance (color, width, visibility)
# - Background colors (plot and paper)
# - Colorbar properties (thickness, length, position)
# - Hover template format
# - Axis labels and formatting
```

### 🔧 Advanced Usage

#### 1. Comprehensive Analysis
```python
from comfort_wrapper import analyze_comfort

results = analyze_comfort(
    func="compute_set",
    axes={"x": "tdb", "y": "rh", "range": {"tdb": (15, 40), "rh": (20, 90)}},
    output_types=["band", "scatter"],
    save_results=True
)
```

#### 2. Get Available Options
```python
from comfort_wrapper import get_available_options

options = get_available_options()
print("Available modes:", options['modes'])
print("Available functions:", options['functions'])
print("Default thresholds:", options['default_thresholds'])
```

### 📁 Output Files

#### 1. Save Charts
```python
fig = generate_chart(mode="band")
fig.savefig("set_comfort_bands.png", dpi=300, bbox_inches='tight')
plt.close(fig)
```

#### 2. Save Scatter Plots
```python
fig = generate_chart(mode="scatter")
fig.write_html("set_comfort_scatter.html")  # Save as HTML file
```

### ⚠️ Important Notes

1. **Scatter Plots**: Use Plotly library, display in browser
2. **Risk Band Charts**: Use Matplotlib, display in local window
3. **Threshold Count**: Number of thresholds + 1 = Number of intervals
4. **Color Count**: Must match the number of intervals
5. **Label Count**: Must match the number of intervals

### 🐛 Common Issues

#### Q: Why are colors not displaying completely?
A: Check if the color array length equals `len(thresholds) + 1`

#### Q: Scatter plot not displaying?
A: Ensure Plotly library is installed: `pip install plotly`

#### Q: Threshold validation failed?
A: Ensure thresholds are strictly increasing, e.g., `[20, 23, 26, 29, 32]`

---

## 🚀 Model Integration Guide

### Current Status
Currently, Comfort Wrapper only supports the **SET (Standard Effective Temperature)** model.

### Available Models in pythermalcomfort
The pythermalcomfort library provides many thermal comfort models that can be integrated:

#### **Popular Models for Integration**
1. **PMV-PPD (ISO 7730)**: Predicted Mean Vote and Predicted Percentage of Dissatisfied
2. **UTCI**: Universal Thermal Climate Index
3. **WBGT**: Wet Bulb Globe Temperature
4. **Adaptive Comfort (ASHRAE 55)**: Adaptive thermal comfort models

#### **Integration Steps**

##### **Step 1: Add Model to ComputationRegistry**
```python
# In computation_registry.py
from pythermalcomfort.models import pmv_ppd_iso, utci, wbgt

class ComputationRegistry:
    @staticmethod
    def compute_pmv(tdb: Union[float, np.ndarray], 
                   rh: Union[float, np.ndarray], 
                   **fixed_params) -> Union[float, np.ndarray]:
        """Compute PMV values"""
        # Implementation similar to compute_set
        pass
    
    @staticmethod
    def compute_utci(tdb: Union[float, np.ndarray], 
                    rh: Union[float, np.ndarray], 
                    **fixed_params) -> Union[float, np.ndarray]:
        """Compute UTCI values"""
        # Implementation for UTCI
        pass
```

##### **Step 2: Define Model-Specific Parameters**
```python
# In infrastructure.py
class ThresholdMapper:
    _default_thresholds = {
        'compute_set': [22, 24, 26, 28, 30],
        'compute_pmv': [-2, -1, 0, 1, 2],      # PMV scale: -3 to +3
        'compute_utci': [9, 26, 32, 38, 46],   # UTCI scale
        'compute_wbgt': [25, 28, 31, 34, 37]   # WBGT scale
    }
    
    _default_labels = {
        'compute_set': ["Cold", "Cool", "Comfort", "Warm", "Hot", "Very Hot"],
        'compute_pmv': ["Cold", "Cool", "Neutral", "Warm", "Hot", "Very Hot"],
        'compute_utci': ["Cold", "Cool", "Comfort", "Warm", "Hot", "Very Hot"],
        'compute_wbgt': ["Safe", "Caution", "Extreme Caution", "Danger", "Extreme Danger"]
    }
```

##### **Step 3: Add Model-Specific Colors**
```python
# In infrastructure.py
class StyleManager:
    _themes = {
        'default': {
            'colors': {
                'set': ["#08519c", "#3182bd", "#74c476", "#feb24c", "#fd8d3c", "#d7301f"],
                'pmv': ["#313695", "#4575b4", "#74add1", "#f46d43", "#d73027", "#a50026"],
                'utci': ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"],
                'wbgt': ["#006837", "#31a354", "#addd8e", "#feb24c", "#f03b20", "#bd0026"]
            }
        }
    }
```

##### **Step 4: Update Renderer Support**
```python
# In renderers.py
class TdbRhBandRenderer(ComfortRenderer):
    def get_supported_functions(self) -> list:
        return ['compute_set', 'compute_pmv', 'compute_utci', 'compute_wbgt']

class ScatterRenderer(ComfortRenderer):
    def get_supported_functions(self) -> list:
        return ['compute_set', 'compute_pmv', 'compute_utci', 'compute_wbgt']
```

##### **Step 5: Add Convenience Functions**
```python
# In main_wrapper.py
def generate_pmv_bands(**kwargs):
    """Generate PMV risk band chart"""
    return generate_chart(mode="band", func="compute_pmv", **kwargs)

def generate_utci_bands(**kwargs):
    """Generate UTCI risk band chart"""
    return generate_chart(mode="band", func="compute_utci", **kwargs)

def generate_wbgt_bands(**kwargs):
    """Generate WBGT risk band chart"""
    return generate_chart(mode="band", func="compute_wbgt", **kwargs)
```

### **Model-Specific Considerations**

#### **PMV-PPD Model**
- **Input Variables**: tdb, rh, tr, v, met, clo
- **Output Range**: -3 to +3 (PMV scale)
- **Thresholds**: [-2, -1, 0, 1, 2] (5 thresholds, 6 intervals)
- **Labels**: ["Cold", "Cool", "Neutral", "Warm", "Hot", "Very Hot"]

#### **UTCI Model**
- **Input Variables**: tdb, rh, tr, v
- **Output Range**: -40°C to +40°C
- **Thresholds**: [9, 26, 32, 38, 46] (5 thresholds, 6 intervals)
- **Labels**: ["Cold", "Cool", "Comfort", "Warm", "Hot", "Very Hot"]

#### **WBGT Model**
- **Input Variables**: tdb, rh, tr, v
- **Output Range**: 20°C to 50°C
- **Thresholds**: [25, 28, 31, 34, 37] (5 thresholds, 6 intervals)
- **Labels**: ["Safe", "Caution", "Extreme Caution", "Danger", "Extreme Danger"]

### **Performance Optimization Tips**

#### **1. Grid Resolution**
- **Low Resolution (50×50)**: Fast computation, suitable for quick previews
- **Medium Resolution (100×100)**: Balanced performance and quality (default)
- **High Resolution (200×200)**: High quality, slower computation

#### **2. Caching Strategy**
- Use consistent parameter combinations to leverage caching
- Clear cache when memory usage is high: `cache_manager.clear()`

#### **3. Batch Processing**
```python
# Process multiple configurations efficiently
configs = [
    {"met": 1.0, "clo": 0.5},
    {"met": 1.2, "clo": 0.5},
    {"met": 1.5, "clo": 0.7}
]

results = []
for config in configs:
    fig = generate_chart(fixed_params=config)
    results.append(fig)
```

---

## 📚 Summary

Comfort Wrapper is a modular thermal comfort analysis tool that provides:

1. **Unified Entry**: `generate_chart()` function handles all chart types
2. **Convenience Functions**: `generate_set_bands()`, `generate_set_scatter()`, etc.
3. **Flexible Configuration**: Supports custom thresholds, ranges, parameters, styles
4. **Multiple Outputs**: Supports risk band charts and scatter plots
5. **Caching Mechanism**: Improves repeated computation efficiency
6. **Theme System**: Supports multiple visual styles
7. **Extensible Architecture**: Easy to integrate new thermal comfort models

### **Future Roadmap**
- **Phase 1**: Complete SET model implementation ✅
- **Phase 2**: Integrate PMV-PPD model
- **Phase 3**: Integrate UTCI model
- **Phase 4**: Integrate WBGT and adaptive comfort models
- **Phase 5**: Add 3D visualization capabilities
- **Phase 6**: Implement real-time data streaming

With this tool, users can easily generate professional thermal comfort analysis charts to meet different research and application needs. The modular architecture makes it easy to extend functionality and integrate new models as they become available.
