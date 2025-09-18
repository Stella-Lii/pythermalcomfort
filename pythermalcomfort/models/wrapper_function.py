# -*- coding: utf-8 -*-
"""
Reusable thermal-comfort plotting utilities (robust version)

- 兼容多版本 pythermalcomfort 的函数签名与返回格式
- 若计算结果全为 NaN，会给出明确报错，避免 contourf 崩溃
"""

from __future__ import annotations
from typing import Tuple, Optional, Dict, Callable, Sequence, Any, Literal
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import plotly.express as px
import plotly.graph_objects as go

# ---- Try import metrics from pythermalcomfort (不同版本命名可能不同) ----
try:
    from pythermalcomfort.models import set_tmp as _set_tmp
except Exception:
    _set_tmp = None

try:
    from pythermalcomfort.models import pmv_ppd as _pmv_ppd
except Exception:
    _pmv_ppd = None

try:
    from pythermalcomfort.models import heat_index as _heat_index
except Exception:
    _heat_index = None

_oper_temp_funcs = []
try:
    from pythermalcomfort.models import op_temp as _op_temp_m
    _oper_temp_funcs.append(_op_temp_m)
except Exception:
    pass
try:
    from pythermalcomfort.utilities import op_temp as _op_temp_u
    _oper_temp_funcs.append(_op_temp_u)
except Exception:
    pass

# --------------------------- 默认阈值/标签/颜色 ---------------------------
_DEFAULT_THRESHOLDS: Dict[str, Tuple[float, ...]] = {
    "SET": (22, 24, 26, 28, 30),
    "PMV": (-1.5, -0.5, 0.5, 1.5),
    "HI":  (27, 32, 41, 54),
    "TO":  (22, 24, 26, 28)
}
_DEFAULT_LABELS = ["Cold", "Cool", "Neutral", "Warm", "Hot", "Very Hot"]
_DEFAULT_COLORS = ["#08519c", "#3182bd", "#74c476", "#feb24c", "#fd8d3c", "#d7301f"]

# ------------------------------ 网格生成 ------------------------------
def make_grid(
    tdb_range: Tuple[float, float] = (15.0, 40.0),
    rh_range: Tuple[float, float] = (20.0, 90.0),
    nx: int = 240,
    ny: int = 240,
) -> Tuple[np.ndarray, np.ndarray]:
    xv = np.linspace(*tdb_range, nx)
    yv = np.linspace(*rh_range, ny)
    X, Y = np.meshgrid(xv, yv)
    return X, Y

# --------------------------- 计算器（稳健版） ---------------------------
def _as_float_res(res: Any, *keys: str) -> float:
    """将 pythermalcomfort 返回（dict / 对象 / 标量）转为 float。"""
    # dict
    if isinstance(res, dict):
        for k in keys:
            if k in res and res[k] is not None:
                return float(res[k])
        # 有些版本会直接返回标量在 dict['result'] 或类似
        for v in res.values():
            try:
                return float(v)
            except Exception:
                continue
        raise RuntimeError("Unexpected dict return without expected keys.")
    # 对象
    for k in keys:
        try:
            val = getattr(res, k)
            return float(val)
        except Exception:
            continue
    # 纯标量
    try:
        return float(res)
    except Exception as e:
        raise RuntimeError(f"Cannot convert return to float: {e}")

def _calc_set(tdb: float, rh: float, tr: float, v: float, met: float, clo: float, **kwargs) -> float:
    if _set_tmp is None:
        raise RuntimeError("pythermalcomfort.models.set_tmp 不可用，请安装/升级 pythermalcomfort。")
    # 多路尝试：带 position/limit_inputs -> 不带 -> 改参数名
    last_err = None
    for attempt in (
        dict(tdb=tdb, tr=tr, v=v, rh=rh, met=met, clo=clo,
             position=kwargs.get("position", "standing"),
             round_output=False, limit_inputs=True),
        dict(tdb=tdb, tr=tr, v=v, rh=rh, met=met, clo=clo, round_output=False),
        dict(tdb=tdb, tr=tr, v=v, rh=rh, met=met, clo=clo),
    ):
        try:
            res = _set_tmp(**attempt)
            return _as_float_res(res, "set")
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError(f"SET 计算失败，请检查 pythermalcomfort 版本或参数。最后错误：{last_err}")

