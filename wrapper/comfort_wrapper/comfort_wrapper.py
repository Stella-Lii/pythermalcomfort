"""
Comfort Wrapper - Simplified thermal comfort analysis
All-in-one file with simplified API for plotting comfort charts
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from typing import Dict, Any, Optional, Union, List, Tuple, Literal, Callable
from pythermalcomfort.models import set_tmp

# Type aliases
ModelFunc = Callable[..., Any]


def plot_t_rh_chart(
    model_func: ModelFunc,
    mode: Literal["band", "contour"] = "band",
    t_range: Tuple[float, float] = (15, 40),
    rh_range: Tuple[float, float] = (20, 90),
    resolution: Tuple[int, int] = (100, 100),
    thresholds: Optional[List[float]] = None,
    threshold_labels: Optional[List[str]] = None,
    palette: Optional[Union[str, List[str]]] = None,
    facecolor: str = "#f0f8ff",
    show_legend: bool = True,
    figsize: Tuple[int, int] = (12, 7),
    **kwargs
) -> plt.Figure:
    """
    Plot thermal comfort charts with simplified API
    
    Parameters
    ----------
    model_func : ModelFunc
        Comfort model function (e.g., set_tmp, pmv_ppd_iso, utci, etc.)
    mode : str
        Chart mode: "band" (filled contours) or "contour" (line contours)
    t_range : Tuple[float, float]
        Temperature range [°C] (default: (15, 40))
    rh_range : Tuple[float, float]
        Relative humidity range [%] (default: (20, 90))
    resolution : Tuple[int, int]
        Grid resolution (default: (100, 100))
    thresholds : List[float], optional
        Custom threshold values
    threshold_labels : List[str], optional
        Custom labels for thresholds
    palette : Union[str, List[str]], optional
        Color palette or custom colors
    facecolor : str
        Background color (default: "#f0f8ff")
    show_legend : bool
        Whether to show legend (default: True)
    figsize : Tuple[int, int]
        Figure size (default: (12, 7))
    **kwargs
        Direct comfort model parameters (e.g., clo, met, v, tr, etc.)
        
    Returns
    -------
    plt.Figure
        Matplotlib figure object
    """
    
    # Create grid
    X, Y = _create_comfort_grid(t_range, rh_range, resolution)
    
    # Compute comfort values
    Z = _compute_comfort_values(X, Y, model_func, **kwargs)
    Zm = np.ma.masked_invalid(Z)
    
    # Get threshold and color configuration
    thresholds, threshold_labels, colors = _get_threshold_config(
        thresholds, threshold_labels, palette, Z
    )
    
    # Create color levels
    levels = _create_color_levels(thresholds, Z)
    
    # Create figure and axes
    fig, ax = plt.subplots(figsize=figsize)
    
    # Apply color scheme
    _apply_color_scheme(ax, X, Y, Zm, levels, colors, mode, thresholds)
    
    # Setup axes and labels
    _setup_axes_and_labels(ax, t_range, rh_range, mode)
    
    # Create legend
    if show_legend:
        _create_comfort_legend(ax, colors, threshold_labels)
    
    # Setup grid and style
    _setup_grid_and_style(ax, facecolor)
    
    # Finalize layout
    _finalize_layout(fig, ax)
    
    return fig


# ----------------------- Grid and Computation Module -----------------------

def _create_comfort_grid(
    t_range: Tuple[float, float], 
    rh_range: Tuple[float, float], 
    resolution: Tuple[int, int]
) -> Tuple[np.ndarray, np.ndarray]:
    """Create temperature-humidity grid"""
    nx, ny = resolution
    xv = np.linspace(t_range[0], t_range[1], nx)
    yv = np.linspace(rh_range[0], rh_range[1], ny)
    X, Y = np.meshgrid(xv, yv)
    return X, Y


def _compute_comfort_values(
    X: np.ndarray, 
    Y: np.ndarray, 
    model_func: ModelFunc, 
    **kwargs
) -> np.ndarray:
    """Compute comfort values"""
    # Default parameters for SET model
    default_params = {
        "tr": 25.0,
        "v": 0.15,
        "met": 1.2,
        "clo": 0.5,
        "wme": 0.0,
        "body_surface_area": 1.8258,
        "p_atm": 101325.0,
        "position": "standing"
    }
    
    # Merge default and user parameters
    params = default_params.copy()
    params.update(kwargs)
    
    # Handle array inputs
    N = X.size
    args = {k: np.full(N, float(v)) for k, v in params.items() if k != "position"}
    args["position"] = np.array([params["position"]] * N, dtype=object)
    args["tdb"] = X.ravel().astype(float)
    args["rh"] = Y.ravel().astype(float)
    
    result = model_func(**args, round_output=False, limit_inputs=True)
    return np.asarray(result.set, dtype=float).reshape(X.shape)


# ----------------------- Color and Threshold Module -----------------------

def _get_threshold_config(
    thresholds: Optional[List[float]],
    threshold_labels: Optional[List[str]], 
    palette: Optional[Union[str, List[str]]],
    Z: np.ndarray
) -> Tuple[List[float], List[str], List[str]]:
    """Get threshold and color configuration"""
    # Default configuration
    default_thresholds = [22, 24, 26, 28, 30]
    default_labels = ["Cold", "Cool", "Comfort", "Warm", "Hot", "Very Hot"]
    default_colors = ["#08519c", "#3182bd", "#74c476", "#feb24c", "#fd8d3c", "#d7301f"]
    
    # Use default values or user-provided values
    if thresholds is None:
        thresholds = default_thresholds
    if threshold_labels is None:
        threshold_labels = default_labels
    if palette is None:
        colors = default_colors
    else:
        colors = _get_colors_from_palette(palette, len(thresholds) + 1)
    
    # Validate thresholds
    if not _validate_thresholds(thresholds):
        raise ValueError("Thresholds must be strictly increasing")
    
    # Ensure sufficient colors and labels
    n_bands = len(thresholds) + 1
    colors = _ensure_sufficient_colors(colors, n_bands)
    threshold_labels = _ensure_sufficient_labels(threshold_labels, n_bands)
    
    return thresholds, threshold_labels, colors


def _create_color_levels(thresholds: List[float], Z: np.ndarray) -> np.ndarray:
    """Create color levels"""
    zmin, zmax = float(np.nanmin(Z)), float(np.nanmax(Z))
    eps_low = max(1e-6, 0.02 * (thresholds[1] - thresholds[0]) if len(thresholds) > 1 else 0.2)
    eps_high = max(1e-6, 0.02 * (thresholds[-1] - thresholds[-2]) if len(thresholds) > 2 else 0.2)
    
    levels = np.concatenate((
        [min(zmin, thresholds[0]) - eps_low],
        thresholds,
        [max(zmax, thresholds[-1]) + eps_high]
    ))
    return levels


def _get_colors_from_palette(palette: Union[str, List[str]], n_colors: int) -> List[str]:
    """Get colors from palette"""
    if isinstance(palette, list):
        return palette[:n_colors]
    
    # Predefined palettes
    palettes = {
        "professional": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"],
        "default": ["#08519c", "#3182bd", "#74c476", "#feb24c", "#fd8d3c", "#d7301f"],
        "cool": ["#313695", "#4575b4", "#74add1", "#abd9e9", "#e0f3f8", "#ffffcc"],
        "warm": ["#a50026", "#d73027", "#f46d43", "#fdae61", "#fee08b", "#ffffbf"]
    }
    
    if palette in palettes:
        colors = palettes[palette]
        # Extend colors if needed
        while len(colors) < n_colors:
            colors.extend(colors)
        return colors[:n_colors]
    
    # Use default colors if palette not found
    return ["#08519c", "#3182bd", "#74c476", "#feb24c", "#fd8d3c", "#d7301f"][:n_colors]


def _ensure_sufficient_colors(colors: List[str], n_bands: int) -> List[str]:
    """Ensure sufficient colors"""
    if len(colors) < n_bands:
        extended_colors = colors + ["#8c564b", "#e377c2", "#17becf", "#bcbd22"]
        colors = extended_colors[:n_bands]
    return colors


def _ensure_sufficient_labels(labels: List[str], n_bands: int) -> List[str]:
    """Ensure sufficient labels"""
    if len(labels) < n_bands:
        extended_labels = labels + [f"Band{i+1}" for i in range(len(labels), n_bands)]
        labels = extended_labels[:n_bands]
    return labels


def _validate_thresholds(thresholds: List[float]) -> bool:
    """Validate that thresholds are strictly increasing"""
    if not thresholds or len(thresholds) < 1:
        return False
    return all(thresholds[i] < thresholds[i+1] for i in range(len(thresholds)-1))


# ----------------------- Color Scheme Application Module -----------------------

def _apply_color_scheme(
    ax: plt.Axes,
    X: np.ndarray,
    Y: np.ndarray,
    Zm: np.ma.MaskedArray,
    levels: np.ndarray,
    colors: List[str],
    mode: str,
    thresholds: List[float]
) -> None:
    """Apply color scheme"""
    if mode == "band":
        # Create filled contour plot
        cf = ax.contourf(
            X, Y, Zm,
            levels=levels,
            colors=colors,
            antialiased=True,
            extend="both",
            alpha=0.85
        )
        
        # Add contour lines
        cl = ax.contour(
            X, Y, Zm,
            levels=thresholds,
            colors="k",
            linewidths=1.4
        )
        
        # Add labels to contour lines
        ax.clabel(cl, fmt=lambda v: f"SET={int(v)}", inline=True, fontsize=10)
        
    elif mode == "contour":
        # Create line contour plot only
        cl = ax.contour(
            X, Y, Zm,
            levels=thresholds,
            colors="k",
            linewidths=1.4
        )
        
        # Add labels to contour lines
        ax.clabel(cl, fmt=lambda v: f"SET={int(v)}", inline=True, fontsize=10)


# ----------------------- Axes and Labels Module -----------------------

def _setup_axes_and_labels(
    ax: plt.Axes, 
    t_range: Tuple[float, float], 
    rh_range: Tuple[float, float],
    mode: str
) -> None:
    """Setup axes and labels"""
    # Set axis properties
    ax.set(xlim=t_range, ylim=rh_range)
    
    # Set axis labels - clearly indicate temperature and humidity
    ax.set_xlabel("Air Temperature [°C]", fontsize=14, fontweight='bold')
    ax.set_ylabel("Relative Humidity [%]", fontsize=14, fontweight='bold')
    
    # Set title
    title = f"Standard Effective Temperature (SET) ({mode.title()})"
    ax.set_title(title, fontsize=16, fontweight="bold", pad=20)


def _create_comfort_legend(
    ax: plt.Axes, 
    colors: List[str], 
    labels: List[str]
) -> None:
    """Create comfort legend"""
    n_bands = len(colors)
    handles = [Patch(facecolor=colors[i], edgecolor="none", label=labels[i]) 
               for i in range(n_bands)]
    
    legend = ax.legend(handles=handles, loc="upper left", frameon=True, 
                      title="Comfort Bands", ncol=1, 
                      title_fontsize=12, fontsize=11)
    
    # Improve legend visibility
    legend.get_frame().set_facecolor('white')
    legend.get_frame().set_alpha(0.9)
    legend.get_frame().set_edgecolor('black')
    legend.get_frame().set_linewidth(1.0)


def _setup_grid_and_style(ax: plt.Axes, facecolor: str) -> None:
    """Setup grid and style"""
    # Setup grid and style
    ax.grid(alpha=0.3, linewidth=0.8)
    ax.set_facecolor(facecolor)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    # Improve tick labels
    ax.tick_params(axis='both', which='major', labelsize=12, width=1.5, length=6)
    ax.tick_params(axis='both', which='minor', labelsize=10, width=1.0, length=4)


def _finalize_layout(fig: plt.Figure, ax: plt.Axes) -> None:
    """Finalize layout"""
    plt.tight_layout()