# PMV热舒适度分析工具详细说明文档

## 📖 概述

这个文档将详细解释三个文件的工作原理，让您完全理解这个PMV（预测平均投票）热舒适度分析工具是如何工作的。即使您是编程新手，也能通过这个文档学会如何使用和修改这些代码。

---

## 🏗️ 文件结构概览

这三个文件组成了一个完整的热舒适度分析系统：

1. **`pmv_contours.py`** - 核心库文件，包含所有绘图和计算功能
2. **`run_pmv.py`** - PMV图表运行脚本
3. **`run_set.py`** - SET图表运行脚本

---

## 📦 第一部分：pmv_contours.py 核心库文件

这是最重要的文件，包含了所有的核心功能。

### 1.1 文件头部和导入 (第1-15行)

```python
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
```

**解释**：
- **注释**：说明这是一个基于求解器的舒适度区域分析工具
- **支持模型**：PMV（预测平均投票）、UTCI（通用热气候指数）、SET（标准有效温度）
- **导入库**：
  - `numpy`：数学计算
  - `matplotlib`：绘图
  - `scipy.optimize.brentq`：数值求解器
  - `scipy.interpolate.UnivariateSpline`：样条插值（让线条更平滑）

### 1.2 类型别名定义 (第17-19行)

```python
# Type aliases
ModelFunc = Callable[..., Any]
ValueExtractor = Callable[[Any], float]
```

**解释**：
- **类型别名**：给复杂的类型起个简单的名字
- **`ModelFunc`**：模型函数类型，可以是任何函数
- **`ValueExtractor`**：值提取器类型，从结果中提取数值的函数

### 1.3 默认配置 (第22-58行)

```python
DEFAULTS: Dict[str, object] = {
    # Physical defaults
    "met": 1.2,        # 代谢率
    "clo": 0.5,        # 服装隔热值
    "vr": 0.1,         # 相对风速
    "tr": None,        # 辐射温度
    "tr_match_tdb": True,  # 辐射温度是否等于空气温度
    "limit_inputs": False, # 是否限制输入范围

    # Domain & thresholds
    "t_range": (20.0, 40.0),    # 温度范围 (°C)
    "rh_range": (0.0, 100.0),   # 湿度范围 (%)
    "thresholds": (-0.5, 0.5),  # PMV舒适度阈值
    "rh_points": 121,           # 湿度采样点数
    "bracket_scan_points": 200, # 内部扫描点数

    # Plotting defaults
    "figsize": (7.0, 5.0),      # 图表大小
    "dpi": 120,                 # 分辨率
    "title": "Thermal Comfort Region (solver-based boundary)",
    "show_colorbar": False,
    "metric": "pmv",

    # Style options
    "fill_color": None,         # 填充颜色
    "line_color": "black",      # 线条颜色
    "line_style": "--",         # 线条样式
    "line_width": 2.0,          # 线条宽度
    "alpha": 0.6,               # 透明度

    # Smoothing options
    "smooth_edges": True,       # 是否平滑边缘
    "smooth_points": 1000,      # 平滑点数
    "spline_s": 5e-3,          # 样条平滑因子
    "spline_k": 3,             # 样条阶数

    # Output
    "save_path": None,          # 保存路径
}
```

**解释**：
- 这些是程序的所有默认设置
- 包括物理参数、绘图参数、样式参数等
- 用户可以通过参数覆盖这些默认值

### 1.4 工具函数 (第60-120行)

#### `_merge_defaults` 函数
```python
def _merge_defaults(kwargs: Dict[str, object]) -> Dict[str, object]:
    """合并用户参数和默认参数"""
    merged = dict(DEFAULTS)
    merged.update({k: v for k, v in kwargs.items() if v is not None})
    # 处理v和vr的兼容性
    if "vr" not in merged and "v" in merged:
        merged["vr"] = merged.pop("v")
    return merged
```

**作用**：将用户提供的参数与默认参数合并

#### `_auto_value_extractor` 函数
```python
def _auto_value_extractor(metric: str) -> ValueExtractor:
    """根据指标类型自动创建值提取器"""
```

**作用**：根据不同的舒适度指标（PMV、UTCI、SET）自动创建相应的值提取函数

#### `_call_model` 函数
```python
def _call_model(model_func: ModelFunc, **kwargs):
    """调用模型函数，只传递它需要的参数"""
```

