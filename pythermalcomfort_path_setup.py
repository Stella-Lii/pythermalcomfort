"""
pythermalcomfort 路径设置模块
在任何脚本中导入此模块即可自动设置正确的路径
"""

import sys
import os
from pathlib import Path

def setup_path():
    """
    自动设置 pythermalcomfort 路径
    返回 True 如果成功，False 如果失败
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
                return True
        current_dir = current_dir.parent
    
    return False

def ensure_pythermalcomfort_available():
    """
    确保 pythermalcomfort 可用
    如果不可用，尝试设置路径
    """
    try:
        import pythermalcomfort
        return True
    except ImportError:
        return setup_path()

# 自动设置路径
setup_path()

# 导出函数
__all__ = ['setup_path', 'ensure_pythermalcomfort_available']



