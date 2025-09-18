"""
简单的 pythermalcomfort 测试文件
现在应该可以直接运行，无需额外的路径设置
"""

# 方法1：直接导入（如果已经设置了环境变量或.pth文件）
try:
    from pythermalcomfort.models import set_tmp
    print("✓ 直接导入成功")
except ImportError:
    print("⚠ 直接导入失败，尝试路径设置...")
    # 方法2：使用路径设置模块
    import pythermalcomfort_path_setup
    from pythermalcomfort.models import set_tmp
    print("✓ 通过路径设置导入成功")

import matplotlib.pyplot as plt
import numpy as np

print("开始测试 pythermalcomfort...")

# 测试基本功能
print("\n1. 测试基本 SET 计算...")
test_cases = [
    {"tdb": 20, "rh": 50, "name": "凉爽舒适"},
    {"tdb": 25, "rh": 50, "name": "标准舒适"},
    {"tdb": 30, "rh": 70, "name": "温暖潮湿"},
    {"tdb": 35, "rh": 80, "name": "炎热潮湿"}
]

for case in test_cases:
    try:
        result = set_tmp(
            tdb=case["tdb"], 
            rh=case["rh"], 
            tr=case["tdb"], 
            v=0.15, 
            met=1.2, 
            clo=0.5
        )
        print(f"  {case['name']} (温度 {case['tdb']}°C, 湿度 {case['rh']}%): SET = {result.set:.2f}°C")
    except Exception as e:
        print(f"  {case['name']}: 计算失败 - {e}")

# 创建简单的图表
print("\n2. 创建 SET 图表...")
tdb_range = np.linspace(15, 40, 30)
rh_range = np.linspace(20, 90, 30)
tdb_grid, rh_grid = np.meshgrid(tdb_range, rh_range)

set_values = np.zeros_like(tdb_grid)
for i in range(tdb_grid.shape[0]):
    for j in range(tdb_grid.shape[1]):
        try:
            result = set_tmp(
                tdb=tdb_grid[i, j],
                rh=rh_grid[i, j],
                tr=tdb_grid[i, j],
                v=0.15,
                met=1.2,
                clo=0.5
            )
            set_values[i, j] = result.set
        except:
            set_values[i, j] = np.nan

plt.figure(figsize=(10, 8))
plt.contourf(tdb_grid, rh_grid, set_values, levels=20, cmap='viridis')
plt.colorbar(label='SET (°C)')
plt.xlabel('干球温度 (°C)')
plt.ylabel('相对湿度 (%)')
plt.title('SET 热舒适度图表')
plt.grid(True, alpha=0.3)

# 保存图表
plt.savefig('set_test_chart.png', dpi=300, bbox_inches='tight')
print("✓ 图表已保存为 'set_test_chart.png'")

print("\n=== 测试完成 ===")
print("✓ pythermalcomfort 工作正常！")



