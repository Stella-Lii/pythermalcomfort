"""
Renderer implementations for comfort charts
Currently includes TdbRhBandRenderer for band charts
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from typing import Dict, Any, Optional, List
from .base_renderer import ComfortRenderer
from .infrastructure import style_manager, threshold_mapper


class TdbRhBandRenderer(ComfortRenderer):
    """Temperature-Humidity band chart renderer for comfort analysis"""
    
    def __init__(self):
        self.name = "tdb_rh_band"
    
    def render(self, data: Dict[str, np.ndarray], axes: Dict[str, Any], 
               fixed_params: Optional[Dict[str, Any]] = None, **kwargs) -> plt.Figure:
        """
        Render a temperature-humidity band chart
        
        Parameters
        ----------
        data : Dict[str, np.ndarray]
            Dictionary containing X, Y grids and Z comfort values
        axes : Dict[str, Any]
            Axes configuration
        fixed_params : Optional[Dict[str, Any]]
            Fixed parameters used in computation
        **kwargs : 
            Additional parameters including thresholds, labels, colors, theme
            
        Returns
        -------
        plt.Figure
            Matplotlib figure object
        """
        # Extract data
        X = data['X']
        Y = data['Y']
        Z = data['Z']
        
        # Extract axes info
        x_var = axes.get('x', 'tdb')
        y_var = axes.get('y', 'rh')
        x_range = axes['range'].get(x_var, (15, 40))
        y_range = axes['range'].get(y_var, (20, 90))
        
        # Get renderer parameters
        thresholds = kwargs.get('thresholds', [22, 24, 26, 28, 30])
        labels = kwargs.get('labels')
        colors = kwargs.get('colors')
        theme = kwargs.get('theme', 'default')
        figsize = kwargs.get('figsize', (12, 7))
        
        # Validate thresholds
        if not threshold_mapper.validate_thresholds(thresholds):
            raise ValueError("Thresholds must be strictly increasing")
        
        # Get default labels and colors if not provided
        if labels is None:
            func_name = kwargs.get('func_name', 'compute_set')
            default_labels = threshold_mapper.get_default_labels(func_name)
            labels = default_labels[:len(thresholds) + 1] if len(default_labels) >= len(thresholds) + 1 else [f"Band {i+1}" for i in range(len(thresholds) + 1)]
        
        if colors is None:
            func_name = kwargs.get('func_name', 'compute_set')
            default_colors = style_manager.get_colors(theme, func_name)
            colors = default_colors[:len(thresholds) + 1] if len(default_colors) >= len(thresholds) + 1 else ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2"][:len(thresholds) + 1]
        
        # Ensure lengths match
        n_bands = len(thresholds) + 1
        
        # Ensure we have enough labels and colors
        while len(labels) < n_bands:
            labels.append(f"Band {len(labels) + 1}")
        
        while len(colors) < n_bands:
            # Add more colors if needed
            default_colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#17becf"]
            colors.append(default_colors[len(colors) % len(default_colors)])
        
        # Trim if too long
        labels = labels[:n_bands]
        colors = colors[:n_bands]
        
        # Create figure
        fig, ax = plt.subplots(figsize=figsize)
        
        # Mask invalid values
        Zm = np.ma.masked_invalid(Z)
        
        # Create discrete levels for contourf
        zmin = float(np.nanmin(Z))
        zmax = float(np.nanmax(Z))
        eps_low = max(1e-6, 0.02 * (thresholds[1] - thresholds[0]) if len(thresholds) > 1 else 0.2)
        eps_high = max(1e-6, 0.02 * (thresholds[-1] - thresholds[-2]) if len(thresholds) > 2 else 0.2)
        levels = np.concatenate(([min(zmin, thresholds[0]) - eps_low], 
                                thresholds, 
                                [max(zmax, thresholds[-1]) + eps_high]))
        
        # Create filled contour plot
        cf = ax.contourf(
            X, Y, Zm,
            levels=levels,
            colors=colors,
            antialiased=True,
            extend="both",
            alpha=style_manager.get_theme(theme)['alpha']
        )
        
        # Add contour lines
        cl = ax.contour(
            X, Y, Zm,
            levels=thresholds,
            colors="k",
            linewidths=style_manager.get_theme(theme)['line_width']
        )
        
        # Add labels to contour lines with SET-specific formatting
        if kwargs.get('func_name') == 'compute_set':
            # For SET function, show "SET=数值" format with integer values
            ax.clabel(cl, fmt=lambda v: f"SET={int(v)}", inline=True, fontsize=10)
        else:
            # For other functions, show regular format
            ax.clabel(cl, fmt=lambda v: f"{v:.1f}", inline=True, fontsize=10)
        
        # Create legend with better visibility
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
        
        # Set axes properties with better labels
        ax.set(xlim=x_range, ylim=y_range)
        
        # Set x-axis label
        if x_var == 'tdb':
            ax.set_xlabel("Dry Bulb Temperature (°C)", fontsize=14, fontweight='bold')
        else:
            ax.set_xlabel(f"{x_var.upper()}", fontsize=14, fontweight='bold')
        
        # Set y-axis label
        if y_var == 'rh':
            ax.set_ylabel("Relative Humidity (%)", fontsize=14, fontweight='bold')
        else:
            ax.set_ylabel(f"{y_var.upper()}", fontsize=14, fontweight='bold')
        
        # Set title based on function type
        if kwargs.get('func_name') == 'compute_set':
            title = kwargs.get('title', "SET Thermal Comfort Bands")
        else:
            title = kwargs.get('title', "Thermal Comfort Bands")
        ax.set_title(title, fontsize=16, fontweight="bold", pad=20)
        
        # Set grid and background
        ax.grid(alpha=0.3, linewidth=0.8)
        ax.set_facecolor(style_manager.get_background_color(theme))
        
        # Apply theme-specific styling
        theme_config = style_manager.get_theme(theme)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        # Improve tick labels
        ax.tick_params(axis='both', which='major', labelsize=12, width=1.5, length=6)
        ax.tick_params(axis='both', which='minor', labelsize=10, width=1.0, length=4)
        
        plt.tight_layout()
        return fig
    
    def get_supported_functions(self) -> list:
        """Get list of comfort functions this renderer supports"""
        return ['compute_set']
    
    def get_required_axes(self) -> Dict[str, Any]:
        """Get required axes configuration for this renderer"""
        return {
            'x': 'tdb',  # Temperature on x-axis
            'y': 'rh',   # Humidity on y-axis
            'range': {
                'tdb': (15, 40),  # Temperature range
                'rh': (20, 90)    # Humidity range
            }
        }
    
    def get_renderer_name(self) -> str:
        """Get the name of this renderer"""
        return self.name


class ScatterRenderer(ComfortRenderer):
    """Scatter plot renderer using Plotly for interactive charts"""
    
    def __init__(self):
        self.name = "scatter"
    
    def render(self, data: Dict[str, np.ndarray], axes: Dict[str, Any], 
               fixed_params: Optional[Dict[str, Any]] = None, **kwargs) -> Any:
        """
        Render a scatter plot using Plotly
        
        Parameters
        ----------
        data : Dict[str, np.ndarray]
            Dictionary containing X, Y grids and Z comfort values
        axes : Dict[str, Any]
            Axes configuration
        fixed_params : Optional[Dict[str, Any]]
            Fixed parameters used in computation
        **kwargs : 
            Additional parameters
            
        Returns
        -------
        Any
            Plotly figure object
        """
        try:
            import plotly.express as px
            import plotly.graph_objects as go
            import numpy as np
        except ImportError:
            raise ImportError("Plotly is required for scatter plots. Install with: pip install plotly")
        
        # Extract axes info
        x_var = axes.get('x', 'tdb')
        y_var = axes.get('y', 'rh')
        
        # Check if user provided scatter_data, otherwise generate example points
        if 'scatter_data' in kwargs and kwargs['scatter_data'] is not None:
            # Use user-provided scatter data
            scatter_data = kwargs['scatter_data']
        else:
            # Generate example scatter points (like set_scatter.py)
            n_points = kwargs.get('n_points', 1000)  # Default 1000 points
            
            # Use different seed for different n_points to avoid identical data
            np.random.seed(42 + n_points)  # Vary seed based on n_points
            
            # Get axes ranges for dynamic data generation
            tdb_range = axes.get('range', {}).get('tdb', (15, 40))
            rh_range = axes.get('range', {}).get('rh', (20, 90))
            
            # Create random example data with dynamic ranges
            example_data = {
                'tdb': np.random.uniform(tdb_range[0], tdb_range[1], n_points),
                'rh': np.random.uniform(rh_range[0], rh_range[1], n_points),
            }
            
            # Get fixed parameters for SET calculation
            met = fixed_params.get('met', 1.2) if fixed_params else 1.2
            clo = fixed_params.get('clo', 0.5) if fixed_params else 0.5
            v = fixed_params.get('v', 0.15) if fixed_params else 0.15
            
            # Calculate SET values for each point
            from pythermalcomfort.models import set_tmp
            set_values = []
            for i in range(n_points):
                try:
                    result = set_tmp(
                        tdb=example_data['tdb'][i],
                        tr=example_data['tdb'][i],  # Assume tr = tdb
                        v=v,                        # Use dynamic air speed
                        rh=example_data['rh'][i],
                        met=met,                    # Use dynamic metabolic rate
                        clo=clo,                    # Use dynamic clothing insulation
                        position="standing"
                    )
                    set_values.append(result.set)
                except:
                    set_values.append(np.nan)
            
            example_data['set'] = set_values
            scatter_data = example_data
        
        # Check required data keys
        required_keys = [x_var, y_var, 'set']
        missing_keys = [key for key in required_keys if key not in scatter_data]
        if missing_keys:
            raise ValueError(f"Missing required data keys: {missing_keys}")
        
        # Set title and colorbar label based on function type
        if kwargs.get('func_name') == 'compute_set':
            title = kwargs.get('title', 'SET Thermal Comfort Scatter Plot')
            colorbar_label = 'SET (°C)'
        else:
            title = kwargs.get('title', 'Comfort Scatter Plot')
            colorbar_label = 'Comfort Value'
        
        # Create scatter plot
        fig = px.scatter(
            scatter_data,
            x=x_var,
            y=y_var,
            color='set',
            title=title,
            labels={
                'tdb': 'Dry Bulb Temperature (°C)',
                'rh': 'Relative Humidity (%)',
                'set': colorbar_label
            },
            color_continuous_scale='plasma'  # Plasma colormap for better visibility
        )
        
        # Customize hover template (exactly like set_scatter.py)
        fig.update_traces(
            hovertemplate=f'<b>{x_var.upper()}</b>: %{{x:.1f}}°C<br>' +
                          f'<b>{y_var.upper()}</b>: %{{y:.1f}}%<br>' +
                          f'<b>SET</b>: %{{marker.color:.1f}}°C<extra></extra>',
            marker=dict(
                size=kwargs.get('marker_size', 6),
                opacity=kwargs.get('marker_opacity', 0.8),
                line=dict(color='white', width=0.5)
            )
        )
        
        # Update layout (exactly like set_scatter.py)
        fig.update_layout(
            title=dict(
                text=title,
                font=dict(size=20, color='black'),  # Increased font size from 16 to 20
                x=0.5,
                xanchor='center'
            ),
            xaxis=dict(
                title=dict(text='Dry Bulb Temperature (°C)' if x_var == 'tdb' else f'{x_var.upper()}', 
                          font=dict(size=14)),
                showgrid=True,
                gridwidth=1,
                gridcolor='white',  # White grid lines
                zeroline=False
            ),
            yaxis=dict(
                title=dict(text='Relative Humidity (%)' if y_var == 'rh' else f'{y_var.upper()}', 
                          font=dict(size=14)),
                showgrid=True,
                gridwidth=1,
                gridcolor='white',  # White grid lines
                zeroline=False
            ),
            plot_bgcolor='#f0f8ff',  # Light blue background, similar to AliceBlue
            paper_bgcolor='white',
            width=kwargs.get('width', 1000),
            height=kwargs.get('height', 700),
            showlegend=False
        )
        
        # Update colorbar (exactly like set_scatter.py)
        fig.update_coloraxes(
            colorbar=dict(
                title=dict(text=colorbar_label, font=dict(size=14)),
                thickness=20,
                len=0.8,
                x=1.02,
                xanchor='left'
            )
        )
        
        return fig
    
    def get_supported_functions(self) -> list:
        """Get list of comfort functions this renderer supports"""
        return ['compute_set']
    
    def get_required_axes(self) -> Dict[str, Any]:
        """Get required axes configuration for this renderer"""
        return {
            'x': 'tdb',
            'y': 'rh',
            'range': {
                'tdb': (15, 40),
                'rh': (20, 90)
            }
        }
    
    def get_renderer_name(self) -> str:
        """Get the name of this renderer"""
        return self.name