def _calc_pmv(tdb: float, rh: float, tr: float, v: float, met: float, clo: float, **kwargs) -> float:
    if _pmv_ppd is None:
        raise RuntimeError("pythermalcomfort.models.pmv_ppd 不可用，请安装/升级 pythermalcomfort。")
    last_err = None
    for attempt in (
        dict(tdb=tdb, tr=tr, vr=v, rh=rh, met=met, clo=clo, round_output=False),
        dict(tdb=tdb, tr=tr, v=v,  rh=rh, met=met, clo=clo, round_output=False),
        dict(tdb=tdb, tr=tr, vr=v, rh=rh, met=met, clo=clo),
        dict(tdb=tdb, tr=tr, v=v,  rh=rh, met=met, clo=clo),
    ):
        try:
            res = _pmv_ppd(**attempt)
            return _as_float_res(res, "pmv")
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError(f"PMV 计算失败，请检查 pythermalcomfort 版本或参数。最后错误：{last_err}")

def _calc_hi(tdb: float, rh: float, tr: float, v: float, met: float, clo: float, **kwargs) -> float:
    if _heat_index is None:
        raise RuntimeError("pythermalcomfort.models.heat_index 不可用，请安装/升级 pythermalcomfort。")
    last_err = None
    for attempt in (
        dict(tdb=tdb, rh=rh, units=kwargs.get("units", "SI")),
        dict(tdb=tdb, rh=rh),
    ):
        try:
            res = _heat_index(**attempt)
            # 常见 key: "hi"
            return _as_float_res(res, "hi", "heat_index", "value")
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError(f"Heat Index 计算失败，请检查版本或参数。最后错误：{last_err}")

def _calc_to(tdb: float, rh: float, tr: float, v: float, met: float, clo: float, **kwargs) -> float:
    if not _oper_temp_funcs:
        raise RuntimeError("未找到 operative temperature 计算函数（op_temp）。请检查 pythermalcomfort 版本。")
    last_err = None
    for fn in _oper_temp_funcs:
        for attempt in (
            dict(tdb=tdb, tr=tr, v=v),
            dict(tdb=tdb, tr=tr, vr=v),
        ):
            try:
                res = fn(**attempt)
                return _as_float_res(res, "op", "to", "value")
            except Exception as e:
                last_err = e
                continue
    raise RuntimeError(f"Operative Temperature 计算失败。最后错误：{last_err}")

_METRIC_CALC: Dict[str, Callable[..., float]] = {
    "SET": _calc_set,
    "PMV": _calc_pmv,
    "HI":  _calc_hi,
    "TO":  _calc_to,
}

