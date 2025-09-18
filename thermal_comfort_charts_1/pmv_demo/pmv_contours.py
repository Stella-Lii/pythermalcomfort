import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import Enum
from functools import lru_cache
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch
from pydantic import BaseModel, field_validator, model_validator
from scipy.interpolate import UnivariateSpline, make_interp_spline
from scipy.ndimage import gaussian_filter1d

# Mandatory dependency: ensure "scipy" is in requirements.txt
from scipy.optimize import brentq
from scipy.signal import savgol_filter

_RH_SAMPLES = 50
_TEMP_SCAN_POINTS = 120
TR_KEY = "tr"  # Avoid hardcoding "tr"
ModelFunc = Callable[..., Any]

# ---------- Threshold utilities (simple & maintainable) ----------

Number = int | float
ThresholdsLike = tuple[Number, Number] | Sequence[Number] | None


def _is_finite_number(x: Any) -> bool:
    if isinstance(x, bool):
        return False
    if isinstance(x, int | float):
        return math.isfinite(float(x))
    return False


def check_thresholds(thresholds: Any) -> bool:
    if isinstance(thresholds, tuple):
        return len(thresholds) == 2 and all(_is_finite_number(v) for v in thresholds)
    if isinstance(thresholds, Sequence) and not isinstance(thresholds, str | bytes):
        return len(thresholds) >= 1 and all(_is_finite_number(v) for v in thresholds)
    return False


def normalize_thresholds(
    thresholds: ThresholdsLike,
    *,
    sort_values: bool = True,
) -> list[float]:
    if thresholds is None:
        raise ValueError("`thresholds` is required (tuple(lo,hi) or non-empty list).")

    if isinstance(thresholds, tuple):
        if len(thresholds) != 2:
            raise ValueError("Tuple thresholds must be (lo, hi).")
        seq = thresholds
    elif isinstance(thresholds, Sequence) and not isinstance(thresholds, str | bytes):
        if len(thresholds) < 1:
            raise ValueError("List/sequence thresholds must have at least one value.")
        seq = thresholds
    else:
        raise ValueError("Thresholds must be tuple(lo,hi) or non-empty list/sequence.")

    values = []
    for v in seq:
        if not _is_finite_number(v):
            raise ValueError("All thresholds must be finite numbers.")
        values.append(float(v))

    if sort_values:
        values.sort()

    for i in range(1, len(values)):
        if values[i] <= values[i - 1]:
            msg = f"Thresholds must be strictly increasing with no duplicates. Got {values[i - 1]:g}, {values[i]:g}."
            raise ValueError(msg)
    return values


# ---------- Enums and Constants ----------


class ModelType(Enum):
    PMV = "pmv"
    SET = "set"


class FillMode(Enum):
    BANDS = "bands"
    CONTOUR = "contour"


# Module constants for convenience
BANDS = FillMode.BANDS
CONTOUR = FillMode.CONTOUR


# ---------- Centralized defaults ----------


@dataclass(frozen=True)
class ModelTypeInfo:
    """
    Information container for thermal comfort model type configurations.

    Attributes:
        default_thresholds: Default comfort threshold values (e.g., [-0.5, 0.5] for PMV)
        default_t_range: Default temperature range (min, max) in °C
        default_rh_range: Default relative humidity range (min, max) in %
    """
    default_thresholds: list[float]
    default_t_range: tuple[float, float]
    default_rh_range: tuple[float, float]


class ModelDefaults:
    """
    Centralized repository for thermal comfort model default configurations.

    Provides access to default parameters for PMV and SET models.
    Use get(model_type) to retrieve defaults for a specific model.
    """
    TABLE: dict[ModelType, ModelTypeInfo] = {
        ModelType.PMV: ModelTypeInfo(
            default_thresholds=[-0.5, 0.5],
            default_t_range=(18.0, 36.0),
            default_rh_range=(0.0, 100.0),
        ),
        ModelType.SET: ModelTypeInfo(
            default_thresholds=[22, 24, 26, 28, 32],
            default_t_range=(15.0, 40.0),
            default_rh_range=(40.0, 90.0),
        ),
    }

    @classmethod
    def get(cls, mt: ModelType) -> ModelTypeInfo | None:
        """Retrieve default configuration for a specific model type."""
        return cls.TABLE.get(mt)


