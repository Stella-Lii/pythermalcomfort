from typing import Callable, Union

import matplotlib.pyplot as plt
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from matplotlib.colors import LinearSegmentedColormap


class ComfortPlotter:
    """A class to handle plotting thermal comfort indices."""

    def __init__(self, use_plotly: bool = True):
        """
        Initialize the comfort plotter.

        Parameters
        ----------
        use_plotly : bool
            If True, use plotly for plotting. If False, use matplotlib.
        """
        self.use_plotly = use_plotly

        # Default colorscales for different indices
        self.colorscales = {
            "pmv": {
                "plotly": "RdBu_r",
                "matplotlib": self._create_pmv_colormap(),
                "levels": [-3, -2.5, -2, -1.5, -1, -0.5, 0, 0.5, 1, 1.5, 2, 2.5, 3],
                "labels": {
                    -3: "Cold",
                    -2: "Cool",
                    -1: "Slightly cool",
                    0: "Neutral",
                    1: "Slightly warm",
                    2: "Warm",
                    3: "Hot",
                },
            },
            "utci": {
                "plotly": "Jet",
                "matplotlib": "jet",
                "levels": [9, 26, 32, 38, 46],
                "labels": {
                    9: "Strong cold stress",
                    26: "No thermal stress",
                    32: "Moderate heat stress",
                    38: "Strong heat stress",
                    46: "Extreme heat stress",
                },
            },
            "hi": {
                "plotly": "Jet",
                "matplotlib": "jet",
                "levels": [9, 26, 32, 38, 46],
                "labels": {
                    9: "Strong cold stress",
                    26: "No thermal stress",
                    32: "Moderate heat stress",
                    38: "Strong heat stress",
                    46: "Extreme heat stress",
                },
            },
            "w": {
                "plotly": "Viridis",
                "matplotlib": "viridis",
                "levels": [0, 0.2, 0.4, 0.6, 0.8, 1],
                "labels": {
                    0: "No sweating",
                    0.2: "Slight sweating",
                    0.4: "Moderate sweating",
                    0.6: "Heavy sweating",
                    0.8: "Profuse sweating",
                    1: "Extreme sweating",
                },
            },
            # Add more indices as needed
        }

    def _create_pmv_colormap(self):
        """Create a custom colormap for PMV values."""
        # Blue for cold, white for neutral, red for hot
        colors = [(0, 0, 1), (0.5, 0.5, 1), (1, 1, 1), (1, 0.5, 0.5), (1, 0, 0)]
        return LinearSegmentedColormap.from_list("pmv_cmap", colors, N=100)

    def plot_hourly_data(
        self,
        data: dict[str, list[float]],
        x_var: str = "ta",
        y_var: str = "rh",
        comfort_var: str = "pmv",
        plot_type: str = "scatter",
        title: str = None,
        colorbar_label: str = None,
        **kwargs,
    ) -> Union[plt.Figure, go.Figure]:
        """
        Plot hourly comfort data.

        Parameters
        ----------
        data : dict
            Dictionary containing the data to plot. Must contain keys for x_var, y_var, and comfort_var.
        x_var : str
            Name of the variable to plot on the x-axis.
        y_var : str
            Name of the variable to plot on the y-axis.
        comfort_var : str
            Name of the comfort variable to plot (color).
        plot_type : str
            Type of plot to create ('scatter', 'heatmap', or 'contour').
        title : str, optional
            Title of the plot.
        colorbar_label : str, optional
            Label for the colorbar.
        **kwargs : dict
            Additional keyword arguments to pass to the plotting function.

        Returns
        -------
        fig : Figure
            The created figure object.
        """
        if title is None:
            title = f"{comfort_var.upper()} vs {x_var} and {y_var}"

        if colorbar_label is None:
            colorbar_label = comfort_var.upper()

        # Get data
        x_data = data[x_var]
        y_data = data[y_var]
        z_data = data[comfort_var]

        # Select colorscale based on comfort variable
        colorscale = self.colorscales.get(
            comfort_var.lower(), {"plotly": "Viridis", "matplotlib": "viridis"}
        )

        if self.use_plotly:
            return self._plot_hourly_data_plotly(
                x_data,
                y_data,
                z_data,
                x_var,
                y_var,
                comfort_var,
                plot_type,
                title,
                colorbar_label,
                colorscale,
                **kwargs,
            )
        else:
            return self._plot_hourly_data_matplotlib(
                x_data,
                y_data,
                z_data,
                x_var,
                y_var,
                comfort_var,
                plot_type,
                title,
                colorbar_label,
                colorscale,
                **kwargs,
            )

    def _plot_hourly_data_plotly(
        self,
        x_data,
        y_data,
        z_data,
        x_var,
        y_var,
        comfort_var,
        plot_type,
        title,
        colorbar_label,
        colorscale,
        **kwargs,
    ) -> go.Figure:
        """Internal method to create plotly plots for hourly data."""
        fig = go.Figure()

        if plot_type == "scatter":
            fig = px.scatter(
                x=x_data,
                y=y_data,
                color=z_data,
                labels={
                    "x": self._get_axis_label(x_var),
                    "y": self._get_axis_label(y_var),
                    "color": colorbar_label,
                },
                color_continuous_scale=colorscale["plotly"],
                title=title,
                **kwargs,
            )

        elif plot_type == "heatmap":
            # Create a 2D histogram heatmap
            heatmap = go.Histogram2d(
                x=x_data,
                y=y_data,
                z=z_data,
                colorscale=colorscale["plotly"],
                colorbar=dict(title=colorbar_label),
                **kwargs,
            )
            fig.add_trace(heatmap)
            fig.update_layout(
                title=title,
                xaxis_title=self._get_axis_label(x_var),
                yaxis_title=self._get_axis_label(y_var),
            )

        elif plot_type == "contour":
            contour = go.Contour(
                x=x_data,
                y=y_data,
                z=z_data,
                colorscale=colorscale["plotly"],
                colorbar=dict(title=colorbar_label),
                **kwargs,
            )
            fig.add_trace(contour)
            fig.update_layout(
                title=title,
                xaxis_title=self._get_axis_label(x_var),
                yaxis_title=self._get_axis_label(y_var),
            )

        return fig

    def _plot_hourly_data_matplotlib(
        self,
        x_data,
        y_data,
        z_data,
        x_var,
        y_var,
        comfort_var,
        plot_type,
        title,
        colorbar_label,
        colorscale,
        **kwargs,
    ) -> plt.Figure:
        """Internal method to create matplotlib plots for hourly data."""
        fig, ax = plt.subplots(figsize=(7, 4))

        if plot_type == "scatter":
            scatter = ax.scatter(
                x_data, y_data, c=z_data, cmap=colorscale["matplotlib"], **kwargs
            )
            fig.colorbar(scatter, label=colorbar_label)

        elif plot_type == "heatmap":
            # Create a 2D histogram with values
            h, xedges, yedges, _ = plt.hist2d(
                x_data, y_data, weights=z_data, cmap=colorscale["matplotlib"]
            )
            colorbar = plt.colorbar()
            colorbar.set_label(colorbar_label)

        elif plot_type == "contour":
            # Create a grid for contour plotting
            x_min, x_max = min(x_data), max(x_data)
            y_min, y_max = min(y_data), max(y_data)

            # Create a triangulation for irregular data
            from matplotlib.tri import LinearTriInterpolator, Triangulation

            triang = Triangulation(x_data, y_data)
            interpolator = LinearTriInterpolator(triang, z_data)

            # Create a regular grid for contour plot
            xi = np.linspace(x_min, x_max, 100)
            yi = np.linspace(y_min, y_max, 100)
            Xi, Yi = np.meshgrid(xi, yi)
            Zi = interpolator(Xi, Yi)

            contour = ax.contourf(Xi, Yi, Zi, cmap=colorscale["matplotlib"], **kwargs)
            fig.colorbar(contour, label=colorbar_label)

        ax.set_xlabel(self._get_axis_label(x_var))
        ax.set_ylabel(self._get_axis_label(y_var))
        ax.set_title(title)
        plt.tight_layout()

        return fig

    def plot_comfort_contours(
        self,
        comfort_model: Callable,
        x_var: str = "ta",
        y_var: str = "rh",
        x_range: tuple[float, float] = (18, 35),
        y_range: tuple[float, float] = (0, 100),
        fixed_params: dict[str, float] = None,
        comfort_levels: list[float] = None,
        comfort_labels: dict[float, str] = None,
        title: str = None,
        **kwargs,
    ) -> Union[plt.Figure, go.Figure]:
        """
        Plot contour lines of equal comfort values on a 2D chart.

        Parameters
        ----------
        comfort_model : callable
            The comfort model function to use for calculations.
        x_var : str
            Variable for the x-axis.
        y_var : str
            Variable for the y-axis.
        x_range : tuple
            Range for the x-axis (min, max).
        y_range : tuple
            Range for the y-axis (min, max).
        fixed_params : dict
            Fixed parameters to pass to the comfort model.
        comfort_levels : list
            List of comfort levels to plot as contours.
        comfort_labels : dict
            Dictionary mapping comfort levels to labels.
        title : str
            Title of the plot.
        **kwargs : dict
            Additional keyword arguments to pass to the plotting function.

        Returns
        -------
        fig : Figure
            The created figure object.
        """
        if fixed_params is None:
            fixed_params = {}

        # Determine which comfort index we're plotting
        comfort_var = kwargs.pop("comfort_var", self._infer_comfort_var(comfort_model))

        # Get colorscale and default levels for the comfort variable
        colorscale_info = self.colorscales.get(
            comfort_var.lower(), {"plotly": "Viridis", "matplotlib": "viridis"}
        )

        if comfort_levels is None:
            comfort_levels = colorscale_info.get("levels", [-3, -2, -1, 0, 1, 2, 3])

        if comfort_labels is None:
            comfort_labels = colorscale_info.get("labels", {})

        if title is None:
            title = f"{comfort_var.upper()} Contours"

        # Create grid
        resolution = 100
        x_points = np.linspace(x_range[0], x_range[1], resolution)
        y_points = np.linspace(y_range[0], y_range[1], resolution)
        X, Y = np.meshgrid(x_points, y_points)

        # Calculate comfort values
        Z = np.zeros_like(X)
        for i in range(len(y_points)):
            for j in range(len(x_points)):
                params = fixed_params.copy()
                params[x_var] = X[i, j]
                params[y_var] = Y[i, j]
                try:
                    result = comfort_model(**params)
                    # Handle different return types (scalar or dict)
                    if isinstance(result, dict):
                        Z[i, j] = result.get(comfort_var, np.nan)
                    else:
                        Z[i, j] = result[comfort_var]
                except Exception:
                    Z[i, j] = np.nan

        if self.use_plotly:
            return self._plot_comfort_contours_plotly(
                X,
                Y,
                Z,
                x_var,
                y_var,
                comfort_var,
                comfort_levels,
                comfort_labels,
                title,
                colorscale_info,
                **kwargs,
            )
        else:
            return self._plot_comfort_contours_matplotlib(
                X,
                Y,
                Z,
                x_var,
                y_var,
                comfort_var,
                comfort_levels,
                comfort_labels,
                title,
                colorscale_info,
                **kwargs,
            )

    def _plot_comfort_contours_plotly(
        self,
        X,
        Y,
        Z,
        x_var,
        y_var,
        comfort_var,
        comfort_levels,
        comfort_labels,
        title,
        colorscale_info,
        **kwargs,
    ) -> go.Figure:
        """Internal method to create plotly contour plots."""
        fig = go.Figure()

        # Add filled contour
        contour = go.Contour(
            x=X[0],
            y=Y[:, 0],
            z=Z,
            contours=dict(
                start=min(comfort_levels),
                end=max(comfort_levels),
                size=(max(comfort_levels) - min(comfort_levels)) / 10,
                showlabels=True,
                labelfont=dict(size=12, color="black"),
            ),
            colorscale=colorscale_info["plotly"],
            colorbar=dict(
                title=comfort_var.upper(),
                tickvals=(
                    list(comfort_labels.keys()) if comfort_labels else comfort_levels
                ),
                ticktext=(
                    [comfort_labels[k] for k in comfort_labels.keys()]
                    if comfort_labels
                    else comfort_levels
                ),
            ),
            line=dict(width=0.5, color="black"),
            **kwargs,
        )
        fig.add_trace(contour)

        # Add specific contour lines with labels
        for level in comfort_levels:
            contour_line = go.Contour(
                x=X[0],
                y=Y[:, 0],
                z=Z,
                contours=dict(
                    start=level - 0.01,
                    end=level + 0.01,
                    size=0.02,
                    showlabels=True,
                    labelfont=dict(size=12, color="black"),
                ),
                showscale=False,
                line=dict(width=2, color="black"),
                showlegend=True,
                name=comfort_labels.get(level, f"{comfort_var}={level}"),
            )
            fig.add_trace(contour_line)

        fig.update_layout(
            title=title,
            xaxis_title=self._get_axis_label(x_var),
            yaxis_title=self._get_axis_label(y_var),
        )

        return fig

    def _plot_comfort_contours_matplotlib(
        self,
        X,
        Y,
        Z,
        x_var,
        y_var,
        comfort_var,
        comfort_levels,
        comfort_labels,
        title,
        colorscale_info,
        **kwargs,
    ) -> plt.Figure:
        """Internal method to create matplotlib contour plots."""
        fig, ax = plt.subplots(figsize=(7, 4), constrained_layout=True)

        # Create filled contour plot
        contour_filled = ax.contourf(
            X, Y, Z, levels=comfort_levels, cmap=colorscale_info["matplotlib"], **kwargs
        )

        # Add contour lines with labels
        contour_lines = ax.contour(
            X, Y, Z, levels=comfort_levels, colors="black", linewidths=1
        )

        # Add labels to contour lines
        if comfort_labels:
            fmt = {}
            for level, label in comfort_labels.items():
                fmt[level] = label
            ax.clabel(
                contour_lines, contour_lines.levels, inline=True, fmt=fmt, fontsize=10
            )
        else:
            ax.clabel(contour_lines, inline=True, fontsize=10)

        # Add colorbar
        colorbar = fig.colorbar(contour_filled, ax=ax)
        colorbar.set_label(comfort_var.upper())

        # If we have comfort labels, set them as ticks on the colorbar
        if comfort_labels:
            colorbar.set_ticks(list(comfort_labels.keys()))
            colorbar.set_ticklabels([comfort_labels[k] for k in comfort_labels.keys()])

        ax.set_xlabel(self._get_axis_label(x_var))
        ax.set_ylabel(self._get_axis_label(y_var))
        ax.set_title(title)

        return fig

    def _infer_comfort_var(self, comfort_model) -> str:
        """Infer the comfort variable type from the model function."""
        func_name = (
            comfort_model.__name__
            if hasattr(comfort_model, "__name__")
            else str(comfort_model)
        )

        if "pmv" in func_name.lower():
            return "pmv"
        elif "utci" in func_name.lower():
            return "utci"
        elif "set" in func_name.lower():
            return "set"
        elif "pet" in func_name.lower():
            return "pet"
        else:
            return "comfort"

    def _get_axis_label(self, var_name: str) -> str:
        """Get a formatted axis label for a variable."""
        labels = {
            "ta": "Air Temperature (°C)",
            "tr": "Mean Radiant Temperature (°C)",
            "rh": "Relative Humidity (%)",
            "v": "Air Speed (m/s)",
            "met": "Metabolic Rate (met)",
            "clo": "Clothing Level (clo)",
            "pmv": "Predicted Mean Vote",
            "ppd": "Predicted Percentage Dissatisfied (%)",
            "utci": "Universal Thermal Climate Index (°C)",
            "set": "Standard Effective Temperature (°C)",
            "pet": "Physiological Equivalent Temperature (°C)",
        }
        return labels.get(var_name, var_name)


