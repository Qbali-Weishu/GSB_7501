#!/bin/bash

# 停止测试环境脚本

echo "=========================================="
echo "停止批量SSH执行器测试环境"
echo "=========================================="

# 停止并移除Docker容器
echo "正在停止并移除SSH服务器容器..."
docker-compose down

# 检查是否还有残留容器
if [ "$(docker ps -aq -f name=ssh-server)" ]; then
    echo "正在清理残留容器..."
    docker rm -f $(docker ps -aq -f name=ssh-server)
fi

echo ""
echo "=========================================="
echo "测试环境已停止!"
echo "=========================================="
echo ""
