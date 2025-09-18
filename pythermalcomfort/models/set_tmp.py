from __future__ import annotations

import sys
import os
from pathlib import Path

# 自动设置 pythermalcomfort 路径
def setup_pythermalcomfort_path():
    current_script = Path(__file__).resolve()
    current_dir = current_script.parent
    
    # 向上查找项目根目录
    while current_dir != current_dir.parent:
        if (current_dir / "pythermalcomfort" / "__init__.py").exists():
            project_root = current_dir
            if str(project_root) not in sys.path:
                sys.path.insert(0, str(project_root))
            return True
        current_dir = current_dir.parent
    
    # 备用方案
    fallback_path = current_script.parent.parent
    if str(fallback_path) not in sys.path:
        sys.path.insert(0, str(fallback_path))
    return False

# 设置路径
setup_pythermalcomfort_path()

# 现在可以正常导入了
from pythermalcomfort.models import set_tmp

import numpy as np
from dataclasses import dataclass
from typing import Sequence, Tuple, Optional

# ===== 依赖于 pythermalcomfort 的导入 =====
# - 下方的 set_tmp 会调用 two_nodes_gagge 来计算 SET 数值
# - 这部分是老师提供的核心模型依赖，保持“纯计算”，不做可视化/分类逻辑
from pythermalcomfort.classes_input import SETInputs
from pythermalcomfort.classes_return import SET
from pythermalcomfort.models.two_nodes_gagge import two_nodes_gagge
from pythermalcomfort.utilities import (
    Models,
    Postures,
    _check_standard_compliance_array,
)

# 可选：绘图
# - 这里仅尝试导入 matplotlib，失败则标记为不可用（_HAS_MPL=False）
# - 注意：只是准备绘图能力，真正的“图表类型选择”在 plot_set() 中
try:
    import matplotlib.pyplot as plt
    _HAS_MPL = True
except Exception:
    _HAS_MPL = False


def set_tmp(
    tdb: float | list[float],
    tr: float | list[float],
    v: float | list[float],
    rh: float | list[float],
    met: float | list[float],
    clo: float | list[float],
    wme: float | list[float] = 0.0,
    body_surface_area: float | list[float] = 1.8258,
    p_atm: float | list[float] = 101325,
    position: str = Postures.standing.value,
    limit_inputs: bool = True,
    round_output: bool = True,
    calculate_ce: bool = False,
) -> SET:
    """Calculate the Standard Effective Temperature (SET)."""
    # 把所有输入统一转为 ndarray，支持标量/列表/数组的广播
    tdb = np.array(tdb)
    tr = np.array(tr)
    v = np.array(v)
    rh = np.array(rh)
    met = np.array(met)
    clo = np.array(clo)
    wme = np.array(wme)

    # 使用 SETInputs 做输入校验（维度/类型/范围等）
    SETInputs(
        tdb=tdb,
        tr=tr,
        v=v,
        rh=rh,
        met=met,
        clo=clo,
        wme=wme,
        body_surface_area=body_surface_area,
        p_atm=p_atm,
        position=position,
        limit_inputs=limit_inputs,
    )

    # 核心计算：调用两节点模型求 SET（不四舍五入，保留原始精度）
    set_array = two_nodes_gagge(
        tdb=tdb,
        tr=tr,
        v=v,
        rh=rh,
        met=met,
        clo=clo,
        wme=wme,
        body_surface_area=body_surface_area,
        p_atm=p_atm,
        position=position,
        calculate_ce=calculate_ce,
        round_output=False,
    ).set

    # 若 limit_inputs=True，则按标准适用范围把超界结果置为 NaN
    if limit_inputs:
        (
            tdb_valid,
            tr_valid,
            v_valid,
            met_valid,
            clo_valid,
        ) = _check_standard_compliance_array(
            standard=Models.ashrae_55_2023.value,
            tdb=tdb,
            tr=tr,
            v=v,
            met=met,
            clo=clo,
        )
        all_valid = ~(
            np.isnan(tdb_valid)
            | np.isnan(tr_valid)
            | np.isnan(v_valid)
            | np.isnan(met_valid)
            | np.isnan(clo_valid)
        )
        set_array = np.where(all_valid, set_array, np.nan)

    # 可选：统一对外输出四舍五入为 1 位小数
    if round_output:
        set_array = np.around(set_array, 1)

    # 返回 dataclass：最终的 SET 数值在 result.set 中
    return SET(set=set_array)