# Example usage functions that would be part of the pythermalcomfort library


def plot_pmv_hourly(data, **kwargs):
    """
    Plot hourly PMV data.

    Parameters
    ----------
    data : dict
        Dictionary containing 'ta' (air temperature), 'rh' (relative humidity),
        and 'pmv' (Predicted Mean Vote) data.
    **kwargs : dict
        Additional keyword arguments to pass to ComfortPlotter.plot_hourly_data().

    Returns
    -------
    fig : Figure
        The created figure object.
    """
    plotter = ComfortPlotter(use_plotly=kwargs.pop("use_plotly", True))
    return plotter.plot_hourly_data(
        data=data,
        x_var="ta",
        y_var="rh",
        comfort_var="pmv",
        title="PMV Thermal Comfort",
        colorbar_label="PMV",
        **kwargs,
    )


def plot_utci_hourly(data, **kwargs):
    """
    Plot hourly UTCI data.

    Parameters
    ----------
    data : dict
        Dictionary containing 'ta' (air temperature), 'rh' (relative humidity),
        and 'utci' (Universal Thermal Climate Index) data.
    **kwargs : dict
        Additional keyword arguments to pass to ComfortPlotter.plot_hourly_data().

    Returns
    -------
    fig : Figure
        The created figure object.
    """
    plotter = ComfortPlotter(use_plotly=kwargs.pop("use_plotly", True))
    return plotter.plot_hourly_data(
        data=data,
        x_var="ta",
        y_var="rh",
        comfort_var="utci",
        title="UTCI Heat Stress",
        colorbar_label="UTCI (°C)",
        **kwargs,
    )


