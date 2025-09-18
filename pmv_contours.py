# pmv_contours.py
# ------------------------------------------------------------
# Solver-based comfort region (brentq) with a single entry API.
# Supports PMV / UTCI / SET via a model function and value extractor.
# Now draws smoother boundary lines (spline + denser sampling)
# and nicer dashed styling (round joins/caps + longer dash pattern).
# ------------------------------------------------------------

from __future__ import annotations
from typing import Any, Callable, Dict, Optional, Tuple

import inspect
import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import brentq
from scipy.interpolate import UnivariateSpline

# Type aliases
ModelFunc = Callable[..., Any]
ValueExtractor = Callable[[Any], float]


# ----------------------- defaults & utilities -----------------------

DEFAULTS: Dict[str, object] = {
    # Physical defaults
    "met": 1.2,
    "clo": 0.5,
    "vr": 0.1,           # if only 'v' exists in the model, we auto-map vr->v
    "tr": None,          # if None and tr_match_tdb=True, use ta as tr
    "tr_match_tdb": True,
    "limit_inputs": False,

    # Domain & thresholds (note: thresholds depend on the metric)
    "t_range": (20.0, 40.0),    # °C (X-axis)
    "rh_range": (0.0, 100.0),   # %  (Y-axis)
    "thresholds": (-0.5, 0.5),  # default for PMV; override for UTCI/SET
    "rh_points": 121,           # number of RH columns to solve on
    "bracket_scan_points": 200, # internal scan to locate sign-change intervals

    # Plotting defaults
    "figsize": (7.0, 5.0),
    "dpi": 120,
    "title": "Thermal Comfort Region (solver-based boundary)",
    "show_colorbar": False,
    "metric": "pmv",

    # Style options
    "fill_color": None,         # None -> Matplotlib default cycle
    "line_color": "black",
    "line_style": "--",
    "dash_pattern": None,  # 关闭虚线样式
    "line_width": 2.0,
    "alpha": 0.6,

    # NEW for smoother/nicer boundaries
    "smooth_edges": True,
    "smooth_points": 1000,       # number of points for the smoothed curves
    "spline_s": 5e-3,           # smoothing factor (>=0)
    "spline_k": 3,              # spline order (1..5)

    # NEW line cosmetics
    "line_width": 2.0,
    "dash_pattern": (0, (9, 6)),  # (offset, on-off sequence) for dashed lines

    # Output
    "save_path": None,          # if not None -> save figure to this path
}

def _merge_defaults(kwargs: Dict[str, object]) -> Dict[str, object]:
    """Merge user kwargs with DEFAULTS and handle v→vr compatibility."""
    merged = dict(DEFAULTS)
    merged.update({k: v for k, v in kwargs.items() if v is not None})
    # Allow "v" to override or populate "vr"
    if "vr" not in merged and "v" in merged:
        merged["vr"] = merged.pop("v")
    return merged

def _auto_value_extractor(metric: str) -> ValueExtractor:
    """Return a default extractor function for a given metric label."""
    m = (metric or "pmv").lower()

    def pick(keys: Tuple[str, ...]) -> ValueExtractor:
        def _extract(res: Any) -> float:
            # dict
            if isinstance(res, dict):
                for k in keys:
                    if k in res:
                        return float(res[k])
                for k in ("pmv", "utci", "set", "set_tmp", "value"):
                    if k in res:
                        return float(res[k])
                raise KeyError(f"None of {keys} found in result dict.")
            # object with attributes
            for k in keys + ("pmv", "utci", "set", "set_tmp", "value"):
                if hasattr(res, k):
                    return float(getattr(res, k))
            # numeric
            return float(res)
        return _extract

    if m == "pmv":  return pick(("pmv",))
    if m == "utci": return pick(("utci",))
    if m in ("set", "set_tmp", "settemperature", "standard_effective_temperature"):
        return pick(("set", "set_tmp"))
    return pick(("value",))

def _call_model(model_func: ModelFunc, **kwargs):
    """
    Call the model function with only the parameters it accepts.
    If the model expects 'v' (measured air speed) but we have 'vr',
    map vr -> v automatically.
    """
    sig = inspect.signature(model_func)
    params = set(sig.parameters.keys())
    kv = dict(kwargs)
    if "v" in params and "v" not in kv and "vr" in kv:
        kv["v"] = kv["vr"]
    allowed = {k: v for k, v in kv.items() if k in params}
    return model_func(**allowed)