# ======== 新增：阈值分类 + 绘图 + 一站式封装 ========
# 说明：
# - 以下三块正对应老师的三个要求
#   （1）用户可编辑阈值 & 标签 ——> classify_set()
#   （2）用户可选图表类型 ——> plot_set()
#   （3）一站式封装（计算→分类→出图→返回对象）——> compute_classify_and_plot()


@dataclass
class SETClassified:
    # 分类后的“结果对象”容器（便于上层 UI/导出/二次处理）
    set_values: np.ndarray      # 原始 SET 数值（与输入形状一致）
    class_index: np.ndarray     # 每个点的区间编号（0..K）
    class_label: np.ndarray     # 与 set_values 同形状的文本标签（如 'cold'/'comf'/…）
    thresholds: np.ndarray      # 实际用于分类的升序阈值，例如 [23, 25, 27]
    labels: Tuple[str, ...]     # 各区间名字，长度 = len(thresholds) + 1


def classify_set(
    set_values: np.ndarray,
    thresholds: Sequence[float],
    labels: Optional[Sequence[str]] = None,
    right: bool = False,
) -> SETClassified:
    # ----------（1）用户可编辑阈值 & 标签：入口在这里 ----------
    # - thresholds/labels 都是函数参数，因此完全可由用户/前端传入
    # - 只要满足长度约束（labels 数量 = 阈值数量 + 1），即可自定义
    arr = np.asarray(set_values, dtype=float)
    thr = np.sort(np.asarray(thresholds, dtype=float))  # 自动升序，兼容用户乱序输入

    if labels is None:
        # 未提供标签时，自动生成占位名（bin0, bin1, ...）
        labels = tuple(f"bin{i}" for i in range(len(thr) + 1))
    else:
        labels = tuple(labels)
        # 关键约束：K 个阈值把数轴切成 K+1 段，因此标签数量必须 = K+1
        if len(labels) != len(thr) + 1:
            raise ValueError("len(labels) must equal len(thresholds) + 1")

    # np.digitize：按阈值把每个 SET 数值映射到区间编号（0..K）
    # right=False 表示 [t[i], t[i+1])；right=True 表示 (t[i], t[i+1]]
    idx = np.digitize(arr, thr, right=right)

    # 把区间编号映射到对应的文本标签；NaN 置为 'invalid'（便于 UI 标识无效点）
    out_labels = np.empty(arr.shape, dtype=object)
    out_labels[:] = np.array(labels, dtype=object)[idx]
    out_labels[np.isnan(arr)] = "invalid"

    # 返回一个结构化结果，包含：原值/编号/标签/阈值/标签名
    return SETClassified(
        set_values=arr,
        class_index=idx,
        class_label=out_labels,
        thresholds=thr,
        labels=labels,
    )