def plot_pmv_contours(fixed_params=None, **kwargs):
    """
    Plot PMV contours on a temperature-humidity chart.

    Parameters
    ----------
    fixed_params : dict
        Fixed parameters for PMV calculation (e.g., {'v': 0.1, 'met': 1.2, 'clo': 0.5, 'tr': 25}).
        If None, default values will be used.
    **kwargs : dict
        Additional keyword arguments to pass to ComfortPlotter.plot_comfort_contours().

    Returns
    -------
    fig : Figure
        The created figure object.
    """
    if fixed_params is None:
        fixed_params = {
            "vr": 0.1,  # Air speed in m/s
            "met": 1.2,  # Metabolic rate in met
            "clo": 0.5,  # Clothing insulation in clo
            "tr": 25,  # Mean radiant temperature in °C
        }

    def pmv_func(tdb, rh, **params):
        """Wrapper for PMV calculation."""
        all_params = {**fixed_params, **params, "tdb": tdb, "rh": rh}
        return pmv_ppd_iso(**all_params)

    plotter = ComfortPlotter(use_plotly=kwargs.pop("use_plotly", False))
    return plotter.plot_comfort_contours(
        comfort_model=pmv_func,
        x_var="tdb",
        y_var="rh",
        x_range=(18, 29),
        y_range=(0, 100),
        comfort_var="pmv",
        title="PMV Contours",
        **kwargs,
    )