# ---------- ChartConfig with Pydantic ----------


class ChartConfig(BaseModel):
    """
    Configuration class for thermal comfort chart generation.

    IMPORTANT: Model Thresholds vs Plotting Ranges - Key Distinction:

    1. Model Thresholds (thresholds): Define comfort zone boundaries
       - These are the actual comfort metric values that determine comfort zones
       - PMV: [-0.5, 0.5] = comfortable, [-1, -0.5] = slightly cool, etc.
       - SET: [22, 26] = comfortable, [26, 30] = warm, etc.
       - These values determine WHERE comfort zones appear in the plot

    2. Plotting Ranges (t_range, rh_range): Define chart display boundaries
       - These are the temperature and humidity ranges shown on the chart axes
       - They determine HOW MUCH of the environmental space to display
       - Can be much wider than actual comfort zones
       - Example: Show 15-40°C range but only highlight 20-26°C comfort zone


    Required: model_func, model_params, model_type

    Defaults (auto-applied if not specified):
    - PMV: thresholds=[-0.5, 0.5], t_range=(18, 36), rh_range=(0, 100)
    - SET: thresholds=[22, 24, 26, 28, 32], t_range=(15, 40), rh_range=(40, 90)

    Optional: figsize=(8, 6), alpha=0.85, fill_mode="bands", show_legend=True

    Example:
        # Basic PMV chart with defaults
        config = ChartConfig(
            model_func=pmv_ppd_iso,
            model_params={"met": 1.2, "clo": 0.5, "v": 0.1},
            model_type=ModelType.PMV
        )

        # Custom SET chart showing thresholds vs ranges distinction
        config = ChartConfig(
            model_func=set_tmp,
            model_params={"met": 1.0, "clo": 0.3, "v": 0.2, "tr": 25.0},
            model_type=ModelType.SET,
            thresholds=[22, 24, 26, 28],  # Comfort zone boundaries
            t_range=(10, 35),             # Chart display range (wider)
            rh_range=(20, 80),            # Chart display range (narrower)
            figsize=(10, 8)
        )
    """
    model_func: ModelFunc
    model_params: dict[str, Any]
    model_type: ModelType

    thresholds: tuple[float, float] | list[float] | None = None
    t_range: tuple[float, float] | None = None
    rh_range: tuple[float, float] | None = None

    threshold_labels: list[str] | None = None
    palette: list[str] | None = None
    dpi: int | None = None
    figsize: tuple[int, int] = (8, 6)
    alpha: float = 0.85
    fill_mode: FillMode | str = BANDS
    save_path: str | None = None
    show_legend: bool = True

    class Config:
        arbitrary_types_allowed = True

    @model_validator(mode="before")
    @classmethod
    def _apply_model_defaults(cls, values: dict[str, Any]) -> dict[str, Any]:
        mt = values.get("model_type")
        info = ModelDefaults.get(mt)
        if info:
            values.setdefault("thresholds", info.default_thresholds)
            values.setdefault("t_range", info.default_t_range)
            values.setdefault("rh_range", info.default_rh_range)
        return values

    @field_validator("fill_mode", mode="before")
    @classmethod
    def _coerce_fill_mode(cls, v):
        if isinstance(v, FillMode):
            return v
        if isinstance(v, str):
            v = v.strip().lower()
            return FillMode.BANDS if v == "bands" else FillMode.CONTOUR
        return v

    @field_validator("t_range", "rh_range")
    @classmethod
    def _validate_ranges(cls, rng, info):
        if not (isinstance(rng, tuple | list) and len(rng) == 2):
            msg = f"`{info.field_name}` must be (lo, hi)"
            raise ValueError(msg)
        lo, hi = float(rng[0]), float(rng[1])
        if not (math.isfinite(lo) and math.isfinite(hi)):
            msg = f"`{info.field_name}` must be finite"
            raise ValueError(msg)
        if lo >= hi:
            msg = f"`{info.field_name}` must be strictly increasing"
            raise ValueError(msg)
        if info.field_name == "rh_range" and not (0.0 <= lo < hi <= 100.0):
            raise ValueError("`rh_range` must lie within [0,100]")
        return (lo, hi)

    @model_validator(mode="after")
    def _normalize_thresholds(self):
        thr = self.thresholds
        if thr is None:
            raise ValueError("`thresholds` is required")
        if not check_thresholds(thr):
            raise ValueError("Invalid thresholds")
        self.thresholds = normalize_thresholds(thr, sort_values=True)
        return self