# --------------------------- 批量计算（矢量化） ---------------------------
def compute_metric_field(
    metric: Literal["SET", "PMV", "HI", "TO"] = "SET",
    X: Optional[np.ndarray] = None,
    Y: Optional[np.ndarray] = None,
    tdb_range: Tuple[float, float] = (15.0, 40.0),
    rh_range: Tuple[float, float] = (20.0, 90.0),
    nx: int = 240, ny: int = 240,
    fixed: Optional[Dict[str, Any]] = None,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    if X is None or Y is None:
        X, Y = make_grid(tdb_range, rh_range, nx, ny)

    default_params = dict(tr=25.0, v=0.15, met=1.2, clo=0.5,
                          wme=0.0, body_surface_area=1.8258, p_atm=101325.0,
                          position="standing")
    if fixed:
        default_params.update(fixed)

    tr = float(default_params.get("tr", 25.0))
    v  = float(default_params.get("v", 0.15))
    met= float(default_params.get("met", 1.2))
    clo= float(default_params.get("clo", 0.5))

    calc = _METRIC_CALC.get(metric.upper())
    if calc is None:
        raise ValueError(f"Unsupported metric '{metric}'. Use one of {list(_METRIC_CALC.keys())}.")

    Z = np.empty_like(X, dtype=float)
    it = np.nditer(X, flags=["multi_index"])
    while not it.finished:
        i, j = it.multi_index
        tdb_ij = float(X[i, j]); rh_ij = float(Y[i, j])
        try:
            Z[i, j] = calc(tdb_ij, rh_ij, tr, v, met, clo, **default_params)
        except Exception:
            Z[i, j] = np.nan
        it.iternext()
    return X, Y, Z

# --------------------------- 阈值/标签校验 ---------------------------
def _check_thresholds_labels(
    thresholds: Sequence[float] | None,
    labels: Sequence[str] | None,
    n_default_labels: int
) -> Tuple[np.ndarray, Sequence[str]]:
    if thresholds is None:
        raise ValueError("Internal: thresholds should not be None here.")
    thr = np.asarray(thresholds, dtype=float)
    if thr.ndim != 1 or thr.size == 0:
        raise ValueError("thresholds must be a 1-D array with at least 1 value.")
    thr_sorted = np.sort(thr)
    if np.any(np.diff(thr_sorted) <= 0):
        raise ValueError("thresholds must be strictly increasing, e.g. (22,24,26).")
    n_bands = len(thr_sorted) + 1
    if labels is None:
        labels = _DEFAULT_LABELS[:n_bands]
    else:
        if len(labels) != n_bands:
            raise ValueError("labels length must be thresholds + 1.")
    return thr_sorted, labels

# --------------------------- Heatmap（Matplotlib） ---------------------------
def plot_heatmap_bands(
    X: np.ndarray, Y: np.ndarray, Z: np.ndarray,
    thresholds: Sequence[float],
    labels: Optional[Sequence[str]] = None,
    colors: Optional[Sequence[str]] = None,
    title: str = "Thermal Comfort Bands",
    figsize: Tuple[int, int] = (12, 7),
):
    # 若全 NaN，立即给出可读错误
    if not np.isfinite(Z).any():
        raise RuntimeError(
            "计算得到的网格 Z 全为 NaN。可能原因：\n"
            "1) 该 comfort 指标在你本地 pythermalcomfort 版本不可用；\n"
            "2) 函数参数名/单位不匹配；\n"
            "3) 温湿度范围超出可计算区间。\n"
            "请先尝试切换 metric、缩小范围或升级 pythermalcomfort。"
        )

    thr, labels = _check_thresholds_labels(thresholds, labels, n_default_labels=len(_DEFAULT_LABELS))
    n_bands = len(thr) + 1
    if colors is None:
        colors = _DEFAULT_COLORS[:n_bands]
    else:
        colors = list(colors)[:n_bands]

    Zm = np.ma.masked_invalid(Z)
    # 当存在 NaN，但非全 NaN 时，使用有限值的 min/max
    finite_vals = Z[np.isfinite(Z)]
    zmin = float(np.min(finite_vals))
    zmax = float(np.max(finite_vals))

    eps = 0.2 if len(thr) == 1 else max(1e-6, 0.02 * (thr[-1] - thr[0]))
    levels = np.concatenate(([min(zmin, thr[0]) - eps], thr, [max(zmax, thr[-1]) + eps]))

    fig, ax = plt.subplots(figsize=figsize)
    cf = ax.contourf(X, Y, Zm, levels=levels, colors=colors, antialiased=True, extend="both", alpha=0.87)

    cl = ax.contour(X, Y, Zm, levels=thr, colors="k", linewidths=0.8)
    ax.clabel(cl, fmt=lambda v: f"{v:.1f}", inline=True, fontsize=10)

    handles = [Patch(facecolor=colors[i], edgecolor="none", label=labels[i]) for i in range(n_bands)]
    ax.legend(handles=handles, loc="upper left", frameon=False, title="Bands", ncol=1)

    ax.set_xlabel("Dry Bulb Temperature (°C)")
    ax.set_ylabel("Relative Humidity (%)")
    ax.set_title(title, fontweight="bold")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    return fig, ax

# --------------------------- Scatter（Plotly） ---------------------------
def plot_scatter_plotly(
    data: Dict[str, Sequence[float]],
    x_var: str = "tdb",
    y_var: str = "rh",
    color_var: str = "value",
    title: str = "Thermal Comfort Scatter",
    colorbar_label: str = "Value",
    width: int = 1000, height: int = 700,
    marker_size: int = 6, marker_opacity: float = 0.85,
    **kwargs
) -> go.Figure:
    required_keys = [x_var, y_var, color_var]
    missing = [k for k in required_keys if k not in data]
    if missing:
        raise ValueError(f"Missing required data keys: {missing}")

    fig = px.scatter(
        data, x=x_var, y=y_var, color=color_var, title=title,
        labels={x_var: 'Dry Bulb Temperature (°C)', y_var: 'Relative Humidity (%)', color_var: colorbar_label},
        color_continuous_scale='viridis', **kwargs
    )
    fig.update_traces(
        hovertemplate=f"<b>{x_var.upper()}</b>: %{{x:.1f}}°C<br>"
                      f"<b>{y_var.upper()}</b>: %{{y:.1f}}%<br>"
                      f"<b>{color_var}</b>: %{{marker.color:.2f}}<extra></extra>",
        marker=dict(size=marker_size, opacity=marker_opacity, line=dict(color='white', width=0.5))
    )
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color='black'), x=0.5, xanchor='center'),
        xaxis=dict(title=dict(text='Dry Bulb Temperature (°C)', font=dict(size=14)), showgrid=True, gridwidth=1, gridcolor='white', zeroline=False),
        yaxis=dict(title=dict(text='Relative Humidity (%)', font=dict(size=14)), showgrid=True, gridwidth=1, gridcolor='white', zeroline=False),
        plot_bgcolor='#f0f8ff', paper_bgcolor='white',
        width=width, height=height, showlegend=False
    )
    fig.update_coloraxes(colorbar=dict(title=dict(text=colorbar_label, font=dict(size=14)), thickness=20, len=0.8, x=1.02, xanchor='left'))
    return fig

