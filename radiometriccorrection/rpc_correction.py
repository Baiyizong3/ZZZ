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
#os.environ['PROJ_LIB'] = '/opt/conda/share/proj'


# rpc校正
def rpcrectify(tiff, rpc, rpc_path, res):
    print(tiff)
    print(rpc)
    print(rpc_path)
    print(str(res))
    dataset = gdal.Open(tiff)
    dataset.SetMetadata(rpc, "RPC")
    options = gdal.WarpOptions(
        #dstSRS='EPSG:4326', 
        dstSRS='EPSG:32651',
        xRes=res,
        yRes=res,
        resampleAlg=gdal.GRIORA_Bilinear, 
        format='GTiff', 
        outputType=gdal.GDT_Int16,
        srcNodata=255,
        dstNodata=-9999,
        rpc=True, 
        multithread=True, 
        warpOptions=['NUM_THREADS=ALL_CPUS']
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
    