def plot_set(
    result: SETClassified,
    chart: str = "scatter",
    x: Optional[np.ndarray] = None,
    y: Optional[np.ndarray] = None,
    title: Optional[str] = None,
    # ---------- 改进点（1）：显式轴名称（物理量全称 + 单位） ----------
    # - 允许调用方传入完整的坐标轴名称，默认仍为 "X"/"Y"
    x_label: Optional[str] = None,
    y_label: Optional[str] = None,
    # ---------- 改进点（3）：更直观的 legend ----------
    # - 对 heatmap/scatter 等，使用 colorbar 的刻度文字直接显示 labels
    show_legend: bool = True,
    # ---------- 改进点（2）：平滑边界 ----------
    # - heatmap 分支默认用 contourf 按分类级别填色，去除“台阶感”
    use_contour_for_heatmap: bool = True,
    # ---------- 改进点（B）：色条数字 & 右上角映射 ----------
    # - numeric_colorbar=True 时，色条刻度显示 0..K 数字（不显示 cold/comf/...）
    # - 同时可在右上角加一段文字映射（0 - cold 等），更简洁明了
    numeric_colorbar: bool = True,
    show_mapping_legend: bool = True,
    legend_loc: str = "upper right",
    # ---------- 改进点（A）：边界直线 ----------
    # - show_boundaries=True 会叠加每个阈值对应的边界线
    # - boundary_mode="linear": 用最小二乘拟合直线 x = a*y + b（纯直线、无弯曲）
    # - boundary_mode="contour": 用等值线作为边界（可能略微弯曲，但贴合数据）
    # ### 改进点：关闭边界线（按你的要求默认不画）
    show_boundaries: bool = False,
    boundary_mode: str = "linear",
    boundary_kwargs: Optional[dict] = None,
):
    # ----------（2）用户可选图表类型：逻辑在这里 ----------
    # - 由 chart 参数控制：'hist' / 'scatter' / 'line' / 'heatmap'
    # - scatter/line 需要 x,y（作为自变量坐标）；hist/heatmap 不需要 x,y
    if not _HAS_MPL:
        raise RuntimeError("matplotlib 未安装或图形后端不可用，无法绘图。")

    chart = chart.lower()

    # 若未提供明确的轴标签，则回退到通用 X/Y
    x_label = x_label or "X"
    y_label = y_label or "Y"

    if chart == "hist":
        # 直方图：查看 SET 数值的分布（不需要坐标）
        plt.figure()
        plt.hist(result.set_values.ravel(), bins=30)
        plt.xlabel("SET (°C)")
        plt.ylabel("Count")
        if title: plt.title(title)
        plt.show()
        return

    if chart in ("scatter", "line"):
        # 散点/折线：需要 x,y 坐标（例如 tdb/rh 或任意自变量）
        if x is None or y is None:
            raise ValueError("scatter/line 需要提供 x 和 y")
        X = np.asarray(x)
        Y = np.asarray(y)

        plt.figure()
        if chart == "scatter":
            # 散点图按“类别编号”上色，直观展示阈值分区
            sc = plt.scatter(X, Y, c=result.class_index, s=12)
            # 颜色条
            cbar = plt.colorbar(sc)
            if numeric_colorbar:
                cbar.set_label("Class Index")
                cbar.set_ticks(range(len(result.labels)))
                # 数字色条：不设文本标签（默认就是 0..K）
            else:
                cbar.set_label("Class")
                cbar.set_ticks(range(len(result.labels)))
                cbar.set_ticklabels(list(result.labels))
        else:
            # 折线图：更适合一维曲线（例如 SET 随温度变化）
            order = np.argsort(X.ravel())
            plt.plot(X.ravel()[order], result.set_values.ravel()[order])
        plt.xlabel(x_label)
        plt.ylabel(y_label)
        if title: plt.title(title)

        # 右上角映射小盒子
        if show_mapping_legend:
            mapping_text = "\n".join(f"{i} - {lab}" for i, lab in enumerate(result.labels))
            ax = plt.gca()
            x0, y0 = (0.98, 0.98) if legend_loc == "upper right" else (0.02, 0.98)
            ha = "right" if legend_loc == "upper right" else "left"
            ax.text(
                x0, y0, mapping_text,
                transform=ax.transAxes, va="top", ha=ha,
                bbox=dict(boxstyle="round", fc="white", ec="0.7", alpha=0.8),
                fontsize=9,
            )

        plt.show()
        return

    if chart == "heatmap":
        # 热力图：要求 set_values 为 2D 网格（例如 tdb×rh 的 meshgrid 计算结果）
        if result.set_values.ndim != 2:
            raise ValueError("heatmap 需要 2D 网格的 set_values")

        # ---------- 改进点（1）：使用真实坐标范围 extent 并显示“物理量+单位”的轴名 ----------
        # - 若调用方提供了一维的 x/y（例如 tdb/rh 的取值向量），就用其 min/max 做坐标范围
        extent = None
        X_grid = None
        Y_grid = None
        if x is not None and y is not None:
            x = np.asarray(x)
            y = np.asarray(y)
            if x.ndim == 1 and y.ndim == 1:
                extent = (x.min(), x.max(), y.min(), y.max())
                # 为 contourf/边界线准备网格坐标（和 set_values 形状匹配）
                X_grid, Y_grid = np.meshgrid(x, y, indexing="xy")

        plt.figure()

        # 背景填色：contourf（更平滑）或 imshow（回退）
        n_classes = len(result.labels)
        if use_contour_for_heatmap and X_grid is not None and Y_grid is not None:
            # levels 设置在每个类别索引的“半层”之间，保证不同类别区域无混色
            levels = np.arange(-0.5, n_classes + 0.5, 1.0)
            cf = plt.contourf(
                X_grid, Y_grid, result.class_index,
                levels=levels, extend="neither"
            )
            # 色条
            cbar = plt.colorbar(cf)
        else:
            im = plt.imshow(
                result.class_index, origin="lower", aspect="auto", extent=extent
            )
            cbar = plt.colorbar(im)

        # ---------- 改进点（B）：色条用数字，右上角显示映射 ----------
        if numeric_colorbar:
            cbar.set_label("Class Index")
            cbar.set_ticks(range(n_classes))
            # 不设置 ticklabels，默认显示 0..K 数字
        else:
            cbar.set_label("Class")
            cbar.set_ticks(range(n_classes))
            cbar.set_ticklabels(list(result.labels))

        # 右上角映射小盒子
        if show_mapping_legend:
            mapping_text = "\n".join(f"{i} - {lab}" for i, lab in enumerate(result.labels))
            ax = plt.gca()
            x0, y0 = (0.98, 0.98) if legend_loc == "upper right" else (0.02, 0.98)
            ha = "right" if legend_loc == "upper right" else "left"
            ax.text(
                x0, y0, mapping_text,
                transform=ax.transAxes, va="top", ha=ha,
                bbox=dict(boxstyle="round", fc="white", ec="0.7", alpha=0.8),
                fontsize=9,
            )

        # ---------- 改进点（A）：边界直线或等值线 ----------
        # ### 改进点：默认关闭；若将 show_boundaries=True 才会绘制
        if show_boundaries and X_grid is not None and Y_grid is not None:
            boundary_kwargs = boundary_kwargs or dict(color="k", linewidth=1.5)
            if boundary_mode == "contour":
                # 用等值线绘制边界（可能略微弯曲，但与数据更贴合）
                levels = np.arange(0.5, n_classes - 0.5, 1.0)  # 0.5, 1.5, 2.5, ...
                plt.contour(X_grid, Y_grid, result.class_index,
                            levels=levels, **boundary_kwargs)
            elif boundary_mode == "linear":
                # 拟合每条阈值对应的“直线边界”：x = a*y + b
                SV = result.set_values  # shape: (len(y), len(x))
                for th in result.thresholds:
                    xs, ys = [], []
                    for i in range(len(y)):
                        row = SV[i, :]
                        if np.all(np.isnan(row)):
                            continue
                        ge = np.where(row >= th)[0]
                        if ge.size == 0:
                            continue
                        j = ge[0]
                        if j == 0:
                            x_cross = x[0]
                        else:
                            # 线性插值求穿越点
                            x0, x1 = x[j-1], x[j]
                            v0, v1 = row[j-1], row[j]
                            if np.isnan(v0) or np.isnan(v1) or v1 == v0:
                                x_cross = x1
                            else:
                                t = (th - v0) / (v1 - v0)
                                x_cross = x0 + t * (x1 - x0)
                        xs.append(x_cross); ys.append(y[i])
                    if len(xs) >= 2:
                        # 最小二乘拟合：x = a*y + b
                        a, b = np.polyfit(ys, xs, 1)
                        y_line = np.linspace(y.min(), y.max(), 200)
                        x_line = a * y_line + b
                        plt.plot(x_line, y_line, **boundary_kwargs)
            else:
                raise ValueError("boundary_mode must be 'linear' or 'contour'")

        plt.xlabel(x_label)
        plt.ylabel(y_label)
        if title: plt.title(title)
        plt.show()
        return

    # 用户传了未知的图表类型
    raise ValueError(f"Unknown chart type: {chart}")