# ---------- Numerical utilities ----------


def _bracket_root(f, grid: np.ndarray) -> tuple[float | None, float | None]:
    vals = np.array([f(x) for x in grid])
    sgn = np.sign(vals)
    idx = np.where(sgn[:-1] * sgn[1:] <= 0)[0]
    if idx.size == 0:
        return None, None
    j = int(idx[0])
    return float(grid[j]), float(grid[j + 1])


def _root_solve(f, a: float, b: float, tol: float = 1e-6) -> float:
    try:
        return float(brentq(f, a, b, xtol=tol, rtol=tol, maxiter=200))
    except Exception:
        lo, hi = a, b
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            fm = f(mid)
            if np.isnan(fm) or abs(fm) < tol or abs(hi - lo) < tol:
                return float(mid)
            if f(lo) * fm <= 0:
                hi = mid
            else:
                lo = mid
        return float(0.5 * (lo + hi))


def _apply_savgol(y: np.ndarray) -> np.ndarray:
    if len(y) >= 7:
        window_length = min(7, len(y) if len(y) % 2 == 1 else len(y) - 1)
        return savgol_filter(y, window_length, 3)
    return y


def _apply_spline(x: np.ndarray, y: np.ndarray, dense_x: np.ndarray) -> np.ndarray:
    try:
        spl = make_interp_spline(x, y, k=3)
        return spl(dense_x)
    except Exception:
        spline = UnivariateSpline(x, y, s=0.01)
        return spline(dense_x)


def _apply_gaussian(y: np.ndarray) -> np.ndarray:
    return gaussian_filter1d(y, sigma=0.1)


def _smooth_curves(curves, rh_vec):
    smoothed = []
    dense_rh = np.linspace(rh_vec[0], rh_vec[-1], len(rh_vec) * 20)
    for curve in curves:
        mask = np.isfinite(curve)
        if np.sum(mask) >= 6:
            x, y = rh_vec[mask], _apply_savgol(curve[mask])
            dense_y = _apply_gaussian(_apply_spline(x, y, dense_rh))
            smoothed.append(dense_y)
        else:
            smoothed.append(np.full_like(dense_rh, np.nan))
    return smoothed, dense_rh


# ---------- Evaluator builder ----------


def _build_metric_eval(
    model_func: ModelFunc, model_type: ModelType, model_params: dict[str, Any]
):
    user_params = dict(model_params or {})
    if model_type == ModelType.PMV:
        defaults = {
            TR_KEY: None,
            "vr": 0.1,
            "met": 1.2,
            "clo": 0.5,
            "wme": 0.0,
            "limit_inputs": False,
        }
        if "v" in user_params and "vr" not in user_params:
            user_params["vr"] = user_params.pop("v")
    else:
        defaults = {
            TR_KEY: 25.0,
            "v": 0.15,
            "met": 1.2,
            "clo": 0.5,
            "wme": 0.0,
            "round_output": False,
        }
        if "vr" in user_params and "v" not in user_params:
            user_params["v"] = user_params.pop("vr")
    base_params = {**defaults, **user_params}

    def _extract_metric(res: Any) -> float:
        key = model_type.value
        if isinstance(res, dict) and key in res:
            return float(res[key])
        if hasattr(res, key):
            return float(getattr(res, key))
        if isinstance(res, int | float):
            return float(res)
        raise ValueError("Model output missing metric")

    def _base_eval(ta: float, rh: float) -> float:
        params = dict(base_params)
        if params.get(TR_KEY) is None:
            params[TR_KEY] = float(ta)
        res = model_func(tdb=float(ta), rh=float(rh), **params)
        return _extract_metric(res)

    @lru_cache(maxsize=200_000)
    def _cached(ta_r: float, rh_r: float) -> float:
        return _base_eval(round(ta_r, 3), round(rh_r, 3))

    return lambda ta, rh: _cached(float(ta), float(rh))


