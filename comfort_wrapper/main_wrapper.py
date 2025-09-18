"""
Main wrapper for comfort chart generation
Provides unified entry point for all comfort analysis
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, Union, List
from .base_renderer import RendererRegistry
from .core_engine import comfort_engine
from .renderers import TdbRhBandRenderer, ScatterRenderer
from .infrastructure import threshold_mapper


def generate_chart(mode: str = "band",
                  func: str = "compute_set",
                  axes: Optional[Dict[str, Any]] = None,
                  fixed_params: Optional[Dict[str, Any]] = None,
                  thresholds: Optional[List[float]] = None,
                  resolution: tuple = (100, 100),
                  theme: str = 'default',
                  **kwargs) -> Any:
    """
    Generate comfort charts using unified interface

    Parameters
    ----------
    mode : str
        Chart mode: "band", "scatter"
    func : str
        Comfort function to use: "compute_set"
    axes : Dict[str, Any]
        Axes configuration with format:
        {
            "x": "tdb",           # X-axis variable
            "y": "rh",            # Y-axis variable
            "range": {
                "tdb": (15, 40),  # Temperature range
                "rh": (20, 90)    # Humidity range
            }
        }
    fixed_params : Optional[Dict[str, Any]]
        Fixed parameters for comfort function (e.g., met, clo, v, tr)
    thresholds : Optional[List[float]]
        Threshold values for band charts (e.g., [22, 24, 26, 28, 30] for SET)
    resolution : tuple
        Grid resolution (nx, ny), default (100, 100)
    theme : str
        Visual theme: "default", "professional"
    **kwargs :
        Additional renderer-specific parameters

    Returns
    -------
    Any
        Chart object (matplotlib figure, plotly figure, etc.)

    Examples
    --------
    # Generate SET thermal comfort band chart
    fig = generate_chart(
        mode="band",
        func="compute_set",
        axes={
            "x": "tdb",
            "y": "rh",
            "range": {"tdb": (15, 40), "rh": (20, 90)}
        },
        fixed_params={"met": 1.2, "clo": 0.5},
        thresholds=[22, 24, 26, 28, 30]
    )

    # Generate SET scatter plot
    fig = generate_chart(
        mode="scatter",
        func="compute_set",
        axes={
            "x": "tdb",
            "y": "rh",
            "range": {"tdb": (15, 40), "rh": (20, 90)}
        },
        fixed_params={"met": 1.2, "clo": 0.5}
    )
    """
    # Initialize renderer registry
    registry = RendererRegistry()

    # Register available renderers
    registry.register(TdbRhBandRenderer())
    registry.register(ScatterRenderer())

    # Set default axes if not provided
    if axes is None:
        axes = {
            "x": "tdb",
            "y": "rh",
            "range": {"tdb": (15, 40), "rh": (20, 90)}
        }

    # Validate axes configuration
    if not comfort_engine.validate_axes_config(axes):
        raise ValueError("Invalid axes configuration. Must include 'x', 'y', and 'range' keys.")

    # Map mode to renderer name
    mode_mapping = {
        "band": "tdb_rh_band",
        "scatter": "scatter"
    }

    renderer_name = mode_mapping.get(mode, mode)
    renderer = registry.get_renderer(renderer_name)
    if renderer is None:
        available_modes = registry.list_renderers()
        raise ValueError(f"Unknown mode: {mode}. "
                        f"Available modes: {list(mode_mapping.keys())}")

    # Check if function is supported by renderer
    supported_functions = renderer.get_supported_functions()
    if func not in supported_functions:
        raise ValueError(f"Function {func} not supported by {mode} renderer. "
                        f"Supported functions: {supported_functions}")

    # Set default thresholds if not provided
    if thresholds is None:
        thresholds = threshold_mapper.get_default_thresholds(func)

    # Validate thresholds
    if not threshold_mapper.validate_thresholds(thresholds):
        raise ValueError("Thresholds must be strictly increasing")

    # Compute comfort grid
    try:
        grid_data = comfort_engine.compute_comfort_grid(
            func_name=func,
            axes_config=axes,
            resolution=resolution,
            fixed_params=fixed_params
        )
    except Exception as e:
        raise RuntimeError(f"Error computing comfort grid: {str(e)}")

    # Prepare renderer parameters
    renderer_kwargs = {
        'func_name': func,
        'thresholds': thresholds,
        'theme': theme,
        **kwargs
    }

    # Render chart
    try:
        chart = renderer.render(
            data=grid_data,
            axes=axes,
            fixed_params=fixed_params,
            **renderer_kwargs
        )
        return chart
    except Exception as e:
        raise RuntimeError(f"Error rendering {mode} chart: {str(e)}")


def analyze_comfort(func: str,
                   axes: Dict[str, Any],
                   fixed_params: Optional[Dict[str, Any]] = None,
                   resolution: tuple = (100, 100),
                   output_types: List[str] = None,
                   save_results: bool = True) -> Dict[str, Any]:
    """
    Comprehensive comfort analysis with multiple outputs

    Parameters
    ----------
    func : str
        Comfort function to use
    axes : Dict[str, Any]
        Axes configuration
    fixed_params : Optional[Dict[str, Any]]
        Fixed parameters
    resolution : tuple
        Grid resolution
    output_types : List[str]
        Types of outputs to generate
    save_results : bool
        Whether to save results to DataFrame

    Returns
    -------
    Dict[str, Any]
        Dictionary containing analysis results and charts
    """
    if output_types is None:
        output_types = ["band", "scatter"]

    results = {
        'func': func,
        'axes': axes,
        'fixed_params': fixed_params,
        'resolution': resolution,
        'charts': {},
        'data': None
    }

    # Generate charts
    for mode in output_types:
        try:
            chart = generate_chart(
                mode=mode,
                func=func,
                axes=axes,
                fixed_params=fixed_params,
                resolution=resolution
            )
            results['charts'][mode] = chart
        except Exception as e:
            print(f"Warning: Failed to generate {mode} chart: {str(e)}")

    # Save results to DataFrame if requested
    if save_results:
        try:
            # Get grid data
            grid_data = comfort_engine.compute_comfort_grid(
                func_name=func,
                axes_config=axes,
                resolution=resolution,
                fixed_params=fixed_params
            )

            # Create DataFrame
            df = pd.DataFrame({
                'tdb': grid_data['X'].ravel(),
                'rh': grid_data['Y'].ravel(),
                'comfort_value': grid_data['Z'].ravel()
            })

            # Add fixed parameters as columns
            if fixed_params:
                for key, value in fixed_params.items():
                    df[key] = value

            results['data'] = df

        except Exception as e:
            print(f"Warning: Failed to save results to DataFrame: {str(e)}")

    return results


def get_available_options() -> Dict[str, Any]:
    """Get information about available options"""
    return {
        'functions': comfort_engine.get_available_functions(),
        'modes': ['band', 'scatter'],  # Add more as implemented
        'themes': ['default', 'professional'],
        'default_thresholds': {
            'compute_set': threshold_mapper.get_default_thresholds('compute_set')
        }
    }


def save_to_dataframe(results: Dict[str, Any],
                     filename: Optional[str] = None) -> pd.DataFrame:
    """
    Save comfort analysis results to DataFrame and optionally to file

    Parameters
    ----------
    results : Dict[str, Any]
        Results from analyze_comfort function
    filename : Optional[str]
        Optional filename to save DataFrame

    Returns
    -------
    pd.DataFrame
        DataFrame containing the results
    """
    if results['data'] is None:
        raise ValueError("No data available in results. Make sure save_results=True in analyze_comfort.")

    df = results['data'].copy()

    # Add metadata
    df.attrs['func'] = results['func']
    df.attrs['axes'] = results['axes']
    df.attrs['fixed_params'] = results['fixed_params']
    df.attrs['resolution'] = results['resolution']

    # Save to file if filename provided
    if filename:
        if filename.endswith('.csv'):
            df.to_csv(filename, index=False)
        elif filename.endswith('.xlsx'):
            df.to_excel(filename, index=False)
        elif filename.endswith('.parquet'):
            df.to_parquet(filename, index=False)
        else:
            df.to_csv(filename + '.csv', index=False)

    return df


# Convenience functions for common use cases
def generate_set_bands(**kwargs) -> Any:
    """Generate SET thermal comfort band chart - convenience wrapper"""
    # Set default axes if not provided
    if 'axes' not in kwargs:
        kwargs['axes'] = {
            "x": "tdb",
            "y": "rh",
            "range": {"tdb": (15, 40), "rh": (20, 90)}
        }
    return generate_chart(mode="band", func="compute_set", **kwargs)


def generate_set_scatter(**kwargs) -> Any:
    """Generate SET thermal comfort scatter plot - convenience wrapper"""
    # Set default axes if not provided
    if 'axes' not in kwargs:
        kwargs['axes'] = {
            "x": "tdb",
            "y": "rh",
            "range": {"tdb": (15, 40), "rh": (20, 90)}
        }
    return generate_chart(mode="scatter", func="compute_set", **kwargs)