def compute_classify_and_plot(
    *,
    tdb, tr, v, rh, met, clo,
    wme: float = 0.0,
    body_surface_area: float = 1.8258,
    p_atm: float = 101325,
    position: str = Postures.standing.value,
    limit_inputs: bool = True,
    round_output: bool = False,
    thresholds: Sequence[float] = (23.0, 25.0, 27.0),
    labels: Sequence[str] = ("cold", "comf", "warm", "hot"),
    right: bool = False,
    chart: Optional[str] = None,
    x: Optional[np.ndarray] = None,
    y: Optional[np.ndarray] = None,
    # ---------- 改进点（1/3）：把轴名称与 legend 控制也透传进来 ----------
    x_label: Optional[str] = None,
    y_label: Optional[str] = None,
    show_legend: bool = True,
    # ---------- 改进点（2）：允许控制热力图是否用 contourf 平滑边界 ----------
    use_contour_for_heatmap: bool = True,
    # ---------- 改进点（B/A）：数字色条 + 映射、小盒子 + 边界样式 ----------
    numeric_colorbar: bool = True,
    show_mapping_legend: bool = True,
    legend_loc: str = "upper right",
    # ### 改进点：关闭边界线（按你的要求默认不画）
    show_boundaries: bool = False,
    boundary_mode: str = "linear",
    boundary_kwargs: Optional[dict] = None,
):
    # ----------（3）一站式封装函数：完整流水线在这里 ----------
    # 步骤 A：调用“老师提供的核心模型” set_tmp 计算原始 SET 数值
    set_values = set_tmp(
        tdb=tdb, tr=tr, v=v, rh=rh, met=met, clo=clo,
        wme=wme, body_surface_area=body_surface_area, p_atm=p_atm,
        position=position, limit_inputs=limit_inputs, round_output=round_output,
    ).set

    # 步骤 B：用“用户可编辑”的 thresholds/labels 对 SET 做阈值分类
    result = classify_set(set_values, thresholds=thresholds, labels=labels, right=right)

    # 步骤 C：若指定了 chart，则按“用户可选图表类型”进行绘图
    #         （不想出图可传 chart=None；无论是否出图，都会返回分类结果对象）
    if chart is not None:
        plot_set(
            result,
            chart=chart,
            x=x, y=y,
            title="SET classification",
            # 透传改进项：轴标签/legend/平滑边界/色条/边界样式等
            x_label=x_label,
            y_label=y_label,
            show_legend=show_legend,
            use_contour_for_heatmap=use_contour_for_heatmap,
            numeric_colorbar=numeric_colorbar,
            show_mapping_legend=show_mapping_legend,
            legend_loc=legend_loc,
            show_boundaries=show_boundaries,     # 默认 False，不画边界线
            boundary_mode=boundary_mode,
            boundary_kwargs=boundary_kwargs,
        )

    # 步骤 D：返回结构化结果（包含 set_values / class_index / class_label / ...）
    return result


