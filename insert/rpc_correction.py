# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : rpc.py
# Time       : 2023/3/6 15:30
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""
from osgeo import gdal
import os
# 解决proj报错
os.environ['PROJ_LIB'] = '/opt/conda/share/proj'


def cal_utm_zone(lon, lat):
    zone = int((lon + 180) // 6) + 1
    if lat > 0:
        epsg = 'EPSG:326' + str(zone)
    else:
        epsg = 'EPSG:327' + str(zone)
    print(epsg)
    return epsg

# rpc校正
def rpcrectify(tiff, rpc, rpc_path, res):
    dataset = gdal.Open(tiff)
    dataset.SetMetadata(rpc, "RPC")
    
    # 计算UTM分度带
    x_size = dataset.RasterXSize
    y_size = dataset.RasterYSize
    center_x = x_size // 2
    center_y = y_size // 2
    tr = gdal.Transformer(dataset, None, ['METHOD=RPC'])
    if tr is None:
        epsg = 'EPSG:32651'
    else:
        (success, center) = tr.TransformPoint(0, center_x, center_y)
        lon = center[0]
        lat = center[1]
        epsg = cal_utm_zone(lon, lat)
    
    
    dem = './GMTED2010.jp2'
    options = gdal.WarpOptions(
        #dstSRS='EPSG:4326', 
        dstSRS=epsg,
        xRes=res,
        yRes=res,
        resampleAlg=gdal.GRIORA_Bilinear, 
        format='GTiff', 
        outputType=gdal.GDT_Int16,
        dstNodata=-9999, 
        rpc=True, 
        multithread=True, 
        warpOptions=['NUM_THREADS=ALL_CPUS'],
        transformerOptions=["RPC_DEM=" + dem]
    )
    dst_ds = gdal.Warp(
        rpc_path, 
        dataset, 
        options=options
    )
    #dst_ds = gdal.Warp(
    #    rpc_path, dataset, format='GTiff', dstNodata=0, multithread=True, rpc=True,
    #    resampleAlg=gdal.GRIORA_Bilinear
    #)
    dataset = None
    #dst_ds = None
    return dst_ds

def run(tiff, rpc, rpc_path, version, res):
    if version == 'v1.0.0':
        dst_ds = rpcrectify(tiff, rpc, rpc_path, res)
        return dst_ds
    