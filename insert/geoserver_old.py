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
from stretchimage import stretch_image

# ±£´æ3²¨¶Î
def save_tiff(dst_ds, geoserver_path):
    cols = dst_ds.RasterXSize
    rows = dst_ds.RasterYSize
    geoTransform = dst_ds.GetGeoTransform()
    proj = dst_ds.GetProjection()
    Driver = dst_ds.GetDriver()
    outDataset = Driver.Create(geoserver_path, cols, rows, 3, gdal.GDT_Int16)
    outDataset.SetGeoTransform(geoTransform)
    outDataset.SetProjection(proj)
    for m in range(1, 4):
        ReadBand = dst_ds.GetRasterBand(m).ReadAsArray()
        ReadBand = stretch_image(ReadBand)
        outband = outDataset.GetRasterBand(4 - m)
        outband.SetNoDataValue(-9999)
        outband.WriteArray(ReadBand)
    outDataset = None
    return None
    
# ±£´æ1²¨¶Î
def save_tif(dst_ds, geoserver_path):
    Driver = dst_ds.GetDriver()
    output_dataset = Driver.CreateCopy(geoserver_path, dst_ds)
    output_dataset = None
    return None
    
def push_wmts(geoserver_path, workspace, geo_username, geo_password, geo_url, geo_style=None):
    tiff_name = os.path.basename(geoserver_path)
    tiff_name = tiff_name.split('.')[0]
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
        