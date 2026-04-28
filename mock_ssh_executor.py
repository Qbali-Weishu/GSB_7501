#!/usr/bin/env python3
"""
模拟批量SSH执行器 - 用于测试和演示
不实际连接到SSH服务器，而是模拟连接和执行命令的过程
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime
from typing import Dict, List
import random


class MockSSHExecutor:
    """模拟SSH执行器类"""
    
    def __init__(self, host: str, port: int = 22, timeout: int = 30):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.connected = False
        
    def connect(self) -> bool:
        """模拟建立SSH连接"""
        # 模拟连接延迟
        time.sleep(random.uniform(0.1, 0.5))
        
        # 模拟连接成功率 90%
        if random.random() < 0.9:
            self.connected = True
            return True
        else:
            return False, "连接超时或拒绝"
            
    def execute(self, command: str) -> tuple:
        """模拟执行命令"""
        if not self.connected:
            return -1, "", "未建立连接"
            
        # 模拟执行延迟
        time.sleep(random.uniform(0.2, 1.0))
        
        # 模拟命令执行结果
        # 成功率 85%
        if random.random() < 0.85:
            # 成功执行
            exit_code = 0
            # 根据命令生成模拟输出
            if 'hostname' in command.lower():
                stdout = f"{self.host}-server\n"
            elif 'echo' in command:
                # 提取echo后面的内容
                parts = command.split('echo', 1)
                if len(parts) > 1:
                    content = parts[1].strip().strip('"').strip("'")
                    stdout = f"{content} from {self.host}\n"
                else:
                    stdout = f"Command executed on {self.host}\n"
            elif 'ls' in command:
                stdout = f"total 20\ndrwxr-xr-x  2 root root 4096 Apr 28 10:00 .\ndrwxr-xr-x 20 root root 4096 Apr 28 09:00 ..\n-rw-r--r--  1 root root  220 Apr 28 10:00 .bashrc\n-rw-r--r--  1 root root  807 Apr 28 10:00 .profile\n"
            else:
                stdout = f"Command '{command}' executed successfully on {self.host}\n"
            stderr = ""
        else:
            # 失败执行
            exit_code = random.randint(1, 127)
            stdout = ""
            stderr = f"Error: Command '{command}' failed with exit code {exit_code} on {self.host}\n"
            
        return exit_code, stdout, stderr
            
    def close(self):
        """模拟关闭连接"""
        self.connected = False


def read_hosts_file(file_path: str) -> List[Dict]:
    """读取主机列表文件"""
    hosts = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # 解析行格式: hostname:port 或 hostname
            parts = line.split(':')
            if len(parts) == 2:
                host = parts[0].strip()
                port = int(parts[1].strip())
            else:
                host = line.strip()
                port = 22
            
            hosts.append({
                'hostname': host,
                'port': port
            })
    return hosts


def execute_on_host(host_info: Dict, command: str) -> Dict:
    """在单个主机上模拟执行命令"""
    host = host_info['hostname']
    port = host_info['port']
    
    result = {
        'hostname': host,
        'port': port,
        'success': False,
        'exit_code': -1,
        'stdout': '',
        'stderr': '',
        'error': '',
        'start_time': datetime.now().isoformat(),
        'end_time': None
    }
    
    try:
        executor = MockSSHExecutor(host, port)
        connect_result = executor.connect()
        
        if isinstance(connect_result, tuple) and not connect_result[0]:
            result['error'] = f"连接失败: {connect_result[1]}"
            result['end_time'] = datetime.now().isoformat()
            return result
        
        # 执行命令
        exit_code, stdout, stderr = executor.execute(command)
        result['exit_code'] = exit_code
        result['stdout'] = stdout
        result['stderr'] = stderr
        result['success'] = (exit_code == 0)
        
        if exit_code != 0:
            result['error'] = f"命令执行失败，退出码: {exit_code}"
        
        executor.close()
    except Exception as e:
        result['error'] = f"执行异常: {str(e)}"
    finally:
        result['end_time'] = datetime.now().isoformat()
    
    return result


def write_results(results: List[Dict], output_dir: str):
    """将结果按主机名分组写入文件"""
    os.makedirs(output_dir, exist_ok=True)
    
    # 为每个主机创建单独的结果文件
    for result in results:
        host = result['hostname']
        port = result['port']
        filename = f"{host}_{port}.json"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    
    # 创建汇总报告
    summary = {
        'total_hosts': len(results),
        'successful_hosts': sum(1 for r in results if r['success']),
        'failed_hosts': sum(1 for r in results if not r['success']),
        'results': results
    }
    
    summary_file = os.path.join(output_dir, 'summary.json')
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    
    return summary


def print_summary(summary: Dict):
    """打印汇总报告"""
    print("\n" + "="*60)
    print("批量SSH执行结果汇总（模拟模式）")
    print("="*60)
    print(f"总主机数: {summary['total_hosts']}")
    print(f"执行成功: {summary['successful_hosts']} 台")
    print(f"执行失败: {summary['failed_hosts']} 台")
    print("\n主机详情:")
    print("-"*60)
    
    for result in summary['results']:
        status = "成功" if result['success'] else "失败"
        status_symbol = "✓" if result['success'] else "✗"
        print(f"{status_symbol} {result['hostname']}:{result['port']} - {status}")
        
        if result['stdout']:
            print(f"  标准输出: {result['stdout'][:100]}{'...' if len(result['stdout']) > 100 else ''}")
        
        if result['stderr']:
            print(f"  标准错误: {result['stderr'][:100]}{'...' if len(result['stderr']) > 100 else ''}")
        
        if result['error']:
            print(f"  错误信息: {result['error']}")
    
    print("="*60)


def main():
    parser = argparse.ArgumentParser(description='模拟批量SSH执行器 - 用于测试和演示')
    parser.add_argument('--hosts', required=True, help='目标主机列表文件路径')
    parser.add_argument('--command', required=True, help='待执行的命令字符串')
    parser.add_argument('--output', default='./mock_ssh_results', help='结果输出目录 (默认: ./mock_ssh_results)')
    parser.add_argument('--seed', type=int, default=None, help='随机数种子，用于可重复的测试结果')
    
    args = parser.parse_args()
    
    # 设置随机种子（如果提供）
    if args.seed is not None:
        random.seed(args.seed)
    
    # 验证参数
    if not os.path.exists(args.hosts):
        print(f"错误: 主机列表文件不存在: {args.hosts}")
        sys.exit(1)
    
    # 读取主机列表
    print(f"正在读取主机列表文件: {args.hosts}")
    hosts = read_hosts_file(args.hosts)
    print(f"共发现 {len(hosts)} 台目标主机")
    
    # 模拟并发执行命令
    print(f"\n开始模拟执行命令（模拟模式）")
    print(f"执行命令: {args.command}")
    print("-"*60)
    
    results = []
    for host_info in hosts:
        result = execute_on_host(host_info, args.command)
        results.append(result)
        status = "成功" if result['success'] else "失败"
        print(f"✓ {result['hostname']}:{result['port']} - {status}")
    
    # 写入结果文件
    print(f"\n正在将结果写入目录: {args.output}")
    summary = write_results(results, args.output)
    
    # 打印汇总报告
    print_summary(summary)
    
    print(f"\n结果已保存到目录: {os.path.abspath(args.output)}")
    print(f"汇总报告: {os.path.abspath(os.path.join(args.output, 'summary.json'))}")
    
    print("\n" + "="*60)
    print("提示: 这是模拟模式的执行结果")
    print("如需实际连接到SSH服务器，请使用 bulk_ssh_executor.py")
    print("="*60)


if __name__ == '__main__':
    main()
