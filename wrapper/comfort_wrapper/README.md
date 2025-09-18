# Comfort Wrapper

一个简化的热舒适度分析工具，用于绘制多种舒适度模型的图表。

## 📁 文件夹内容介绍

### 核心文件
- **`comfort_wrapper.py`** - 主要的实现文件，包含所有核心功能
- **`__init__.py`** - 模块导出文件，定义包的公共接口
- **`simple_test.py`** - 基本测试脚本，展示各种使用方式

### 功能特点
- 🎯 **函数式设计**: 使用纯函数，避免类的复杂性
- 🔧 **模块化架构**: 按功能分组，便于维护和扩展
- 📊 **灵活配置**: 支持多种显示模式和配色方案
- 🎨 **美观图表**: 生成专业的舒适度分析图表

## 🚀 使用方法

### 基本使用

```python
from comfort_wrapper import plot_t_rh_chart
from pythermalcomfort.models import set_tmp

# 基本调用
fig = plot_t_rh_chart(set_tmp)
```

### 自定义舒适度参数

```python
# 直接传递参数，无需字典
fig = plot_t_rh_chart(
    set_tmp,
    clo=0.8,      # 服装热阻
    met=1.5,      # 代谢率
    v=0.2,        # 风速
    tr=26.0       # 平均辐射温度
)
```

### 自定义图表范围和阈值

```python
fig = plot_t_rh_chart(
    set_tmp,
    t_range=(18, 32),    # 温度范围 [°C]
    rh_range=(25, 85),   # 湿度范围 [%]
    thresholds=[20, 23, 26, 29],  # 自定义阈值
    threshold_labels=["Cold", "Cool", "Comfort", "Warm", "Hot"]
)
```

### 不同显示模式

```python
# 填充模式（默认）
fig1 = plot_t_rh_chart(set_tmp, mode="band")

# 轮廓线模式
fig2 = plot_t_rh_chart(set_tmp, mode="contour")
```

### 配色方案

```python
fig = plot_t_rh_chart(
    set_tmp,
    palette="professional",  # 可选: "default", "cool", "warm"
    facecolor="#f8f9fa"
)
```

## 📋 参数说明

### 主要参数
- **`model_func`** - 必须指定的舒适度模型函数（如 `set_tmp`）
- **`mode`** - 图表模式："band"（填充）或"contour"（轮廓线）
- **`t_range`** - 温度范围 [°C]
- **`rh_range`** - 相对湿度范围 [%]

### 舒适度参数（通过 `**kwargs` 传递）
- **`clo`** - 服装热阻 [clo]
- **`met`** - 代谢率 [met]
- **`v`** - 风速 [m/s]
- **`tr`** - 平均辐射温度 [°C]
- **`wme`** - 外部功 [met]
- **`body_surface_area`** - 体表面积 [m²]
- **`p_atm`** - 大气压 [Pa]
- **`position`** - 姿势 ("standing" 或 "sitting")

### 显示参数
- **`thresholds`** - 自定义阈值列表
- **`threshold_labels`** - 阈值标签列表
- **`palette`** - 配色方案
- **`facecolor`** - 背景颜色
- **`show_legend`** - 是否显示图例
- **`figsize`** - 图形尺寸

## 🎨 支持的配色方案

- **`"default"`** - 默认配色（蓝绿色系）
- **`"professional"`** - 专业配色（多色系）
- **`"cool"** - 冷色调配色
- **`"warm"** - 暖色调配色

## 🔧 运行测试

### 基本测试
```bash
python simple_test.py
```

### 导入测试
```python
from comfort_wrapper import plot_t_rh_chart
print("导入成功！")
```

## 💡 使用建议

1. **明确指定模型**: 始终传入具体的模型函数（如 `set_tmp`）
2. **参数直接传递**: 使用关键字参数而不是嵌套字典
3. **合理设置范围**: 根据实际需求调整温度和湿度范围
4. **选择合适的阈值**: 为不同应用场景设置合适的舒适度阈值

## 🚀 未来扩展

当前版本完全支持SET模型，为后续集成其他舒适度模型（PMV、UTCI等）奠定了坚实基础：

- **模块化设计**: 每个功能模块独立，便于扩展
- **类型提示完整**: 为后续开发提供良好支持
- **错误处理完善**: 参数验证和友好提示

## 📞 技术支持

如有问题或建议，请查看代码注释或联系开发团队。

---

**Comfort Wrapper** - 让热舒适度分析变得简单而专业！ 🎯
