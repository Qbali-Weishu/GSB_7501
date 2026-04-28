#!/usr/bin/env python3
"""
模拟批量SSH执行器 - 用于测试和演示
不实际连接到SSH服务器，而是模拟连接和执行命令的过程
"""

import argparse
import concurrent.futures
import json
import os
import re
import sys
import threading
import time
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import random


class MockSSHExecutor:
    """模拟SSH执行器类"""
    
    def __init__(self, host: str, port: int = 22, connect_timeout: int = 30):
        self.host = host
        self.port = port
        self.connect_timeout = connect_timeout
        self.connected = False
        
    def connect(self) -> Tuple[bool, str]:
        """模拟建立SSH连接，统一返回元组格式 (success, error_message)"""
        # 模拟连接延迟
        time.sleep(random.uniform(0.1, 0.5))
        
        # 模拟连接成功率 90%
        if random.random() < 0.9:
            self.connected = True
            return True, ""
        else:
            return False, "连接超时或拒绝"
            
    def execute(self, command: str, exec_timeout: Optional[int] = None) -> Tuple[int, str, str]:
        """模拟执行命令，支持超时参数"""
        if not self.connected:
            return -1, "", "未建立连接"
            
        # 模拟执行延迟
        time.sleep(random.uniform(0.2, 1.0))
        
        # 模拟超时（如果设置了exec_timeout）
        if exec_timeout and random.random() < 0.1:
            return -1, "", "命令执行超时"
        
        # 模拟命令执行结果
        # 成功率 85%
        if random.random() < 0.85:
            # 成功执行
            exit_code = 0
            # 根据命令生成模拟输出，echo输出不要额外添加内容
            if 'hostname' in command.lower():
                stdout = f"{self.host}\n"
            elif 'echo' in command.lower():
                # 提取echo后面的内容，直接输出，不要额外添加
                # 处理 echo "内容" 或 echo '内容' 或 echo 内容
                match = re.search(r'echo\s+([\'"]?)(.*?)\1$', command, re.IGNORECASE)
                if match:
                    stdout = f"{match.group(2)}\n"
                else:
                    # 简单的 echo 命令
                    stdout = "\n"
            elif 'ls' in command:
                stdout = f"total 20\ndrwxr-xr-x  2 root root 4096 Apr 28 10:00 .\ndrwxr-xr-x 20 root root 4096 Apr 28 09:00 ..\n-rw-r--r--  1 root root  220 Apr 28 10:00 .bashrc\n-rw-r--r--  1 root root  807 Apr 28 10:00 .profile\n"
            else:
                stdout = f"Command executed successfully\n"
            stderr = ""
        else:
            # 失败执行
            exit_code = random.randint(1, 127)
            stdout = ""
            stderr = f"Error: Command failed with exit code {exit_code}\n"
            
        return exit_code, stdout, stderr
            
    def close(self):
        """模拟关闭连接"""
        self.connected = False


def read_hosts_file(file_path: str) -> List[Dict]:
    """读取主机列表文件，支持IPv6地址格式"""
    hosts = []
    
    # IPv6地址正则表达式，支持 [::1]:port 格式
    # 匹配 [IPv6地址]:port 或者 hostname:port 或者 hostname
    ipv6_with_port_pattern = re.compile(r'^\[([^\]]+)\]:(\d+)$')
    
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            # 尝试匹配 [IPv6]:port 格式
            match = ipv6_with_port_pattern.match(line)
            if match:
                host = match.group(1)
                port = int(match.group(2))
                hosts.append({
                    'hostname': host,
                    'port': port
                })
                continue
            
            # 尝试匹配仅IPv6地址（不带端口）
            # 包含至少两个冒号且不包含点号
            if ':' in line and '.' not in line and line.count(':') >= 2:
                hosts.append({
                    'hostname': line,
                    'port': 22
                })
                continue
            
            # 处理普通格式：hostname:port 或 hostname
            parts = line.split(':')
            if len(parts) == 2:
                # 检查第二个部分是否是端口号
                if parts[1].isdigit():
                    host = parts[0].strip()
                    port = int(parts[1].strip())
                    hosts.append({
                        'hostname': host,
                        'port': port
                    })
                else:
                    # 可能是IPv6地址，比如 ::1
                    hosts.append({
                        'hostname': line,
                        'port': 22
                    })
            else:
                # 没有端口号，使用默认端口22
                hosts.append({
                    'hostname': line.strip(),
                    'port': 22
                })
    
    return hosts


def write_single_result(result: Dict, output_dir: str):
    """将单个主机的结果写入文件"""
    os.makedirs(output_dir, exist_ok=True)
    
    host = result['hostname']
    port = result['port']
    
    # 处理IPv6地址中的特殊字符，替换为安全的文件名
    safe_hostname = re.sub(r'[^\w\-]', '_', host)
    filename = f"{safe_hostname}_{port}.json"
    filepath = os.path.join(output_dir, filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


def write_summary(results: List[Dict], output_dir: str):
    """写入汇总报告"""
    os.makedirs(output_dir, exist_ok=True)
    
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


def execute_on_host(host_info: Dict, command: str, 
                     connect_timeout: int = 30,
                     exec_timeout: Optional[int] = None) -> Dict:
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
        executor = MockSSHExecutor(host, port, connect_timeout)
        
        connect_success, connect_error = executor.connect()
        
        if not connect_success:
            result['error'] = f"连接失败: {connect_error}"
            result['end_time'] = datetime.now().isoformat()
            return result
        
        # 执行命令
        exit_code, stdout, stderr = executor.execute(command, exec_timeout)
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
    parser.add_argument('--max-workers', type=int, default=10, help='最大并发数 (默认: 10)')
    parser.add_argument('--connect-timeout', type=int, default=30, help='SSH连接超时时间 (秒，默认: 30)')
    parser.add_argument('--exec-timeout', type=int, default=None, help='命令执行超时时间 (秒，默认: 无超时)')
    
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
    
    # 确保输出目录存在
    os.makedirs(args.output, exist_ok=True)
    
    # 用于线程安全的计数器和锁
    results = []
    results_lock = threading.Lock()
    
    # 并发执行命令（多线程）
    print(f"\n开始并发执行命令（模拟模式），最大并发数: {args.max_workers}")
    print(f"执行命令: {args.command}")
    print("-"*60)
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.max_workers) as executor:
        # 提交所有任务
        future_to_host = {
            executor.submit(
                execute_on_host, 
                host_info, 
                args.command, 
                args.connect_timeout,
                args.exec_timeout
            ): host_info for host_info in hosts
        }
        
        # 收集结果，边执行边写文件
        for future in concurrent.futures.as_completed(future_to_host):
            host_info = future_to_host[future]
            try:
                result = future.result()
                
                # 线程安全地添加到结果列表
                with results_lock:
                    results.append(result)
                
                # 边执行边写文件
                write_single_result(result, args.output)
                
                # 打印状态
                status = "成功" if result['success'] else "失败"
                print(f"✓ {result['hostname']}:{result['port']} - {status}")
                
                if result['stdout']:
                    preview = result['stdout'][:50].replace('\n', ' ')
                    print(f"  输出预览: {preview}{'...' if len(result['stdout']) > 50 else ''}")
                    
            except Exception as e:
                print(f"✗ {host_info['hostname']}:{host_info['port']} - 执行异常: {e}")
    
    # 写入汇总报告
    print(f"\n正在生成汇总报告...")
    summary = write_summary(results, args.output)
    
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