__all__ = [
    "set_tmp",
    "SETClassified",
    "classify_set",
    "plot_set",
    "compute_classify_and_plot",
]


#示例一：heatmap
if __name__ == "__main__":  # 简短示例，运行文件即可看到图
    try:
        # 示例：定义一个 tdb×rh 的二维网格（X 轴温度 18~34℃，Y 轴湿度 20~80%）
        tdb = np.linspace(18, 34, 65)   # 更细网格可视化更平滑
        rh = np.linspace(20, 80, 61)
        T, H = np.meshgrid(tdb, rh, indexing="xy")

        # 一站式调用：计算 SET → 按 [23,25,27] 分类 → 画 heatmap
        # （色条数字 + 右上角映射；“不画边界线”）
        res = compute_classify_and_plot(
            tdb=T, tr=25, v=0.1, rh=H, met=1.2, clo=0.5,
            thresholds=[23, 25, 27],
            labels=["cold", "comf", "warm", "hot"],
            chart="heatmap",
            x=tdb, y=rh,
            x_label="Dry bulb air temperature [°C]",
            y_label="Relative humidity [%]",
            numeric_colorbar=True,
            show_mapping_legend=True,
            legend_loc="upper right",
            use_contour_for_heatmap=True,
            show_boundaries=False,    # 关键：关闭分界直线
        )
        print("示例完成，返回分类 labels 形状：", res.class_label.shape)
    except Exception as e:
        print("示例运行失败：", e)


