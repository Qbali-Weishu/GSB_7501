#!/bin/bash

# 批量SSH执行器测试环境设置脚本

echo "=========================================="
echo "批量SSH执行器测试环境设置"
echo "=========================================="

# 检查是否安装了Docker和Docker Compose
if ! command -v docker &> /dev/null; then
    echo "错误: 请先安装Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "错误: 请先安装Docker Compose"
    exit 1
fi

# 创建SSH密钥目录
mkdir -p ssh_keys

# 生成SSH密钥对（如果不存在）
if [ ! -f "ssh_keys/id_rsa" ]; then
    echo "正在生成SSH密钥对..."
    ssh-keygen -t rsa -b 4096 -f ssh_keys/id_rsa -q -N ""
    echo "SSH密钥对已生成:"
    echo "  私钥: ssh_keys/id_rsa"
    echo "  公钥: ssh_keys/id_rsa.pub"
else
    echo "SSH密钥对已存在，跳过生成步骤"
fi

# 设置正确的权限
chmod 600 ssh_keys/id_rsa
chmod 644 ssh_keys/id_rsa.pub

echo ""
echo "=========================================="
echo "测试环境设置完成!"
echo "=========================================="
echo ""
echo "接下来的步骤:"
echo "1. 运行 ./start.sh 启动测试服务器"
echo "2. 运行 ../bulk_ssh_executor.py 进行测试"
echo "3. 运行 ./stop.sh 停止测试服务器"
echo ""