**作用**：智能调用模型函数，自动处理参数匹配

#### `_model_value` 函数
```python
def _model_value(model_func, extractor, *, ta, rh, tr, vr, met, clo, limit_inputs):
    """调用模型并提取所需的值"""
```

**作用**：调用舒适度模型并提取计算结果

### 1.5 核心求解器 (第122-200行)

#### `_find_root_in_range` 函数
```python
def _find_root_in_range(f, a: float, b: float, n_scan: int) -> Optional[float]:
    """在指定范围内寻找函数的根"""
```

**作用**：
- 使用数值方法寻找函数的零点
- 这是找到舒适度边界的关键算法
- 使用扫描+二分法的方法

#### `compute_band_solved` 函数
```python
def compute_band_solved(*, model_func, value_extractor, metric_name, t_bounds, rh_range, thresholds, ...):
    """计算舒适度区域的边界"""
```

**作用**：
- 这是最核心的函数
- 对每个湿度值，计算温度边界
- 返回舒适度区域的上下边界

### 1.6 平滑处理 (第202-230行)

#### `_smooth_edges_spline` 函数
```python
def _smooth_edges_spline(rh_values, temps, *, smooth_points=600, spline_s=1e-3, spline_k=3):
    """使用样条插值平滑边界线"""
```

**作用**：
- 让边界线更平滑美观
- 使用样条插值技术
- 处理数据点不足的情况

### 1.7 绘图函数 (第232-350行)

#### `plot_comfort_region` 函数
```python
def plot_comfort_region(*, rh_values, T_lower, T_upper, title, metric_name, thresholds, ...):
    """绘制舒适度区域"""
```

**作用**：
- 创建实际的图表
- 绘制填充区域和边界线
- 设置图表样式和标签

### 1.8 公共API (第352-447行)

#### `plot_t_rh_chart` 函数
```python
def plot_t_rh_chart(model_func, *, value_extractor=None, metric="pmv", **kwargs):
    """公共API：创建温度-湿度舒适度图表"""
```

**作用**：
- 这是用户主要调用的函数
- 整合所有功能
- 提供简单的接口

---

## 🎯 第二部分：run_pmv.py 运行脚本

这是一个简单的运行脚本，用来生成PMV图表。

### 2.1 导入部分 (第1-3行)

```python
from pythermalcomfort.models import pmv_ppd_iso  
from pmv_contours import plot_t_rh_chart
import matplotlib.pyplot as plt
```

**解释**：
- 导入PMV计算模型
- 导入我们的绘图函数
- 导入matplotlib用于显示图表

### 2.2 主函数 (第5-35行)

```python
def main():
    fig, ax = plot_t_rh_chart(
        pmv_ppd_iso,        # 使用ISO标准的PMV模型
        metric="pmv",       # 计算PMV指标
        
        # 计算参数
        t_range=(20, 40),   # 温度范围20-40°C
        rh_range=(0, 100),  # 湿度范围0-100%
        rh_points=801,      # 湿度采样点数
        bracket_scan_points=1000,  # 内部扫描点数
        
        # 物理参数
        met=1.2,            # 代谢率1.2 met（轻度活动）
        clo=0.5,            # 服装隔热0.5 clo（夏季服装）
        vr=0.1,             # 风速0.1 m/s
        tr=None,            # 辐射温度（设为None表示等于空气温度）
        limit_inputs=False, # 不限制输入范围
        
        # 绘图参数
        title="PMV (ISO 7730) — Comfort Region (solver-based)",
        figsize=(7, 5),     # 图表大小
        dpi=120,            # 分辨率
        
        # 样式参数
        fill_color=None,    # 使用默认填充颜色
        line_color="black", # 黑色边界线
        line_style="-",     # 实线
        alpha=0.6,          # 透明度0.6
        
        save_path=None,     # 不保存文件
    )
    plt.show()  # 显示图表

if __name__ == "__main__":
    main()  # 运行主函数
```

**解释**：
- 这是一个完整的PMV图表生成示例
- 展示了如何调用核心函数
- 设置了所有必要的参数

---

## 🌡️ 第三部分：run_set.py 运行脚本

这个脚本用来生成SET（标准有效温度）图表。

### 3.1 导入部分 (第1-4行)

