import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pythermalcomfort.models import set_tmp


def plot_set_scatter_plotly(
    data: dict[str, list[float]],
    x_var: str = "tdb",
    y_var: str = "rh",
    title: str = "SET Thermal Comfort Scatter Plot",
    colorbar_label: str = "SET (°C)",
    width: int = 1000,
    height: int = 700,
    marker_size: int = 6,
    marker_opacity: float = 0.8,
    **kwargs
) -> go.Figure:
    """
    Generate SET thermal comfort scatter plot using Plotly with hover data display
    
    Parameters
    ----------
    data : dict
        Dictionary containing data, must include x_var, y_var and 'set' keys
    x_var : str
        X-axis variable name, default 'tdb'
    y_var : str
        Y-axis variable name, default 'rh'
    title : str
        Chart title
    colorbar_label : str
        Colorbar label
    width : int
        Chart width in pixels, default 1000
    height : int
        Chart height in pixels, default 700
    marker_size : int
        Scatter point size, default 6
    marker_opacity : float
        Scatter point opacity, 0-1, default 0.8
    **kwargs : dict
        Additional arguments passed to plotly.express.scatter
    
    Returns
    -------
    fig : go.Figure
        Plotly figure object
    """
    # Check required data keys
    required_keys = [x_var, y_var, 'set']
    missing_keys = [key for key in required_keys if key not in data]
    if missing_keys:
        raise ValueError(f"Missing required data keys: {missing_keys}")
    
    # Create scatter plot
    fig = px.scatter(
        data,
        x=x_var,
        y=y_var,
        color='set',
        title=title,
        labels={
            'tdb': 'Dry Bulb Temperature (°C)',
            'rh': 'Relative Humidity (%)',
            'set': colorbar_label
        },
        color_continuous_scale='viridis',  # Use viridis colormap for better readability
        **kwargs
    )
    
    # Customize hover template
    fig.update_traces(
        hovertemplate=f'<b>{x_var.upper()}</b>: %{{x:.1f}}°C<br>' +
                      f'<b>{y_var.upper()}</b>: %{{y:.1f}}%<br>' +
                      f'<b>SET</b>: %{{marker.color:.1f}}°C<extra></extra>',
        marker=dict(
            size=marker_size,
            opacity=marker_opacity,
            line=dict(color='white', width=0.5)
        )
    )
    
    # Update layout
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=16, color='black'),
            x=0.5,
            xanchor='center'
        ),
        xaxis=dict(
            title=dict(text='Dry Bulb Temperature (°C)', font=dict(size=14)),
            showgrid=True,
            gridwidth=1,
            gridcolor='white',  # White grid lines
            zeroline=False
        ),
        yaxis=dict(
            title=dict(text='Relative Humidity (%)', font=dict(size=14)),
            showgrid=True,
            gridwidth=1,
            gridcolor='white',  # White grid lines
            zeroline=False
        ),
        plot_bgcolor='#f0f8ff',  # Light blue background, similar to AliceBlue
        paper_bgcolor='white',
        width=width,
        height=height,
        showlegend=False
    )
    
    # Update colorbar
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


def plot_set_hourly_data(
    data: dict[str, list[float]],
    plot_type: str = "scatter",
    title: str = "SET Thermal Comfort Hourly Data",
    **kwargs
) -> go.Figure:
    """
    Plot SET thermal comfort time series data
    
    Parameters
    ----------
    data : dict
        Dictionary containing time series data, must include 'time', 'set' keys
    plot_type : str
        Chart type: 'scatter', 'line'
    title : str
        Chart title
    **kwargs : dict
        Additional arguments
    
    Returns
    -------
    fig : go.Figure
        Plotly figure object
    """
    if plot_type == "scatter":
        fig = px.scatter(
            data,
            x='time',
            y='set',
            title=title,
            labels={'time': 'Time', 'set': 'SET (°C)'},
            **kwargs
        )
    elif plot_type == "line":
        fig = px.line(
            data,
            x='time',
            y='set',
            title=title,
            labels={'time': 'Time', 'set': 'SET (°C)'},
            **kwargs
        )
    else:
        raise ValueError("plot_type must be 'scatter' or 'line'")
    
    # Customize hover template
    fig.update_traces(
        hovertemplate='<b>Time</b>: %{x}<br>' +
                      '<b>SET</b>: %{y:.1f}°C<extra></extra>'
    )
    
    # Update layout
    fig.update_layout(
        title=dict(text=title, font=dict(size=16)),
        xaxis_title='Time',
        yaxis_title='SET (°C)',
        plot_bgcolor='white',
        paper_bgcolor='white'
    )
    
    return fig


if __name__ == "__main__":
    # Generate example scatter plot data
    np.random.seed(42)
    n_points = 1000
    
    # Create example data
    example_data = {
        'tdb': np.random.uniform(15, 40, n_points),  # Temperature range 15-40°C
        'rh': np.random.uniform(20, 90, n_points),   # Humidity range 20-90%
    }
    
    # Calculate SET values for each point
    set_values = []
    for i in range(n_points):
        try:
            result = set_tmp(
                tdb=example_data['tdb'][i],
                tr=example_data['tdb'][i],  # Assume tr = tdb
                v=0.15,                     # Air speed 0.15 m/s
                rh=example_data['rh'][i],
                met=1.2,                    # Metabolic rate 1.2 met
                clo=0.5,                    # Clothing insulation 0.5 clo
                position="standing"
            )
            set_values.append(result.set)
        except:
            set_values.append(np.nan)
    
    example_data['set'] = set_values
    
    # Create scatter plot with optimized settings
    scatter_fig = plot_set_scatter_plotly(
        data=example_data,
        title="SET Thermal Comfort Scatter Plot",
        width=1000,  # Moderate width
        height=700,  # Moderate height
        marker_size=6,  # Moderate point size
        marker_opacity=0.8  # Moderate opacity
    )
    
    # Display scatter plot
    scatter_fig.show()