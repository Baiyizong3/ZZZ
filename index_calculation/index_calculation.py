# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : index_calculation.py
# Time       : 2023/8/26 16:40
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""
from osgeo import gdal
import os
from stretchimage import stretch_image_1
import numpy as np

# 解决proj报错
os.environ['PROJ_LIB'] = '/opt/conda/share/proj'


# NDVI
def NDVI(src_path, dst_path, bands, nir_band):
    # 读取原始影像及其参数
    dataset = gdal.Open(src_path)
    width = dataset.RasterXSize
    height = dataset.RasterYSize
    Driver = dataset.GetDriver()
    # geoTransform = dataset.GetGeoTransform()
    # proj = dataset.GetProjection()
    rpc_info = dataset.GetMetadata("RPC")
    # 进行指数计算
    NIR = dataset.GetRasterBand(nir_band).ReadAsArray().astype(np.float32)
    R = dataset.GetRasterBand(bands[0]).ReadAsArray().astype(np.float32)
    dataset = None
    image_matrix = (NIR - R) / (NIR + R)
    image_matrix[image_matrix > 1] = 1
    image_matrix[image_matrix < -1] = -1
    image_matrix[NIR == -9999] = -9999
    # 保存为tiff，并输出
    dst_ds = Driver.Create(dst_path, width, height, 1, gdal.GDT_Float32)
    # dst_ds.SetGeoTransform(geoTransform)
    # dst_ds.SetProjection(proj)
    dst_ds.SetMetadata(rpc_info, "RPC")
    outband = dst_ds.GetRasterBand(1)
    outband.SetNoDataValue(-9999)
    outband.WriteArray(image_matrix)
    return dst_ds


# RVI
def RVI(src_path, dst_path, bands, nir_band):
    # 读取原始影像及其参数
    dataset = gdal.Open(src_path)
    width = dataset.RasterXSize
    height = dataset.RasterYSize
    Driver = dataset.GetDriver()
    # geoTransform = dataset.GetGeoTransform()
    # proj = dataset.GetProjection()
    rpc_info = dataset.GetMetadata("RPC")
    # 进行指数计算
    NIR = dataset.GetRasterBand(nir_band).ReadAsArray().astype(np.float32)
    R = dataset.GetRasterBand(bands[0]).ReadAsArray().astype(np.float32)
    dataset = None
    image_matrix = NIR / R
    image_matrix = stretch_image_1(image_matrix)
    image_matrix[NIR == -9999] = -9999
    # 保存为tiff，并输出
    dst_ds = Driver.Create(dst_path, width, height, 1, gdal.GDT_Float32)
    # dst_ds.SetGeoTransform(geoTransform)
    # dst_ds.SetProjection(proj)
    dst_ds.SetMetadata(rpc_info, "RPC")
    outband = dst_ds.GetRasterBand(1)
    outband.SetNoDataValue(-9999)
    outband.WriteArray(image_matrix)
    return dst_ds


# DVI
def DVI(src_path, dst_path, bands, nir_band):
    # 读取原始影像及其参数
    dataset = gdal.Open(src_path)
    width = dataset.RasterXSize
    height = dataset.RasterYSize
    Driver = dataset.GetDriver()
    # geoTransform = dataset.GetGeoTransform()
    # proj = dataset.GetProjection()
    rpc_info = dataset.GetMetadata("RPC")
    # 进行指数计算
    NIR = dataset.GetRasterBand(nir_band).ReadAsArray().astype(np.float32)
    R = dataset.GetRasterBand(bands[0]).ReadAsArray().astype(np.float32)
    dataset = None
    image_matrix = NIR - R
    image_matrix = stretch_image_1(image_matrix)
    image_matrix[NIR == -9999] = -9999
    # 保存为tiff，并输出
    dst_ds = Driver.Create(dst_path, width, height, 1, gdal.GDT_Float32)
    # dst_ds.SetGeoTransform(geoTransform)
    # dst_ds.SetProjection(proj)
    dst_ds.SetMetadata(rpc_info, "RPC")
    outband = dst_ds.GetRasterBand(1)
    outband.SetNoDataValue(-9999)
    outband.WriteArray(image_matrix)
    return dst_ds


