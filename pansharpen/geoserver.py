# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : geoserver.py
# Time       : 2023/8/22 19:00
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""
from osgeo import gdal
import os
import numpy as np
from stretchimage import stretch_image

# ±£´æ3²¨¶Î
def save_tiff(dst_ds, geoserver_path, bands, geoserver_downsampling_path, scale_factor):
    cols = dst_ds.RasterXSize
    rows = dst_ds.RasterYSize
    new_cols = int(cols * scale_factor)
    new_rows = int(rows * scale_factor)
    dst_down = gdal.Translate(
        destName=geoserver_downsampling_path,
        srcDS=dst_ds,
        width=new_cols,
        height=new_rows,
        resampleAlg=gdal.GRA_Bilinear
    )
    dst_ds = None
    print('geoserver downsampling done')
    cols = dst_down.RasterXSize
    rows = dst_down.RasterYSize
    geoTransform = dst_down.GetGeoTransform()
    proj = dst_down.GetProjection()
    Driver = dst_down.GetDriver()
    outDataset = Driver.Create(geoserver_path, cols, rows, 3, gdal.GDT_Int16)
    outDataset.SetGeoTransform(geoTransform)
    outDataset.SetProjection(proj)
    image_MATRIX = np.zeros([rows, cols, 3])
    if bands[2] != 0:
        for m in range(1, 4):
            ReadBand = dst_down.GetRasterBand(bands[m - 1]).ReadAsArray()
            ReadBand = stretch_image(ReadBand)
            outband = outDataset.GetRasterBand(m)
            outband.SetNoDataValue(-9999)
            outband.WriteArray(ReadBand)
            image_MATRIX[:, :, m-1] = ReadBand
    else:
        ReadBandG = (dst_down.GetRasterBand(1).ReadAsArray() + dst_down.GetRasterBand(2).ReadAsArray() + dst_down.GetRasterBand(3).ReadAsArray()) / 3  
        ReadBandG = stretch_image(ReadBandG)
        outbandG = outDataset.GetRasterBand(2)
        outbandG.SetNoDataValue(-9999)
        outbandG.WriteArray(ReadBandG)
        
        ReadBandR = dst_down.GetRasterBand(2).ReadAsArray()
        ReadBandR = stretch_image(ReadBandR)
        outbandR = outDataset.GetRasterBand(1)
        outbandR.SetNoDataValue(-9999)
        outbandR.WriteArray(ReadBandR)
        
        ReadBandB = dst_down.GetRasterBand(1).ReadAsArray()
        ReadBandB = stretch_image(ReadBandB)
        outbandB = outDataset.GetRasterBand(3)
        outbandB.SetNoDataValue(-9999)
        outbandB.WriteArray(ReadBandB)
        
        image_MATRIX[:, :, 0] = ReadBandR
        image_MATRIX[:, :, 1] = ReadBandG
        image_MATRIX[:, :, 2] = ReadBandB
    print('geoserver rgb done')  
    outDataset = None
    return image_MATRIX
    
# ±£´æ1²¨¶Î
def save_tif(dst_ds, geoserver_path, geoserver_downsampling_path, scale_factor):
    cols = dst_ds.RasterXSize
    rows = dst_ds.RasterYSize
    new_cols = int(cols * scale_factor)
    new_rows = int(rows * scale_factor)
    Driver = dst_ds.GetDriver()
    output_dataset = Driver.CreateCopy(geoserver_path, dst_ds)
    
    if scale_factor != 1:
        gdal.Translate(
            destName=geoserver_downsampling_path,
            srcDS=output_dataset,
            width=new_cols,
            height=new_rows,
            resampleAlg=gdal.GRA_Bilinear
        )    
    else:
        geoserver_downsampling_path = geoserver_path
    output_dataset = None
    return None
    
def push_wmts(image_id_dst, geoserver_path, workspace, geo_username, geo_password, geo_url, geo_style=None):
    tiff_name = image_id_dst
    #os.system(
    #    'curl -u {}:{} -XPUT -H "Content-type:image/tiff" --data-binary @{} {}{}/coveragestores/{}/file.geotiff'
    #    .format(geo_username, geo_password, geoserver_path, geo_url, workspace, tiff_name)
    #)
    # os.system(
    #     'curl -u {}:{} -XPUT -H "Content-type:image/tiff" -T {} {}{}/coveragestores/{}/file.geotiff > /dev/null 2>&1'
    #     .format(geo_username, geo_password, geoserver_path, geo_url, workspace, tiff_name)
    # )
    os.system(
        'curl -u {}:{} -XPUT -H "Content-type:image/tiff" -T {} {}{}/coveragestores/{}/file.geotiff'
        .format(geo_username, geo_password, geoserver_path, geo_url, workspace, tiff_name)
    )
    if geo_style is not None:
        os.system('curl -v -u {}:{} -XPUT -H "Content-type: text/xml" -d "<layer><defaultStyle><name>{}</name></defaultStyle></layer>" {}layers/{}:{}'
        .format(geo_username, geo_password, geo_style, geo_url[:-11], workspace, tiff_name)
        )
    os.system(
        'curl -v -u {}:{} -XPOST -H "Content-type: text/xml" -d "<wmtsLayer><name>{}</name></wmtsLayer>" {}{}/wmtsstores/{}/layers'
        .format(geo_username, geo_password, workspace, geo_url, workspace, tiff_name)
    )
    # os.system(
    #     'curl -v -u {}:{} -XPOST -H "Content-type: text/xml" -d "<wmtsLayer><name>{}</name></wmtsLayer>" {}{}/wmtsstores/{}/layers > /dev/null 2>&1'
    #     .format(geo_username, geo_password, workspace, geo_url, workspace, tiff_name)
    # )
        