def _model_value(
    model_func: ModelFunc,
    extractor: ValueExtractor,
    *,
    ta: float,
    rh: float,
    tr: Optional[float],
    vr: float,
    met: float,
    clo: float,
    limit_inputs: bool,
) -> float:
    """Call the model and extract the desired metric value."""
    if tr is None:
        tr = ta
    res = _call_model(
        model_func,
        tdb=ta, tr=tr, vr=vr, rh=rh,
        met=met, clo=clo, limit_inputs=limit_inputs
    )
    return extractor(res)


# ------------------------ core: solver boundaries ------------------------

def _find_root_in_range(f, a: float, b: float, n_scan: int) -> Optional[float]:
    """
    Find a root in [a, b] by scanning sub-intervals (n_scan points) to locate
    sign-change brackets, then apply brentq on the first valid bracket.
    Returns the root or None if no sign change is found.
    """
    xs = np.linspace(a, b, n_scan)
    fs = np.array([f(x) for x in xs], dtype=float)
    sign = np.sign(fs)
    idx = np.where(sign[:-1] * sign[1:] <= 0)[0]
    for j in idx:
        x0, x1 = xs[j], xs[j + 1]
        f0, f1 = fs[j], fs[j + 1]
        if np.isfinite(f0) and np.isfinite(f1) and x0 < x1 and f0 != f1:
            try:
                return brentq(f, x0, x1)
            except Exception:
                continue
    return None

