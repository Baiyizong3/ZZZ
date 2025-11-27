# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : main.py
# Time       : 2023/3/30 20:30
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""

import click
from configparser import ConfigParser
import os
import glob
import decompression
import minio
import postgres
import todatabase
import shutil
import uuid
import datetime
from todatabase import tb_log
import sys


@click.command()
@click.option('--path', help='The path saved image')
@click.option('--id', help='The id of image')
@click.option('--filename', help='The name of image')
def func(path, id, filename):
    # 读取config参数文件
    conf = ConfigParser()
    conf.read('config.ini')
    minio_access_key = conf.get('minio', 'access_key')
    minio_secret_key = conf.get('minio', 'secret_key')
    minio_endpoint_url = conf.get('minio', 'endpoint_url')
    postgres_db = conf.get('postgres', 'POSTGRES_DB')
    postgres_user = conf.get('postgres', 'POSTGRES_USER')
    postgres_password = conf.get('postgres', 'POSTGRES_PASSWORD')
    postgres_host = conf.get('postgres', 'HOST')
    postgres_port = conf.get('postgres', 'PORT')
    geoserver_url = conf.get('geoserver', 'geo_url')
    geoserver_user= conf.get('geoserver', 'geo_user')
    geoserver_password = conf.get('geoserver', 'geo_password')
    geoserver_workspace = conf.get('geoserver', 'geo_workspace')
    # 连接minio
    minio_con = minio.S3(
        access_key=minio_access_key,
        secret_key=minio_secret_key,
        endpoint_url=minio_endpoint_url
    )
    # 连接postgres
    postgres_con = postgres.CreateConnection(
        database_name=postgres_db,
        database_username=postgres_user,
        database_password=postgres_password,
        database_host=postgres_host,
        database_post=postgres_port
    )
    path = '/' + path
    path_re = os.path.join(os.path.dirname(path), filename)
    os.renames(path, path_re)

    if filename.endswith(('.tar', '.zip', '.rar')) is True:
        filename = filename[:-4]
    if filename.endswith(('.tar.gz', '.tar.xz')) is True:
        filename = filename[:-7]
    start_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # 获取卫星名称
    satellite_name = filename.split('_')[0]
    # 压缩文件上传minio
        #sys.stdout.write(
        #    '\x1b[2K'
        #)
        #sys.stdout.flush()
    print('上传文件至对象存储_0')
    # 更新进程表
    postgres_con.execute(
        """UPDATE {}.tb_chunkedup SET progress = {}, status = '{}' WHERE id = '{}'""".format(postgres_db, 0, 3, id)
    )
    minio_con.uploadfile_progress(
        file_path=path_re,
        bucket_name='rsimgzip',
        object_name=satellite_name + '/' + os.path.basename(path_re)
    )
        #sys.stdout.write(
        #    '\x1b[2K'
        #)
        #sys.stdout.flush()
    print('上传文件至对象存储_100')
    # 更新进程表
    postgres_con.execute(
        """UPDATE {}.tb_chunkedup SET progress = {} WHERE id = '{}'""".format(postgres_db, 30, id)
    )
    # 解压文件
        #sys.stdout.write(
        #    '\x1b[2K'
        #)
        #sys.stdout.flush()
    print('解压文件_0')
    save_path = os.path.join(os.path.dirname(path_re), filename)
    decompression.decompression(path_re, save_path)
        #sys.stdout.write(
        #    '\x1b[2K'
        #)
        #sys.stdout.flush()
    print('解压文件_100')
    # 更新进程表
    postgres_con.execute(
        """UPDATE {}.tb_chunkedup SET progress = {} WHERE id = '{}'""".format(postgres_db, 50, id)
    )
        # 解压文件上传minio
        #sys.stdout.write(
        #    '\x1b[2K'
        #)
        #sys.stdout.flush()
    print('上传解压文件至对象存储_0')
    if os.path.exists(os.path.join(save_path, filename)):
        save_path = os.path.join(save_path, filename)
    minio_con.uploaddir_progress(
        dir=save_path,
        bucket_name='rsimg',
        object_dir = satellite_name
    )
    image_url = minio_endpoint_url+'/rsimg/' + satellite_name + '/' + filename
        #sys.stdout.write(
        #    '\x1b[2K'
        #)
        #sys.stdout.flush()
    print('上传解压文件至对象存储_100')
    # 更新进程表
    postgres_con.execute(
        """UPDATE {}.tb_chunkedup SET progress = {} WHERE id = '{}'""".format(postgres_db, 70, id)
    )
    # 读取xml，提取详细信息表字段与内容
        #sys.stdout.write(
        #    '\x1b[2K'
        #)
        #sys.stdout.flush()
    print('上传元数据至数据库_0')
    todatabase.todatabase(save_path, minio_con, postgres_con, minio_endpoint_url, image_url, start_time, geoserver_url, geoserver_user, geoserver_password, geoserver_workspace)
        #sys.stdout.write(
        #    '\x1b[2K'
        #)
        #sys.stdout.flush()
    print('上传元数据至数据库_100')
    # 更新进程表
    postgres_con.execute(
        """UPDATE {}.tb_chunkedup SET progress = {}, status = '{}' WHERE id = '{}'""".format(postgres_db, 100, 4, id)
    )
    # 删除文件夹
    os.remove(path_re)
    shutil.rmtree(save_path)


if __name__ == '__main__':
    func()
