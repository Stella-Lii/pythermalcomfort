import numpy as np
import matplotlib.pyplot as plt
from typing import Sequence, Tuple, Optional, Dict
from pythermalcomfort.models import set_tmp


def compute_set_grid(
    tdb_range: Tuple[float, float] = (15, 40),
    rh_range: Tuple[float, float] = (20, 90),
    nx: int = 200,
    ny: int = 200,
    fixed_params: Optional[Dict] = None,
    position: str = "standing",
):
    """Compute SET field on a regular grid"""
    xv = np.linspace(*tdb_range, nx)
    yv = np.linspace(*rh_range, ny)
    X, Y = np.meshgrid(xv, yv)

    # Default fixed parameters
    default_params = dict(
        tr=25.0, v=0.15, met=1.2, clo=0.5,
        wme=0.0, body_surface_area=1.8258, p_atm=101325.0
    )
    
    # Merge default and user parameters
    if fixed_params:
        default_params.update(fixed_params)
    
    fixed = default_params

    N = X.size
    args = {k: np.full(N, float(v)) for k, v in fixed.items() if k != "position"}
    args["position"] = np.array([position]*N, dtype=object)
    args["tdb"] = X.ravel().astype(float)
    args["rh"]  = Y.ravel().astype(float)

    res = set_tmp(
        **args, round_output=False, limit_inputs=True
    )
    Z = np.asarray(res.set, dtype=float).reshape(Y.shape)
    return X, Y, Z


def _check_thresholds_labels(thresholds, labels):
    """Validate thresholds and labels"""
    thr = np.asarray(thresholds, dtype=float)
    if thr.ndim != 1 or thr.size == 0:
        raise ValueError("thresholds must be a 1-D array with at least 1 value.")
    if np.any(np.diff(np.sort(thr)) <= 0):
        raise ValueError("thresholds must be strictly increasing, e.g. (22,24,26).")
    if labels is not None and len(labels) != len(thr) + 1:
        raise ValueError("labels length must be thresholds + 1.")
    return np.sort(thr)


def plot_set_bands(
    thresholds=(22, 24, 26, 28, 30),
    labels=None,
    colors=None,
    tdb_range=(15, 40), rh_range=(20, 90),
    nx=240, ny=240,
    fixed=None, position="standing",
    scatter=None, scatter_sets=None,
    title="SET Thermal Comfort",
    figsize=(12, 7),
    # Support direct parameter override
    met=None, clo=None, tr=None, v=None, rh_fixed=None, wme=None, body_surface_area=None, p_atm=None
):
    # Validate thresholds and labels
    thr = _check_thresholds_labels(thresholds, labels)
    n_bands = len(thr) + 1

    # Default labels/colors and ensure length match
    if labels is None:
        labels = ["Cold", "Cool", "Neutral", "Warm", "Hot", "Very Hot"][:n_bands]
    if colors is None:
        # Use clearer colors: dark blue, light blue, light green, light yellow, orange, dark red
        colors = ["#08519c", "#3182bd", "#74c476", "#feb24c", "#fd8d3c", "#d7301f"][:n_bands]
    else:
        colors = list(colors)[:n_bands]

    # 1) Compute SET field
    # Handle direct parameters, build fixed dictionary
    if fixed is None:
        fixed = {}
    
    # Support direct parameter override
    if met is not None:
        fixed['met'] = met
    if clo is not None:
        fixed['clo'] = clo
    if tr is not None:
        fixed['tr'] = tr
    if v is not None:
        fixed['v'] = v
    if rh_fixed is not None:
        fixed['rh'] = rh_fixed
    if wme is not None:
        fixed['wme'] = wme
    if body_surface_area is not None:
        fixed['body_surface_area'] = body_surface_area
    if p_atm is not None:
        fixed['p_atm'] = p_atm
    
    X, Y, Z = compute_set_grid(tdb_range, rh_range, nx, ny, fixed_params=fixed, position=position)
    Zm = np.ma.masked_invalid(Z)

    # 2) Discrete levels (add small epsilon at both ends to ensure boundary data is colored)
    zmin = float(np.nanmin(Z))
    zmax = float(np.nanmax(Z))
    eps_low  = max(1e-6, 0.02 * (thr[1] - thr[0]) if len(thr) > 1 else 0.2)
    eps_high = max(1e-6, 0.02 * (thr[-1] - thr[-2]) if len(thr) > 2 else 0.2)
    levels = np.concatenate(([min(zmin, thr[0]) - eps_low], thr, [max(zmax, thr[-1]) + eps_high]))

    fig, ax = plt.subplots(figsize=figsize)

    # 3) Use "discrete color direct assignment" instead of cmap to avoid single color sampling
    cf = ax.contourf(
        X, Y, Zm,
        levels=levels,
        colors=colors,
        antialiased=True,
        extend="both",
        alpha=0.85  # Slightly reduce transparency to make colors more prominent
    )

    # 4) Threshold contour lines (black) + labels
    cl = ax.contour(
        X, Y, Zm,
        levels=thr,
        colors="k",
        linewidths=1.4
    )
    ax.clabel(cl, fmt=lambda v: f"SET={v:.1f}°C", inline=True, fontsize=10)

    # 5) Legend (custom legend with segment colors instead of colorbar)
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=colors[i], edgecolor="none", label=labels[i]) for i in range(n_bands)]
    leg = ax.legend(handles=handles, loc="upper left", frameon=False, title="Bands", ncol=1)

    # 6) Optional: overlay observation points
    if scatter is not None:
        # Support pandas DataFrame
        if hasattr(scatter, 'columns') and 'tdb' in scatter.columns and 'rh' in scatter.columns:
            scatter_data = scatter[['tdb', 'rh']].values
        else:
            scatter_data = np.asarray(scatter)
            
        if scatter_sets is None:
            ax.scatter(scatter_data[:, 0], scatter_data[:, 1], c="k", s=22, alpha=0.8,
                       edgecolors="white", linewidths=0.4)
        else:
            sc = ax.scatter(scatter_data[:, 0], scatter_data[:, 1], c=scatter_sets,
                            cmap="viridis", s=24, alpha=0.9,
                            edgecolors="white", linewidths=0.4)
            fig.colorbar(sc, ax=ax, label="SET (°C)")

    # 7) Axes and layout
    ax.set(xlim=tdb_range, ylim=rh_range,
           xlabel="Dry Bulb Temperature (°C)",
           ylabel="Relative Humidity (%)")
    ax.set_title(title, fontweight="bold")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    return fig, ax


if __name__ == "__main__":
    # Generate basic version
    fig, ax = plot_set_bands()
    
    plt.show()