#示例 A：Scatter（按分类上色，色条显示数字 + 右上角映射）
if __name__ == "__main__":
    import numpy as np

    rng = np.random.default_rng(0)
    # 200 个随机点：X=tdb(18~34℃), Y=rh(20~80%)
    tdb_pts = rng.uniform(18, 34, size=200)
    rh_pts  = rng.uniform(20, 80, size=200)

    res = compute_classify_and_plot(
        tdb=tdb_pts, tr=25, v=0.1, rh=rh_pts, met=1.2, clo=0.5,
        thresholds=[23, 25, 27],
        labels=["cold", "comf", "warm", "hot"],
        chart="scatter",
        x=tdb_pts, y=rh_pts,
        x_label="Dry bulb air temperature [°C]",
        y_label="Relative humidity [%]",
        # 色条用数字，右上角显示“编号-标签”映射
        numeric_colorbar=True,
        show_mapping_legend=True,
        legend_loc="upper right",
    )




'''
#示例 B：Line（SET 随温度的变化曲线）
if __name__ == "__main__":
    import numpy as np

    tdb = np.linspace(18, 34, 200)

    res = compute_classify_and_plot(
        tdb=tdb, tr=25, v=0.1, rh=50, met=1.2, clo=0.5,
        thresholds=[23, 25, 27],
        labels=["cold", "comf", "warm", "hot"],
        chart="line",
        x=tdb, y=np.zeros_like(tdb),     # 占位
        x_label="Dry bulb air temperature [°C]",
        y_label="SET (°C)",              # 纵轴显示 SET
        # 线图没有色条，右上角仍可显示编号-标签映射（可关）
        show_mapping_legend=True,
    )
'''

'''
if __name__ == "__main__":
    import numpy as np

    tdb = np.linspace(18, 34, 200)

    res = compute_classify_and_plot(
        tdb=tdb, tr=25, v=0.1, rh=50, met=1.2, clo=0.5,
        thresholds=[23, 25, 27],
        labels=["cold", "comf", "warm", "hot"],
        chart="hist",
        x=tdb, y=np.zeros_like(tdb),     # 占位
        x_label="Dry bulb air temperature [°C]",
        y_label="SET (°C)",              # 纵轴显示 SET
        # 线图没有色条，右上角仍可显示编号-标签映射（可关）
        show_mapping_legend=True,
    )


'''