```python
# Plot SET (°C) comfort band using the unified solver-based API.

from pythermalcomfort.models import set_tmp   # 导入SET计算模型
from pmv_contours import plot_t_rh_chart      # 导入绘图函数
import matplotlib.pyplot as plt               # 导入绘图库
```

### 3.2 主函数 (第6-25行)

```python
def main():
    fig, ax = plot_t_rh_chart(
        set_tmp,            # 使用SET计算模型
        metric="set",       # 计算SET指标
        #thresholds=(23.0, 27.0),   # SET舒适度阈值（已注释）
        t_range=(16, 36),   # 温度范围16-36°C
        rh_range=(0, 100),  # 湿度范围0-100%
        rh_points=141,      # 湿度采样点数
        met=1.2,            # 代谢率
        clo=0.5,            # 服装隔热
        vr=0.1,             # 风速
        tr=None,            # 辐射温度
        limit_inputs=False, # 不限制输入
        
        # 绘图设置
        title="SET — Comfort Region (solver-based)",
        figsize=(7, 5),     # 图表大小
        dpi=120,            # 分辨率
        fill_color=None,    # 默认填充色
        line_color="black", # 黑色线条
        line_style="--",    # 虚线
        alpha=0.6,          # 透明度
        save_path=None,     # 不保存
    )
    plt.show()  # 显示图表

if __name__ == "__main__":
    main()  # 运行主函数
```

**解释**：
- 与PMV脚本类似，但使用SET模型
- SET是另一种热舒适度指标
- 使用虚线样式区分PMV图表

---

## 🔧 工作原理详解

### 4.1 整体流程

1. **用户调用** `run_pmv.py` 或 `run_set.py`
2. **脚本调用** `plot_t_rh_chart` 函数
3. **计算边界** 使用数值求解器找到舒适度边界
4. **平滑处理** 使用样条插值让边界更平滑
5. **绘制图表** 创建最终的舒适度区域图

### 4.2 核心算法

**数值求解过程**：
1. 对每个湿度值，在温度范围内寻找舒适度阈值对应的温度
2. 使用二分法（brentq）精确找到边界点
3. 连接所有边界点形成舒适度区域

**平滑处理**：
1. 使用样条插值处理原始边界点
2. 生成更多点让线条更平滑
3. 处理数据不连续的情况

### 4.3 参数说明

**物理参数**：
- `met`：代谢率（活动强度）
- `clo`：服装隔热值（衣服厚度）
- `vr`：相对风速
- `tr`：辐射温度

**计算参数**：
- `t_range`：温度范围
- `rh_range`：湿度范围
- `thresholds`：舒适度阈值
- `rh_points`：计算精度

**绘图参数**：
- `figsize`：图表大小
- `line_style`：线条样式
- `alpha`：透明度
- `smooth_edges`：是否平滑边缘

---

## 🎨 使用示例

### 基本使用
```python
# 运行PMV图表
python run_pmv.py

# 运行SET图表
python run_set.py
```

### 自定义参数
```python
from pmv_contours import plot_t_rh_chart
from pythermalcomfort.models import pmv_ppd_iso

# 自定义参数
fig, ax = plot_t_rh_chart(
    pmv_ppd_iso,
    metric="pmv",
    t_range=(15, 35),      # 自定义温度范围
    thresholds=(-0.7, 0.7), # 自定义舒适度阈值
    met=1.5,               # 更高活动强度
    clo=0.8,               # 更厚衣服
    title="自定义PMV图表"
)
plt.show()
```

---

## 🔍 常见问题

**Q: 为什么图表不显示？**
A: 确保调用了 `plt.show()` 或在支持图形界面的环境中运行

**Q: 如何改变舒适度阈值？**
A: 使用 `thresholds` 参数，比如 `thresholds=(-0.5, 0.5)`

**Q: 如何调整计算精度？**
A: 增加 `rh_points` 和 `bracket_scan_points` 的值

**Q: 如何保存图表？**
A: 设置 `save_path="output.png"` 参数

---

## 📚 扩展阅读

- **PMV模型**：预测平均投票，ISO 7730标准
- **SET模型**：标准有效温度，ASHRAE标准
- **数值求解**：二分法、样条插值
- **热舒适度**：影响人体热舒适度的因素

---

这个文档应该能帮助您完全理解这三个文件的工作原理。如果您有任何问题，请随时询问！