# ---------- Core computation & plotting ----------


def _compute_comfort_curves(config: ChartConfig):
    rh_vec = np.linspace(config.rh_range[0], config.rh_range[1], _RH_SAMPLES)
    scan_T = np.linspace(config.t_range[0], config.t_range[1], _TEMP_SCAN_POINTS)

    eval_fn = _build_metric_eval(
        config.model_func, config.model_type, config.model_params
    )
    thr_list = list(config.thresholds)

    curves = []
    for thr in thr_list:
        Ts = np.full_like(rh_vec, np.nan, dtype=float)
        for i, rh in enumerate(rh_vec):

            def g(t, rh_val=rh, thr_val=thr):
                return eval_fn(float(t), float(rh_val)) - thr_val

            a, b = _bracket_root(g, scan_T)
            if a is not None:
                Ts[i] = _root_solve(g, a, b)
        curves.append(Ts)

    curves, rh_vec = _smooth_curves(curves, rh_vec)
    return curves, rh_vec, thr_list


def draw_t_rh(ax, config: ChartConfig | dict[str, Any]):
    if isinstance(config, dict):
        config = ChartConfig(**config)

    curves, rh_vec, thr_list = _compute_comfort_curves(config)

    cmap = plt.get_cmap("tab10") if config.palette is None else None
    band_colors = (
        [cmap(i % 10) for i in range(len(thr_list) + 1)] if cmap else config.palette
    )

    if config.fill_mode == FillMode.BANDS:
        t_lo, t_hi = config.t_range
        left_const = np.full_like(rh_vec, t_lo)
        mask = np.isfinite(curves[0])
        if mask.any():
            ax.fill_betweenx(
                rh_vec[mask],
                left_const[mask],
                curves[0][mask],
                color=band_colors[0],
                alpha=config.alpha,
                linewidth=0,
            )
        for i in range(len(curves) - 1):
            mask = np.isfinite(curves[i]) & np.isfinite(curves[i + 1])
            if mask.any():
                ax.fill_betweenx(
                    rh_vec[mask],
                    curves[i][mask],
                    curves[i + 1][mask],
                    color=band_colors[i + 1],
                    alpha=config.alpha,
                    linewidth=0,
                )
        mask = np.isfinite(curves[-1])
        if mask.any():
            right_const = np.full_like(rh_vec, t_hi)
            ax.fill_betweenx(
                rh_vec[mask],
                curves[-1][mask],
                right_const[mask],
                color=band_colors[-1],
                alpha=config.alpha,
                linewidth=0,
            )

    for curve in curves:
        mask = np.isfinite(curve)
        if mask.any():
            ax.plot(curve[mask], rh_vec[mask], color="black", linewidth=1)

    if config.show_legend:
        handles = [
            Patch(
                color=band_colors[i],
                label=str(thr_list[i - 1]) if i > 0 else f"< {thr_list[0]}",
            )
            for i in range(len(thr_list) + 1)
        ]
        ax.legend(handles=handles, loc="best")

    return ax


def plot_t_rh_chart(config: ChartConfig | dict[str, Any]):
    """
    Generate a thermal comfort chart showing comfort zones as a function of temperature and humidity.

    Args:
        config: ChartConfig object or dictionary with model_func, model_params, model_type
               and optional thresholds, t_range, rh_range, figsize, etc.

    Returns:
        tuple[Figure, Axes]: matplotlib Figure and Axes objects

    Example:
        config = ChartConfig(
            model_func=pmv_ppd_iso,
            model_params={"met": 1.2, "clo": 0.5, "v": 0.1},
            model_type=ModelType.PMV
        )
        fig, ax = plot_t_rh_chart(config)
    """
    if isinstance(config, dict):
        figsize = config.get("figsize", (8, 6))
        dpi = config.get("dpi", None)
    else:
        figsize = config.figsize
        dpi = config.dpi

    fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
    draw_t_rh(ax, config)

    if isinstance(config, ChartConfig) and config.save_path:
        fig.savefig(config.save_path, dpi=config.dpi or 150)

    return fig, ax
