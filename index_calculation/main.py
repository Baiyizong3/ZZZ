# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : main.py
# Time       : 2023/8/26 16:00
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""

import click
from configparser import ConfigParser
import os
import glob
import minio
import postgres
from index_calculation import run
import uuid
import pytz
from datetime import datetime
from PIL import Image
from stretchimage import stretch_image
import numpy as np
import shutil
import sys
import pandas as pd
import geoserver
from rpc_correction import rpcrectify
import readrpbrpc
import getmsspan


@click.command()
@click.option('--image_id', help='The id of image')
@click.option('--user_name', help='The name of user')
@click.option('--name', help='The name of task')
@click.option('--version', help='The version of model')
@click.option('--model', help='The name of model')
@click.option('--image_id_dst', help='The id of task')
@click.option('--tool', help='The name of tool')
def func(image_id, user_name, name, version, model, image_id_dst, tool):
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
    # 写入进程表
    current_time = datetime.now().strftime('%Y%m%dT%H%M%S')
    start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # 更新进程表
    postgres_con.execute(
        """UPDATE {}.tb_progress SET progress = {}, state = '{}' WHERE task_id = '{}'""".format(postgres_db, 10, 'waiting', image_id_dst)
    )
    # 读取元信息
    results = postgres_con.execute(
        """SELECT source_image_name, image_url, geometry FROM tb_core WHERE image_id = '{}'""".format(image_id)
    ).first()
    image_name = results[0]
    satellite_name = image_name.split('_')[0]
    image_url = results[1].split('/')
    bucket_name = image_url[-3]
    object_name = image_url[-2] + '/' + image_url[-1]
    geometry = results[2]
    
    # 读取分辨率
    results = postgres_con.execute(
        """SELECT image_satellite, image_sensor FROM tb_select WHERE image_id = '{}'""".format(image_id)
    ).first()
    image_satellite = results[0]
    image_sensor = results[1]
    match image_satellite:
        case 'ZY02C':
            image_satellite = 'ZY1-02C'
        case 'ZY02D':
            image_satellite = 'ZY1-02D'
            if image_sensor == 'VNIC':
                image_sensor = 'MUX' 
        case 'ZY02E':
            image_satellite = 'ZY1-02E'
        case 'ZY31':
            image_satellite = 'ZY3-01'
        case 'ZY32':
            image_satellite = 'ZY3-02'
        case 'ZY33':
            image_satellite = 'ZY3-03'
    
    # 更新进程表
    postgres_con.execute(
        """UPDATE {}.tb_progress SET progress = {} WHERE task_id = '{}'""".format(postgres_db, 20, image_id_dst)
    )
    
    file_path = '/temp/calculate/' + model + '_' + user_name + '_' + current_time
    # 下载实体数据
    minio_con.downloadfiles(bucket_name, object_name, file_path)  # 下载影像
    # 更新进程表
    postgres_con.execute(
        """UPDATE {}.tb_progress SET progress = {} WHERE task_id = '{}'""".format(postgres_db, 30, image_id_dst)
    )
    tiff, rpc, _, _ = getmsspan.getmsspanrpc(file_path, image_name)  # 读取目标文件路径
    rpc = readrpbrpc.run(rpc)
    res_dir = os.path.join(file_path, "index_calculation")
    if not os.path.exists(res_dir):
        os.mkdir(res_dir)
    dst_path = os.path.join(res_dir, os.path.splitext(os.path.basename(tiff))[0] + '_index_calculation.tiff')
    
    # 执行index_calculation
    results = postgres_con.execute(
            """SELECT res, bands, scale_factor, nir_band FROM tb_para WHERE sat = '{}' AND sen = '{}'""".format(image_satellite, image_sensor)
        ).first()
    res = results[0]
    bands = results[1]
    scale_factor = results[2]
    nir_band = int(results[3])
    dst_ds = run(tiff, dst_path, version, bands, nir_band)
    dst_ds = None
    dst_ds = rpcrectify(dst_path, rpc, dst_path, res)
    
    width = dst_ds.RasterXSize
    height = dst_ds.RasterYSize
    # 上传geoserver
    geoserver_path = dst_path.replace('.tiff', '_geoserver.tiff')
    geoserver_downsampling_path = dst_path.replace('.tiff', '_downsampling.tiff')
    geoserver.save_tif(dst_ds, geoserver_path, geoserver_downsampling_path, scale_factor)
    
    results = postgres_con.execute(
        """SELECT geo_style FROM tb_model WHERE tool = '{}' AND model = '{}' AND version = '{}'""".format(
            tool, model, version)
    ).first()
    geo_style = results[0]
    
    if scale_factor == 1:
        geoserver_downsampling_path = geoserver_path
    geoserver.push_wmts(image_id_dst, geoserver_downsampling_path, geoserver_workspace, geoserver_user, geoserver_password, geoserver_url, geo_style)
    # 保存为jpg,webp
    band = dst_ds.GetRasterBand(1).ReadAsArray()
    dst_ds = None
    im = Image.fromarray(band)
    im = im.convert('RGB')
    if scale_factor != 1:
        im = im.resize((int(width * scale_factor), int(height * scale_factor)), Image.ANTIALIAS)
    jpg_path = dst_path.replace(".tiff", ".jpg")
    im.save(jpg_path)
    im.close()
    band = ((band + 1) * 127.5).astype(np.uint8)
    im_webp = Image.fromarray(band)
    im_webp = im_webp.convert('RGB')
    if scale_factor != 1:
        im_webp = im_webp.resize((int(width * scale_factor), int(height * scale_factor)), Image.ANTIALIAS)
    webp_path = dst_path.replace(".tiff", ".webp")
    im_webp.save(webp_path)  # 保存
    im_webp.close()
    # 更新进度表
    postgres_con.execute(
        """UPDATE {}.tb_progress SET progress = {} WHERE task_id = '{}'""".format(postgres_db, 80, image_id_dst)
    )
    # 上传jpg与webp
    minio_con.uploadfile(
        file_path=jpg_path,
        bucket_name='jpg',
        object_name=image_name.split('_')[0] + '/' + image_name + '/' + os.path.basename(jpg_path),
        content_type='image/jpeg'
    )  # 上传jpg
    jpg_url = minio_endpoint_url+'/jpg/' + image_name.split('_')[0] + '/' + image_name + '/' + os.path.basename(jpg_path)
    minio_con.uploadfile(
        file_path=webp_path,
        bucket_name='jpg',
        object_name=image_name.split('_')[0] + '/' + image_name + '/' + os.path.basename(webp_path),
        content_type='image/webp'
    )  # 上传webp
    webp_url = minio_endpoint_url+'/jpg/' + image_name.split('_')[0] + '/' + image_name + '/' + os.path.basename(webp_path)
    # 上传运行结果
    path_suffix = '.tar.gz'
    output_path = file_path + '/' + image_id_dst + path_suffix
    os.system('tar -zcvf {} {}'.format(output_path, res_dir))
    minio_con.uploadfile(
        file_path=output_path,
        bucket_name='rsimgresult',
        object_name=satellite_name + '/' + image_name + '/' + os.path.basename(output_path)
    )  # 上传运算结果
    image_url = minio_endpoint_url+'/rsimgresult/' + satellite_name + '/' + image_name + '/' + os.path.basename(output_path)
    # 删除文件夹
    shutil.rmtree(file_path)
    # 更新进程表
    postgres_con.execute(
        """UPDATE {}.tb_progress SET progress = {} WHERE task_id = '{}'""".format(postgres_db, 90, image_id_dst)
    )
    end_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # 核心表入库
    core_column = ['image_id', 'source_image_name', 'operation_image_name', 'operation_list', 'start_time', 'end_time', 'operation_user', 'geometry', 'image_url', 'jpg_url', 'webp_url']
    core_data = [image_id_dst, None, [image_name], [model], start_time, end_time, user_name, geometry, image_url, jpg_url, webp_url]
    core_data = [core_data]
    dataframe = pd.DataFrame(data=core_data, columns=core_column)
    dataframe.to_sql('tb_core', postgres_con, if_exists='append', index=False)
    # 公共订单表入库
    order_column = ['image_id', 'image_name']
    order_data = [image_id_dst, [image_name]]
    order_data = [order_data]
    dataframe = pd.DataFrame(data=order_data, columns=order_column)
    dataframe.to_sql('tb_order', postgres_con, if_exists='append', index=False)
    # 私人订单表入库
    #orderprivilege_column = ['image_id', 'privilege_user', 'name']
    #orderprivilege_data = [image_id_dst, user_name, name]
    #orderprivilege_data = [orderprivilege_data]
    #dataframe = pd.DataFrame(data=orderprivilege_data, columns=orderprivilege_column)
    #dataframe.to_sql('tb_order_privilege', postgres_con, if_exists='append', index=False)
    # 日志表入库
    log_column = ['image_id', 'image_id_original', 'image_name', 'operation_name', 'version', 'start_time', 'end_time','operation_user', 'feedback']
    log_data = [image_id_dst, image_id, None, model, version, start_time, end_time, user_name, 'Success!']
    log_data = [log_data]
    dataframe = pd.DataFrame(data=log_data, columns=log_column)
    dataframe.to_sql('tb_log', postgres_con, if_exists='append', index=False)
    # 更新进度表
    postgres_con.execute(
        """UPDATE {}.tb_progress SET progress = {}, state = '{}', geometry = '{}' WHERE task_id = '{}'""".format(postgres_db, 100, 'finished', geometry, image_id_dst)
    )

if __name__ == '__main__':
    func()
