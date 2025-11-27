# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : decompression.py
# Time       : 2023/3/31 13:30
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""

import tarfile
import zipfile
import rarfile
import glob
import os
import sys


# 解压tar
def untar(file_path, save_path):
    tar = tarfile.open(file_path)
    names = tar.getnames()
    for name in names:
        tar.extract(name,save_path)
    tar.close()
    
# 解压tar.xz
def untarxz(file_Path, save_path):
    with tarfile.open(file_Path, "r:xz") as tar:
        tar.extractall(path=save_path)
    
# 解压tar附进度条
def untar_progress(file_path, save_path):
    current_size = 0
    with tarfile.open(file_path, 'r') as tar_ref:
        total_size = len(tar_ref.getmembers())
        for member in tar_ref:
            current_size += 1
            tar_ref.extract(member, path=save_path)
            progress = int(current_size / total_size *100)
            sys.stdout.write(
                '\x1b[2K'
            )
            sys.stdout.flush()
            print('解压文件_{}'.format(progress))

# 解压zip
def unzip(file_path, save_path):
    zip_file = zipfile.ZipFile(file_path)
    for names in zip_file.namelist():
        zip_file.extract(names,save_path)
    zip_file.close()

# 解压rar
def unrar(file_path, save_path):
    rar = rarfile.RarFile(file_path)
    os.chdir(save_path)
    rar.extractall()
    rar.close()

# 压缩tar.gz    
def compress_folder(folder_path, output_file):
    with tarfile.open(output_file, "w:gz") as tar:
        tar.add(folder_path, arcname='')

def decompression(file_path, save_path):
    if file_path.endswith(('.tar', '.tar.gz')) is True:
        untar_progress(file_path, save_path)
    if file_path.endswith(('.tar', '.tar.xz')) is True:
        untarxz(file_path, save_path)
    if file_path.endswith('.zip') is True:
        unzip(file_path, save_path)
    if file_path.endswith('.rar') is True:
        if not os.path.exists(save_path):
            os.makedirs(save_path)
        unrar(file_path, save_path)
