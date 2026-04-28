#!/usr/bin/env python3
"""
批量SSH执行器 - 在多台服务器上并发执行命令
"""

import argparse
import concurrent.futures
import json
import os
import re
import socket
import sys
import threading
from datetime import datetime
from typing import Dict, List, Tuple, Optional

try:
    import paramiko
except ImportError:
    print("错误: 请先安装paramiko库: pip install paramiko")
    sys.exit(1)


class SSHExecutor:
    """SSH执行器类"""
    
    def __init__(self, host: str, username: str, private_key_path: str, 
                 port: int = 22, connect_timeout: int = 30, 
                 private_key_password: Optional[str] = None):
        self.host = host
        self.username = username
        self.private_key_path = private_key_path
        self.private_key_password = private_key_password
        self.port = port
        self.connect_timeout = connect_timeout
        self.client = None
        
    def _load_private_key(self) -> paramiko.PKey:
        """加载私钥，支持RSA和Ed25519类型"""
        # 尝试RSA格式
        try:
            return paramiko.RSAKey.from_private_key_file(
                self.private_key_path, 
                password=self.private_key_password
            )
        except paramiko.ssh_exception.SSHException:
            pass
        
        # 尝试Ed25519格式
        try:
            return paramiko.Ed25519Key.from_private_key_file(
                self.private_key_path, 
                password=self.private_key_password
            )
        except paramiko.ssh_exception.SSHException:
            pass
        
        # 尝试通用格式（paramiko 2.8+ 支持）
        try:
            return paramiko.RSAKey.from_private_key_file(
                self.private_key_path, 
                password=self.private_key_password
            )
        except Exception as e:
            raise ValueError(f"无法加载私钥，可能是不支持的密钥类型或密码错误: {e}")
            
    def connect(self) -> Tuple[bool, str]:
        """建立SSH连接，统一返回元组格式 (success, error_message)"""
        try:
            # 加载私钥
            private_key = self._load_private_key()
            
            # 创建SSH客户端
            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            # 连接服务器
            self.client.connect(
                hostname=self.host,
                port=self.port,
                username=self.username,
                pkey=private_key,
                timeout=self.connect_timeout
            )
            return True, ""
        except Exception as e:
            return False, str(e)
            
    def execute(self, command: str, exec_timeout: Optional[int] = None) -> Tuple[int, str, str]:
        """执行命令，支持超时参数"""
        if not self.client:
            return -1, "", "未建立连接"
            
        try:
            stdin, stdout, stderr = self.client.exec_command(command, timeout=exec_timeout)
            exit_code = stdout.channel.recv_exit_status()
            stdout_str = stdout.read().decode('utf-8', errors='replace')
            stderr_str = stderr.read().decode('utf-8', errors='replace')
            return exit_code, stdout_str, stderr_str
        except socket.timeout:
            return -1, "", "命令执行超时"
        except Exception as e:
            return -1, "", str(e)
            
    def close(self):
        """关闭连接"""
        if self.client:
            self.client.close()
            self.client = None


def read_hosts_file(file_path: str) -> List[Dict]:
    """读取主机列表文件，支持IPv6地址格式"""
    hosts = []
    
    # IPv6地址正则表达式，支持 [::1]:port 格式
    # 匹配 [IPv6地址]:port 或者 hostname:port 或者 hostname
    ipv6_with_port_pattern = re.compile(r'^\[([^\]]+)\]:(\d+)$')
    ipv6_only_pattern = re.compile(r'^([a-fA-F0-9:]+)$')
    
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


def execute_on_host(host_info: Dict, username: str, private_key_path: str, 
                     command: str, connect_timeout: int = 30,
                     exec_timeout: Optional[int] = None,
                     private_key_password: Optional[str] = None) -> Dict:
    """在单个主机上执行命令"""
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
        executor = SSHExecutor(
            host, username, private_key_path, port, 
            connect_timeout, private_key_password
        )
        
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
    print("批量SSH执行结果汇总")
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
    parser = argparse.ArgumentParser(description='批量SSH执行器 - 在多台服务器上并发执行命令')
    parser.add_argument('--hosts', required=True, help='目标主机列表文件路径')
    parser.add_argument('--user', required=True, help='SSH用户名')
    parser.add_argument('--key', required=True, help='私钥文件路径')
    parser.add_argument('--key-pass', help='私钥密码（如果密钥受密码保护）')
    parser.add_argument('--command', required=True, help='待执行的命令字符串')
    parser.add_argument('--output', default='./ssh_results', help='结果输出目录 (默认: ./ssh_results)')
    parser.add_argument('--connect-timeout', type=int, default=30, help='SSH连接超时时间 (秒，默认: 30)')
    parser.add_argument('--exec-timeout', type=int, default=None, help='命令执行超时时间 (秒，默认: 无超时)')
    parser.add_argument('--max-workers', type=int, default=10, help='最大并发数 (默认: 10)')
    
    args = parser.parse_args()
    
    # 验证参数
    if not os.path.exists(args.hosts):
        print(f"错误: 主机列表文件不存在: {args.hosts}")
        sys.exit(1)
    
    if not os.path.exists(args.key):
        print(f"错误: 私钥文件不存在: {args.key}")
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
    
    # 并发执行命令
    print(f"\n开始并发执行命令，最大并发数: {args.max_workers}")
    print(f"执行命令: {args.command}")
    print("-"*60)
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.max_workers) as executor:
        # 提交所有任务
        future_to_host = {
            executor.submit(
                execute_on_host, 
                host_info, 
                args.user, 
                args.key, 
                args.command, 
                args.connect_timeout,
                args.exec_timeout,
                args.key_pass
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


if __name__ == '__main__':
    main()