# --------------------------- 一键封装 ---------------------------
def plot_comfort(
    metric: Literal["SET", "PMV", "HI", "TO"] = "SET",
    plot_type: Literal["heatmap", "scatter"] = "heatmap",
    thresholds: Optional[Sequence[float]] = None,
    labels: Optional[Sequence[str]] = None,
    colors: Optional[Sequence[str]] = None,
    tdb_range: Tuple[float, float] = (15.0, 40.0),
    rh_range: Tuple[float, float] = (20.0, 90.0),
    nx: int = 240, ny: int = 240,
    fixed: Optional[Dict[str, Any]] = None,
    scatter_data: Optional[Dict[str, Sequence[float]]] = None,
    title: Optional[str] = None,
):
    metric = metric.upper()
    if thresholds is None:
        thresholds = _DEFAULT_THRESHOLDS.get(metric)
        if thresholds is None:
            raise ValueError(f"No default thresholds for metric '{metric}'. Please provide 'thresholds'.")
    if title is None:
        title = f"{metric} Thermal Comfort"

    X, Y, Z = compute_metric_field(metric=metric, tdb_range=tdb_range, rh_range=rh_range, nx=nx, ny=ny, fixed=fixed)

    if plot_type == "heatmap":
        return plot_heatmap_bands(X, Y, Z, thresholds=thresholds, labels=labels, colors=colors, title=title)

    elif plot_type == "scatter":
        if scatter_data is None:
            step_x = max(1, nx // 40); step_y = max(1, ny // 40)
            xs = X[::step_y, ::step_x].ravel()
            ys = Y[::step_y, ::step_x].ravel()
            vs = Z[::step_y, ::step_x].ravel()
            if not np.isfinite(vs).any():
                raise RuntimeError("散点示例数据全为 NaN，请确认该 metric 在本机可计算或调整参数范围。")
            scatter_data = {"tdb": xs, "rh": ys, "value": vs}
            colorbar_label = metric
        else:
            if "value" not in scatter_data:
                raise ValueError("scatter_data must include key 'value' for color.")
            colorbar_label = metric
        return plot_scatter_plotly(data=scatter_data, x_var="tdb", y_var="rh", color_var="value",
                                   title=title, colorbar_label=colorbar_label)
    else:
        raise ValueError("plot_type must be 'heatmap' or 'scatter'.")

# --------------------------- 可选示例（需要时自己运行） ---------------------------
if __name__ == "__main__":
    fig, ax = plot_comfort()
    plt.show()