def plot_utci_contours(fixed_params=None, **kwargs):
    """
    Plot UTCI contours on a temperature-humidity chart.

    Parameters
    ----------
    fixed_params : dict
        Fixed parameters for UTCI calculation (e.g., {'v': 0.5, 'tr_diff': 0}).
        If None, default values will be used.
    **kwargs : dict
        Additional keyword arguments to pass to ComfortPlotter.plot_comfort_contours().

    Returns
    -------
    fig : Figure
        The created figure object.
    """
    from pythermalcomfort.models import utci

    if fixed_params is None:
        fixed_params = {
            "v": 3,  # Air speed in m/s
            "tdb": 25,  # Dry bulb temperature in °C
            "tr": 25,  # Mean radiant temperature in °C
            "rh": 50,  # Relative humidity in %
        }

    def utci_func(tdb, rh, **params):
        """Wrapper for UTCI calculation."""
        all_params = {**fixed_params, **params, "tdb": tdb, "rh": rh}
        # Calculate mean radiant temperature if tr_diff is provided
        if "tr_diff" in all_params:
            tr_diff = all_params.pop("tr_diff")
            all_params["tr"] = all_params["ta"] + tr_diff
        return utci(**all_params)

    plotter = ComfortPlotter(use_plotly=kwargs.pop("use_plotly", False))
    return plotter.plot_comfort_contours(
        comfort_model=utci_func,
        x_var="tdb",
        y_var="rh",
        x_range=(10, 40),
        y_range=(0, 100),
        comfort_var="utci",
        title="UTCI Heat Stress Categories",
        **kwargs,
    )


