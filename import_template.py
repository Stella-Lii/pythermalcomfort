"""
pythermalcomfort 导入模板
在任何脚本的开头添加以下代码来解决导入问题
"""

import sys
import os
from pathlib import Path

# 方法1：自动检测并添加路径（推荐）
def setup_pythermalcomfort_path():
    """
    自动设置 pythermalcomfort 路径
    适用于从项目任何位置运行的脚本
    """
    # 获取当前脚本的绝对路径
    current_script = Path(__file__).resolve()
    
    # 向上查找 pythermalcomfort 项目根目录
    current_dir = current_script.parent
    while current_dir != current_dir.parent:  # 防止无限循环
        if (current_dir / "pythermalcomfort" / "__init__.py").exists():
            # 找到项目根目录
            project_root = current_dir
            if str(project_root) not in sys.path:
                sys.path.insert(0, str(project_root))
                print(f"✓ 已添加项目路径: {project_root}")
            return True
        current_dir = current_dir.parent
    
    # 如果没找到，尝试添加当前目录的上级目录
    fallback_path = current_script.parent.parent
    if str(fallback_path) not in sys.path:
        sys.path.insert(0, str(fallback_path))
        print(f"⚠ 使用备用路径: {fallback_path}")
    return False

# 方法2：手动指定路径（如果方法1不工作）
def setup_manual_path():
    """
    手动设置路径
    请根据您的实际项目位置修改路径
    """
    # 请将下面的路径替换为您的实际项目路径
    project_path = r"D:\github\pythermalcomfort"  # 修改为您的实际路径
    
    if os.path.exists(project_path) and project_path not in sys.path:
        sys.path.insert(0, project_path)
        print(f"✓ 已添加手动路径: {project_path}")
        return True
    return False

# 自动设置路径
setup_pythermalcomfort_path()

# 如果自动设置失败，尝试手动设置
try:
    import pythermalcomfort
    print("✓ pythermalcomfort 导入成功")
except ImportError:
    print("⚠ 自动路径设置失败，尝试手动设置...")
    if setup_manual_path():
        try:
            import pythermalcomfort
            print("✓ pythermalcomfort 导入成功（手动路径）")
        except ImportError as e:
            print(f"✗ 导入失败: {e}")
            print("请检查项目路径是否正确")
    else:
        print("✗ 无法设置正确的路径")

# 现在您可以正常导入和使用 pythermalcomfort 了
# 例如：
# from pythermalcomfort.models import set_tmp
# from pythermalcomfort.models import pmv_ppd_ashrae
# 等等...








