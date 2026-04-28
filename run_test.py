#!/usr/bin/env python3
"""
批量SSH执行器测试脚本
"""

import subprocess
import sys
import os

def main():
    print("="*60)
    print("批量SSH执行器测试脚本")
    print("="*60)
    
    # 检查paramiko是否安装
    try:
        import paramiko
        print("✓ paramiko库已安装")
    except ImportError:
        print("✗ paramiko库未安装，正在安装...")
        subprocess.run([sys.executable, "-m", "pip", "install", "paramiko"], check=True)
        print("✓ paramiko库安装成功")
    
    # 设置测试环境
    test_env_dir = os.path.join(os.path.dirname(__file__), "test_environment")
    
    print("\n正在设置测试环境...")
    setup_script = os.path.join(test_env_dir, "setup.sh")
    os.chmod(setup_script, 0o755)
    
    result = subprocess.run([setup_script], capture_output=True, text=True, cwd=test_env_dir)
    print(result.stdout)
    if result.returncode != 0:
        print(f"错误: 设置测试环境失败: {result.stderr}")
        sys.exit(1)
    
    print("正在启动测试服务器...")
    start_script = os.path.join(test_env_dir, "start.sh")
    os.chmod(start_script, 0o755)
    
    result = subprocess.run([start_script], capture_output=True, text=True, cwd=test_env_dir)
    print(result.stdout)
    if result.returncode != 0:
        print(f"错误: 启动测试服务器失败: {result.stderr}")
        sys.exit(1)
    
    print("\n" + "="*60)
    print("测试环境已准备就绪!")
    print("="*60)
    print("\n现在可以运行批量SSH执行器进行测试:")
    print("\n测试命令示例:")
    print("  python3 bulk_ssh_executor.py \\")
    print("    --hosts hosts.txt \\")
    print("    --user root \\")
    print("    --key test_environment/ssh_keys/id_rsa \\")
    print("    --command 'echo Hello from $(hostname)' \\")
    print("    --output test_results")
    print("\n或者运行更复杂的测试命令:")
    print("  python3 bulk_ssh_executor.py \\")
    print("    --hosts hosts.txt \\")
    print("    --user root \\")
    print("    --key test_environment/ssh_keys/id_rsa \\")
    print("    --command 'ls -la && whoami && echo \"测试成功\"' \\")
    print("    --output test_results")
    print("\n测试完成后，可以运行以下命令停止测试环境:")
    print("  cd test_environment && ./stop.sh")
    print("")


if __name__ == '__main__':
    main()