def plot_heat_stress_index_contours(fixed_params=None, **kwargs):
    """
    Plot Heat Stress Index (HSI) contours on a temperature-humidity chart.

    Parameters
    ----------
    fixed_params : dict
        Fixed parameters for HSI calculation (e.g., {'v': 0.5, 'tr_diff': 0}).
        If None, default values will be used.
    **kwargs : dict
        Additional keyword arguments to pass to ComfortPlotter.plot_comfort_contours().

    Returns
    -------
    fig : Figure
        The created figure object.
    """
    from pythermalcomfort.models import heat_index_rothfusz

    if fixed_params is None:
        fixed_params = {
            "tdb": 30,  # Dry bulb temperature in °C
            "rh": 50,  # Relative humidity in %
        }

    def hsi_func(tdb, rh, **params):
        """Wrapper for Heat Stress Index calculation."""
        all_params = {**fixed_params, **params, "tdb": tdb, "rh": rh}
        # Calculate mean radiant temperature if tr_diff is provided
        if "tr_diff" in all_params:
            tr_diff = all_params.pop("tr_diff")
            all_params["tr"] = all_params["tdb"] + tr_diff
        return heat_index_rothfusz(**all_params)

    plotter = ComfortPlotter(use_plotly=kwargs.pop("use_plotly", False))
    return plotter.plot_comfort_contours(
        comfort_model=hsi_func,
        x_var="tdb",
        y_var="rh",
        x_range=(20, 50),
        y_range=(0, 100),
        comfort_var="hi",
        title="Heat Stress Index (HSI) Contours",
        **kwargs,
    )