# NDWI 水体指数
def NDWI(src_path, dst_path, bands, nir_band):
    # 读取原始影像及其参数
    dataset = gdal.Open(src_path)
    width = dataset.RasterXSize
    height = dataset.RasterYSize
    Driver = dataset.GetDriver()
    # geoTransform = dataset.GetGeoTransform()
    # proj = dataset.GetProjection()
    rpc_info = dataset.GetMetadata("RPC")
    # 进行指数计算
    NIR = dataset.GetRasterBand(nir_band).ReadAsArray().astype(np.float32)
    G = dataset.GetRasterBand(bands[1]).ReadAsArray().astype(np.float32)
    dataset = None
    image_matrix = (G - NIR) / (G + NIR)
    image_matrix[image_matrix > 1] = 1
    image_matrix[image_matrix < -1] = -1
    image_matrix[NIR == -9999] = -9999
    # 保存为tiff，并输出
    dst_ds = Driver.Create(dst_path, width, height, 1, gdal.GDT_Float32)
    # dst_ds.SetGeoTransform(geoTransform)
    # dst_ds.SetProjection(proj)
    dst_ds.SetMetadata(rpc_info, "RPC")
    outband = dst_ds.GetRasterBand(1)
    outband.SetNoDataValue(-9999)
    outband.WriteArray(image_matrix)
    return dst_ds


# SWI 阴影水体指数
def SWI(src_path, dst_path, bands, nir_band):
    # 读取原始影像及其参数
    dataset = gdal.Open(src_path)
    width = dataset.RasterXSize
    height = dataset.RasterYSize
    Driver = dataset.GetDriver()
    # geoTransform = dataset.GetGeoTransform()
    # proj = dataset.GetProjection()
    rpc_info = dataset.GetMetadata("RPC")
    # 进行指数计算
    NIR = dataset.GetRasterBand(nir_band).ReadAsArray().astype(np.float32)
    G = dataset.GetRasterBand(bands[1]).ReadAsArray().astype(np.float32)
    B = dataset.GetRasterBand(bands[2]).ReadAsArray().astype(np.float32)
    dataset = None
    image_matrix = B + G - NIR
    image_matrix = stretch_image_1(image_matrix)
    image_matrix[NIR == -9999] = -9999
    # 保存为tiff，并输出
    dst_ds = Driver.Create(dst_path, width, height, 1, gdal.GDT_Float32)
    # dst_ds.SetGeoTransform(geoTransform)
    # dst_ds.SetProjection(proj)
    dst_ds.SetMetadata(rpc_info, "RPC")
    outband = dst_ds.GetRasterBand(1)
    outband.SetNoDataValue(-9999)
    outband.WriteArray(image_matrix)
    return dst_ds


# ESWI 增强的阴影水体指数
def ESWI(src_path, dst_path, bands, nir_band):
    # 读取原始影像及其参数
    dataset = gdal.Open(src_path)
    width = dataset.RasterXSize
    height = dataset.RasterYSize
    Driver = dataset.GetDriver()
    # geoTransform = dataset.GetGeoTransform()
    # proj = dataset.GetProjection()
    rpc_info = dataset.GetMetadata("RPC")
    # 进行指数计算
    NIR = dataset.GetRasterBand(nir_band).ReadAsArray().astype(np.float32)
    G = dataset.GetRasterBand(bands[1]).ReadAsArray().astype(np.float32)
    B = dataset.GetRasterBand(bands[2]).ReadAsArray().astype(np.float32)
    dataset = None
    image_matrix = (B + G) / (2 * NIR)
    image_matrix = stretch_image_1(image_matrix)
    image_matrix[NIR == -9999] = -9999
    # 保存为tiff，并输出
    dst_ds = Driver.Create(dst_path, width, height, 1, gdal.GDT_Float32)
    # dst_ds.SetGeoTransform(geoTransform)
    # dst_ds.SetProjection(proj)
    dst_ds.SetMetadata(rpc_info, "RPC")
    outband = dst_ds.GetRasterBand(1)
    outband.SetNoDataValue(-9999)
    outband.WriteArray(image_matrix)
    return dst_ds


def run(src_path, dst_path, version, bands, nir_band):
    match version:
        case 'NDVI':
            dst_ds = NDVI(src_path, dst_path, bands, nir_band)
            return dst_ds
        case 'RVI':
            dst_ds = RVI(src_path, dst_path, bands, nir_band)
            return dst_ds
        case 'DVI':
            dst_ds = DVI(src_path, dst_path, bands, nir_band)
            return dst_ds
        case 'NDWI':
            dst_ds = NDWI(src_path, dst_path, bands, nir_band)
            return dst_ds
        case 'SWI':
            dst_ds = SWI(src_path, dst_path, bands, nir_band)
            return dst_ds
        case 'ESWI':
            dst_ds = ESWI(src_path, dst_path, bands, nir_band)
            return dst_ds

