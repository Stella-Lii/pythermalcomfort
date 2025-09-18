"""
设置 .pth 文件来永久添加 pythermalcomfort 到 Python 路径
这种方法不需要修改环境变量
"""

import sys
import os
from pathlib import Path

def setup_pth_file():
    """
    在 site-packages 目录中创建 .pth 文件
    """
    # 获取当前脚本所在目录
    current_dir = Path(__file__).parent.absolute()
    
    # 获取 site-packages 目录
    site_packages = None
    for path in sys.path:
        if 'site-packages' in path:
            site_packages = Path(path)
            break
    
    if not site_packages:
        print("✗ 未找到 site-packages 目录")
        return False
    
    # 创建 .pth 文件
    pth_file = site_packages / "pythermalcomfort.pth"
    
    try:
        with open(pth_file, 'w', encoding='utf-8') as f:
            f.write(str(current_dir))
        
        print(f"✓ 已创建 .pth 文件: {pth_file}")
        print(f"✓ 添加的路径: {current_dir}")
        return True
        
    except Exception as e:
        print(f"✗ 创建 .pth 文件失败: {e}")
        return False

def test_import():
    """
    测试导入是否成功
    """
    try:
        import pythermalcomfort
        print("✓ pythermalcomfort 导入成功")
        return True
    except ImportError as e:
        print(f"✗ 导入失败: {e}")
        return False

if __name__ == "__main__":
    print("=== 设置 pythermalcomfort .pth 文件 ===")
    
    if setup_pth_file():
        print("\n正在测试导入...")
        if test_import():
            print("\n✓ 设置成功！")
            print("现在您可以在任何地方导入 pythermalcomfort 了。")
        else:
            print("\n⚠ 设置完成，但需要重启 Python 解释器才能生效。")
    else:
        print("\n✗ 设置失败")



