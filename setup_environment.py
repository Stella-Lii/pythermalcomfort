"""
环境设置脚本
用于解决 pythermalcomfort 模块导入问题
"""

import sys
import os
from pathlib import Path

def setup_pythermalcomfort_environment():
    """
    设置 pythermalcomfort 环境
    将项目根目录添加到 Python 路径中
    """
    # 获取当前脚本所在目录
    current_dir = Path(__file__).parent.absolute()
    
    # 将项目根目录添加到 Python 路径
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
        print(f"✓ 已添加路径到 Python 环境: {current_dir}")
    
    # 测试导入
    try:
        import pythermalcomfort
        print("✓ pythermalcomfort 模块导入成功")
        return True
    except ImportError as e:
        print(f"✗ pythermalcomfort 模块导入失败: {e}")
        return False

def test_basic_functionality():
    """
    测试基本功能
    """
    try:
        from pythermalcomfort.models import set_tmp
        print("✓ set_tmp 函数导入成功")
        
        # 测试计算
        result = set_tmp(tdb=25, rh=50, tr=25, v=0.15, met=1.2, clo=0.5)
        print(f"✓ SET 计算成功: {result.set:.2f}°C")
        
        return True
    except Exception as e:
        print(f"✗ 功能测试失败: {e}")
        return False

if __name__ == "__main__":
    print("正在设置 pythermalcomfort 环境...")
    
    if setup_pythermalcomfort_environment():
        print("\n环境设置成功！")
        
        if test_basic_functionality():
            print("\n所有测试通过！您现在可以使用 pythermalcomfort 了。")
        else:
            print("\n环境设置成功，但功能测试失败。")
    else:
        print("\n环境设置失败。")








