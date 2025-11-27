#!/bin/bash

# 定义镜像名称和仓库地址
IMAGE_NAME="kewei2023/radiometric_calibration"
REPO_URL="hub.3sobs.cn:6001"

# 检查版本号文件是否存在，如果不存在则创建
VERSION_FILE="version.txt"
if [ ! -f "$VERSION_FILE" ]; then
    echo "1.0" > "$VERSION_FILE"
fi

# 读取当前版本号
CURRENT_VERSION=$(cat "$VERSION_FILE")

# 递增版本号（您可以根据需要定义递增逻辑）
NEW_VERSION=$(echo "$CURRENT_VERSION + 0.1" | bc)

# 构建镜像并为其添加版本号
docker build -t $REPO_URL/$IMAGE_NAME:$NEW_VERSION .

# 标记最新版本为 "latest"
docker tag $REPO_URL/$IMAGE_NAME:$NEW_VERSION $REPO_URL/$IMAGE_NAME:latest

# 推送镜像到指定的镜像仓库
docker push $REPO_URL/$IMAGE_NAME:$NEW_VERSION
docker push $REPO_URL/$IMAGE_NAME:latest

# 更新版本号文件
echo "$NEW_VERSION" > "$VERSION_FILE"