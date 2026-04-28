#!/bin/bash

# 启动测试环境脚本

echo "=========================================="
echo "启动批量SSH执行器测试环境"
echo "=========================================="

# 检查是否已经设置了环境
if [ ! -f "ssh_keys/id_rsa" ]; then
    echo "错误: 请先运行 ./setup.sh 设置环境"
    exit 1
fi

# 构建并启动Docker容器
echo "正在构建并启动SSH服务器容器..."
docker-compose up -d --build

# 等待容器启动
echo "正在等待SSH服务器启动..."
sleep 5

# 检查容器状态
echo ""
echo "=========================================="
echo "容器状态:"
echo "=========================================="
docker-compose ps

echo ""
echo "=========================================="
echo "测试环境启动完成!"
echo "=========================================="
echo ""
echo "SSH服务器列表:"
echo "  localhost:2221 (ssh-server-1)"
echo "  localhost:2222 (ssh-server-2)"
echo "  localhost:2223 (ssh-server-3)"
echo "  localhost:2224 (ssh-server-4)"
echo "  localhost:2225 (ssh-server-5)"
echo "  localhost:2226 (ssh-server-6)"
echo "  localhost:2227 (ssh-server-7)"
echo "  localhost:2228 (ssh-server-8)"
echo "  localhost:2229 (ssh-server-9)"
echo "  localhost:2230 (ssh-server-10)"
echo ""
echo "连接信息:"
echo "  用户名: root"
echo "  私钥路径: ./ssh_keys/id_rsa"
echo ""
echo "测试命令示例:"
echo "  python3 ../bulk_ssh_executor.py \\"
echo "    --hosts ../hosts.txt \\"
echo "    --user root \\"
echo "    --key ./ssh_keys/id_rsa \\"
echo "    --command 'echo Hello from \$HOSTNAME' \\"
echo "    --output ../test_results"
echo ""