def plot_two_nodes_gagge_contours(fixed_params=None, **kwargs):
    """
    Plot Two-Node Model (Gagge) contours on a temperature-humidity chart.

    Parameters
    ----------
    fixed_params : dict
        Fixed parameters for the Two-Node Model calculation (e.g., {'met': 1.2, 'clo': 0.5}).
        If None, default values will be used.
    **kwargs : dict
        Additional keyword arguments to pass to ComfortPlotter.plot_comfort_contours().

    Returns
    -------
    fig : Figure
        The created figure object.
    """
    from pythermalcomfort.models import two_nodes_gagge

    if fixed_params is None:
        fixed_params = {
            "met": 2,  # Metabolic rate in met
            "clo": 0.5,  # Clothing insulation in clo
            "rh": 50,  # Relative humidity in %
            "v": 0.1,  # Air speed in m/s
        }

    def two_nodes_func(tdb, rh, **params):
        """Wrapper for Two-Node Model calculation."""
        all_params = {**fixed_params, **params, "tdb": tdb, "tr": tdb, "rh": rh}
        return two_nodes_gagge(**all_params)  # Assuming 'tsens' is a key in the result

    plotter = ComfortPlotter(use_plotly=kwargs.pop("use_plotly", False))
    return plotter.plot_comfort_contours(
        comfort_model=two_nodes_func,
        x_var="tdb",
        y_var="rh",
        x_range=(20, 50),
        y_range=(0, 100),
        title="Two-Node Model (Gagge) Contours",
        **kwargs,
    )


if __name__ == "__main__":
    import numpy as np

    from pythermalcomfort.models import pmv_ppd_iso, utci

    number_points = 1000
    # Example 1: Plot hourly PMV data
    hourly_data = {
        "ta": np.random.uniform(
            18, 30, number_points
        ),  # number_points hours of temperature data
        "rh": np.random.uniform(
            30, 70, number_points
        ),  # number_points hours of humidity data
    }

    # Calculate PMV values
    pmv_results = []
    utci_results = []
    for i in range(number_points):
        result = pmv_ppd_iso(
            tdb=hourly_data["ta"][i],
            rh=hourly_data["rh"][i],
            tr=hourly_data["ta"][i],
            vr=0.1,
            met=1.2,
            clo=0.5,
        )
        pmv_results.append(result["pmv"])
        utci_results.append(
            utci(
                tdb=hourly_data["ta"][i],
                tr=hourly_data["ta"][i],
                rh=hourly_data["rh"][i],
                v=3,
            ).utci
        )

    hourly_data["pmv"] = pmv_results
    hourly_data["utci"] = utci_results

    # Plot the results
    fig = plot_pmv_hourly(hourly_data, plot_type="scatter", use_plotly=True)
    fig.show()

    # Plot the results
    fig = plot_utci_hourly(hourly_data, plot_type="scatter", use_plotly=True)
    fig.show()

    # Example 2: Plot PMV contours
    contour_fig = plot_pmv_contours(
        # fixed_params={"v": 0.1, "met": 1.6, "clo": 0.7, "tr": 25}
    )
    contour_fig.show()

    contour_fig = plot_utci_contours(
        # fixed_params={"v": 0.1, "met": 1.2, "clo": 0.7, "tr": 25}
    )
    contour_fig.show()

    contour_fig = plot_heat_stress_index_contours(
        # fixed_params={"v": 0.1, "met": 1.2, "clo": 0.7, "tr": 25}
    )
    contour_fig.show()

    contour_fig = plot_two_nodes_gagge_contours(
        fixed_params={"v": 0.1, "met": 1.2, "clo": 0.3, "tr": 25}, comfort_var="disc"
    )
    contour_fig.show()