def compute_band_solved(
    *,
    model_func: ModelFunc,
    value_extractor: ValueExtractor,
    metric_name: str,
    t_bounds: Tuple[float, float],
    rh_range: Tuple[float, float],
    thresholds: Tuple[float, float],
    rh_points: int,
    bracket_scan_points: int,
    met: float,
    clo: float,
    vr: float,
    tr: Optional[float],
    tr_match_tdb: bool,
    limit_inputs: bool,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    For each RH column, solve temperatures where
    metric(ta, rh) = thresholds[0] and thresholds[1].
    Uses internal bracket scanning to handle internal roots robustly.
    Returns: rh_values, T_lower, T_upper (NaN if no crossing exists).
    """
    T_MIN, T_MAX = float(t_bounds[0]), float(t_bounds[1])
    RH_MIN, RH_MAX = float(rh_range[0]), float(rh_range[1])
    lo, hi = float(thresholds[0]), float(thresholds[1])

    rh_values = np.linspace(RH_MIN, RH_MAX, int(rh_points))
    T_lower = np.full_like(rh_values, np.nan, dtype=float)
    T_upper = np.full_like(rh_values, np.nan, dtype=float)

    for i, rh in enumerate(rh_values):
        def _diff(target: float):
            return lambda ta: (
                _model_value(
                    model_func, value_extractor,
                    ta=ta,
                    rh=float(rh),
                    tr=(ta if (tr_match_tdb and tr is None) else tr),
                    vr=float(vr),
                    met=float(met),
                    clo=float(clo),
                    limit_inputs=bool(limit_inputs),
                ) - target
            )

        f_low  = _diff(lo)
        f_high = _diff(hi)

        root_lo = _find_root_in_range(f_low,  T_MIN, T_MAX, int(bracket_scan_points))
        root_hi = _find_root_in_range(f_high, T_MIN, T_MAX, int(bracket_scan_points))

        if root_lo is not None: T_lower[i] = root_lo
        if root_hi is not None: T_upper[i] = root_hi

    return rh_values, T_lower, T_upper


# ---------------------- smoothing helper (NEW) ----------------------

def _smooth_edges_spline(
    rh_values: np.ndarray,
    temps: np.ndarray,
    *,
    smooth_points: int = 600,
    spline_s: float = 1e-3,
    spline_k: int = 3,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Return (rh_smooth, temp_smooth) using a UnivariateSpline over the valid points.
    If there are too few points for the requested spline order, fall back to raw data.
    """
    mask = np.isfinite(rh_values) & np.isfinite(temps)
    x = np.asarray(rh_values[mask], dtype=float)
    y = np.asarray(temps[mask], dtype=float)
    if x.size < max(4, spline_k + 1):
        return x, y  # not enough points; return original

    # sort by RH and remove duplicates (keep the first occurrence)
    order = np.argsort(x)
    x = x[order]
    y = y[order]
    x_unique, idx = np.unique(x, return_index=True)
    y_unique = y[idx]

    k = int(min(max(1, spline_k), max(1, x_unique.size - 1)))
    try:
        spl = UnivariateSpline(x_unique, y_unique, s=float(spline_s), k=k)
        xs = np.linspace(x_unique.min(), x_unique.max(), int(smooth_points))
        ys = spl(xs)
        return xs, ys
    except Exception:
        # fallback: return raw (already sorted/unique)
        return x_unique, y_unique


# ------------------------------ plotting ------------------------------

def plot_comfort_region(
    *,
    rh_values: np.ndarray,
    T_lower: np.ndarray,
    T_upper: np.ndarray,
    title: str,
    metric_name: str,
    thresholds: Tuple[float, float],
    figsize: Tuple[float, float],
    dpi: int,
    show_colorbar: bool = False,
    t_bounds: Tuple[float, float] = (20.0, 40.0),
    # style
    fill_color: Optional[str] = None,
    line_color: str = "black",
    line_style: str = "--",
    alpha: float = 0.6,
    # smoothing
    smooth_edges: bool = True,
    smooth_points: int = 600,
    spline_s: float = 1e-3,
    spline_k: int = 3,
    # line cosmetics
    line_width: float = 2.0,
    dash_pattern: Optional[Tuple[int, Tuple[float, ...]]] = (0, (9, 6)),
) -> Tuple[plt.Figure, plt.Axes]:
    """
    Draw the comfort region between T_lower and T_upper across RH values.
    If 'smooth_edges' is True, the two dashed black boundaries are spline-smoothed
    and drawn with round caps/joints + a longer dash pattern for a visually smoother look.
    """
    fig = plt.figure(figsize=figsize, dpi=dpi, constrained_layout=True)
    ax = fig.add_subplot(111)

    label_band = f"{metric_name.upper()} in [{thresholds[0]}, {thresholds[1]}]"

    def _draw_lines(x1, y1, x2, y2):
        # 更顺滑的虚线 + 圆角/圆端
        ls = dash_pattern if (dash_pattern is not None and line_style in ("--", "-.", ":")) else line_style
        ax.plot(x1, y1, linestyle=ls, color=line_color, linewidth=line_width,
                antialiased=True, solid_joinstyle="round", solid_capstyle="round")
        ax.plot(x2, y2, linestyle=ls, color=line_color, linewidth=line_width,
                antialiased=True, solid_joinstyle="round", solid_capstyle="round")

    mask_any = np.isfinite(T_lower) & np.isfinite(T_upper)
    if mask_any.any():
        if smooth_edges:
            # 样条平滑两条边界
            rh_lo, T_lo = _smooth_edges_spline(
                rh_values, T_lower,
                smooth_points=smooth_points, spline_s=spline_s, spline_k=spline_k
            )
            rh_hi, T_hi = _smooth_edges_spline(
                rh_values, T_upper,
                smooth_points=smooth_points, spline_s=spline_s, spline_k=spline_k
            )

            rh_min = max(rh_lo.min(), rh_hi.min())
            rh_max = min(rh_lo.max(), rh_hi.max())
            if rh_max > rh_min:
                rh_fill = np.linspace(rh_min, rh_max, int(smooth_points))

                lo_spl = UnivariateSpline(rh_lo, T_lo, s=0, k=min(3, len(rh_lo)-1))
                hi_spl = UnivariateSpline(rh_hi, T_hi, s=0, k=min(3, len(rh_hi)-1))
                T_lo_fill = lo_spl(rh_fill)
                T_hi_fill = hi_spl(rh_fill)

                ax.fill_betweenx(
                    rh_fill, T_lo_fill, T_hi_fill, alpha=float(alpha),
                    color=fill_color, label=label_band
                )
                _draw_lines(T_lo, rh_lo, T_hi, rh_hi)

                xlo = float(np.nanmin([T_lo_fill.min(), T_hi_fill.min()]))
                xhi = float(np.nanmax([T_lo_fill.max(), T_hi_fill.max()]))
            else:
                mask = mask_any
                ax.fill_betweenx(
                    rh_values[mask], T_lower[mask], T_upper[mask],
                    alpha=float(alpha), color=fill_color, label=label_band
                )
                _draw_lines(T_lower[mask], rh_values[mask], T_upper[mask], rh_values[mask])
                xlo = float(np.nanmin(np.vstack([T_lower[mask], T_upper[mask]])))
                xhi = float(np.nanmax(np.vstack([T_lower[mask], T_upper[mask]])))
        else:
            mask = mask_any
            ax.fill_betweenx(
                rh_values[mask], T_lower[mask], T_upper[mask],
                alpha=float(alpha), color=fill_color, label=label_band
            )
            _draw_lines(T_lower[mask], rh_values[mask], T_upper[mask], rh_values[mask])
            xlo = float(np.nanmin(np.vstack([T_lower[mask], T_upper[mask]])))
            xhi = float(np.nanmax(np.vstack([T_lower[mask], T_upper[mask]])))
    else:
        xlo, xhi = float(t_bounds[0]), float(t_bounds[1])
        ax.text((xlo + xhi) / 2,
                (rh_values.min() + rh_values.max()) / 2,
                f"No {metric_name.upper()} [{thresholds[0]}, {thresholds[1]}] region\n"
                "in the specified domain",
                ha="center", va="center", fontsize=10)
        ax.plot([], [], linestyle=line_style, color=line_color,
                label=f"{label_band} (none)")

    ax.set_xlim(xlo, xhi)
    ax.set_ylim(rh_values.min(), rh_values.max())
    ax.set_xlabel("Air temperature [°C]")
    ax.set_ylabel("Relative humidity [%]")
    ax.set_title(title)
    ax.grid(True)
    ax.legend(loc="best")

    if show_colorbar:
        pass  # reserved for future extension

    return fig, ax


# ------------------------------ public API ------------------------------

def plot_t_rh_chart(
    model_func: ModelFunc,
    *,
    value_extractor: Optional[ValueExtractor] = None,
    metric: str = "pmv",
    **kwargs,
) -> Tuple[plt.Figure, plt.Axes]:
    """
    Public API:
    - Accept a model function (pmv_ppd_iso / pmv_ppd_ashrae / utci / set_tmp ...).
    - Merge defaults with kwargs.
    - Compute boundaries via robust solver (scan + brentq).
    - Render the comfort region and optionally save to file.
    - Return (fig, ax).
    """
    p = _merge_defaults(kwargs)
    metric_name = str(metric or "pmv").lower()
    extractor = value_extractor or _auto_value_extractor(metric_name)

    rh_values, T_lower, T_upper = compute_band_solved(
        model_func=model_func,
        value_extractor=extractor,
        metric_name=metric_name,
        t_bounds=p["t_range"],
        rh_range=p["rh_range"],
        thresholds=p["thresholds"],
        rh_points=int(p["rh_points"]),
        bracket_scan_points=int(p["bracket_scan_points"]),
        met=float(p["met"]),
        clo=float(p["clo"]),
        vr=float(p["vr"]),
        tr=p["tr"],
        tr_match_tdb=bool(p["tr_match_tdb"]),
        limit_inputs=bool(p["limit_inputs"]),
    )

    fig, ax = plot_comfort_region(
        rh_values=rh_values,
        T_lower=T_lower,
        T_upper=T_upper,
        title=str(p["title"]),
        metric_name=metric_name,
        thresholds=p["thresholds"],
        figsize=p["figsize"],
        dpi=int(p["dpi"]),
        show_colorbar=bool(p["show_colorbar"]),
        t_bounds=p["t_range"],
        fill_color=p["fill_color"],
        line_color=p["line_color"],
        line_style=p["line_style"],
        alpha=float(p["alpha"]),
        smooth_edges=bool(p["smooth_edges"]),
        smooth_points=int(p["smooth_points"]),
        spline_s=float(p["spline_s"]),
        spline_k=int(p["spline_k"]),
        line_width=float(p["line_width"]),
        dash_pattern=p["dash_pattern"],
    )

    if p["save_path"]:
        fig.savefig(str(p["save_path"]), dpi=int(p["dpi"]), bbox_inches="tight")

    return fig, ax
