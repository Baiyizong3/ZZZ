# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : write_image_GDAL.py
# Time       : 2022/4/25 15:20
# Author     : Renjie Ji
# Email      : busbyjrj@gmail.com
# Description:
# Reference  :
"""
import shutil

import rasterio
import os.path
from osgeo import gdal
from utils.read_image_GDAL import read_image
import readrpbrpc


def write_image(oriName,
                saveName,
                image_MATRIX,
                saveType="ENVI",
                wavelength=None,
                gain=None,
                offset=None,
                RPC=None,
                fwhm=None,
                dtype=None,
                interleave=None,
                signal=None):
    if signal is not None and signal.stop_flag is True:  # 停止标记
        signal.mySignal.emit(-2)
        return None

    if dtype is None:
        dtype = image_MATRIX.dtype  # 根据numpy矩阵设置数据类型
    if saveType.upper() not in ["ENVI", "GTIFF"]:
        raise ValueError("saveType must be ENVI or GTiff")

    # 获取旧影像的投影、地理坐标系
    with rasterio.open(oriName) as ori_dataset:
        # ori_dataset = rasterio.open(oriName)
        # dtype = ori_dataset.dtypes[0]
        crs = ori_dataset.crs
        transform = ori_dataset.transform

        _, fileType = os.path.splitext(oriName)

        if signal is not None and signal.stop_flag is True:  # 停止标记
            signal.mySignal.emit(-2)
            return None

        if fileType.upper() in [".IMG", ".DAT"]:
            # 获取ENVI格式头文件信息
            info = ori_dataset.tags(ns="ENVI")
            if gain is None:
                data_gain_values = info.get("data_gain_values")
            else:
                data_gain_values = None
            if offset is None:
                data_offset_values = info.get("data_offset_values")
            else:
                data_offset_values = None
            if fwhm is None:
                fwhm = info.get("fwhm")
            if wavelength is None:
                wavelength = info.get("wavelength")
                wavelength_units = info.get("wavelength_units")
            else:
                wavelength_units = None
            if RPC is None:
                rpc_info = info.get("rpc_info")
            else:
                rpc_info = RPC
                rpc_info = str(rpc_info).replace("[", "{").replace("]", "}")

            sensor_type = info.get("sensor_type")
            data_ignore_value = info.get("data_ignore_value")
            # coordinate_system_string = info.get("coordinate_system_string")
        elif fileType.upper() in [".TIF", ".TIFF", ".GEOTIFF"]:
            # 获取GTiff格式头文件信息，只有rpc信息
            data_gain_values = gain
            data_offset_values = offset
            # fwhm = None
            # wavelength = None
            wavelength_units = None
            sensor_type = None
            data_ignore_value = None
            rpcs = ori_dataset.rpcs
            if rpcs is not None:
                lineOffset = rpcs.line_off
                sampOffset = rpcs.samp_off
                latOffset = rpcs.lat_off
                longOffset = rpcs.long_off
                heightOffset = rpcs.height_off
                lineScale = rpcs.line_scale
                sampScale = rpcs.samp_scale
                latScale = rpcs.lat_scale
                longScale = rpcs.long_scale
                heightScale = rpcs.height_scale
                lineNumCoef = rpcs.line_num_coeff
                lineDenCoef = rpcs.line_den_coeff
                sampNumCoef = rpcs.samp_num_coeff
                sampDenCoef = rpcs.samp_den_coeff
                rpc_info = [lineOffset, sampOffset, latOffset, longOffset,
                            heightOffset, lineScale, sampScale, latScale,
                            longScale, heightScale] + (lineNumCoef) + (lineDenCoef) + (sampNumCoef) + (sampDenCoef)
                rpc_info = str(rpc_info).replace("[", "{").replace("]", "}").replace("(", "{").replace(")", "}")
            elif os.path.exists(oriName.replace(".tiff", ".rpb").replace(".tif", ".rpb")):
                rpb_file = oriName.replace(".tiff", ".rpb").replace(".tif", ".rpb")
                rpc_info = readrpbrpc.run(rpb_file)
            else:
                rpc_info = None
        else:
            raise Exception("File type not supported!")

    # ori_dataset.close()
    if signal is not None and signal.stop_flag is True:  # 停止标记
        signal.mySignal.emit(-2)
        return None

    # 写入新影像，同时写入矩阵大小、坐标信息（地理、投影）
    # 设置为rpc的spatial reference
    with rasterio.open(saveName,
                       'w',
                       driver=saveType,
                       height=image_MATRIX.shape[0],
                       width=image_MATRIX.shape[1],
                       count=image_MATRIX.shape[2],
                       dtype=dtype,
                       interleave=interleave,
                       crs=crs,
                       transform=transform,
                       nodata=data_ignore_value) as dataset:


        # 逐波段写入数据，并传递信号
        for i in range(image_MATRIX.shape[2]):
            dataset.write(image_MATRIX[:, :, i], i + 1)

        if saveType.upper() in ["ENVI"]:
            # 更新头文件信息
            if data_gain_values is not None:
                dataset.update_tags(ns="ENVI", data_gain_values=data_gain_values)
                print("Finish update data_gain_values")
            if data_offset_values is not None:
                dataset.update_tags(ns="ENVI", data_offset_values=data_offset_values)
                print("Finish update data_offset_values")
            if fwhm is not None:
                dataset.update_tags(ns="ENVI", fwhm=fwhm)
                print("Finish update fwhm")
            if rpc_info is not None:
                dataset.update_tags(ns="ENVI", rpc_info=rpc_info)
                print("Finish update rpc_info")
            if wavelength is not None:
                dataset.update_tags(ns="ENVI", wavelength=wavelength)
                print("Finish update wavelength")
            if wavelength_units is not None:
                dataset.update_tags(ns="ENVI", wavelength_units=wavelength_units)
                print("Finish update wavelength_units")
            if sensor_type is not None:
                dataset.update_tags(ns="ENVI", sensor_type=sensor_type)
            print("Finish update sensor_type")
        elif saveType.upper() in ["GTIFF"]:
            if rpc_info is not None:
                # 设置geotiff的空间参考为rpc
                dataset.update_tags(ns="RPC", ATORPC=rpc_info)
                print("Finish update rpc_info")
            if os.path.exists(oriName.replace(".tiff", ".rpb").replace(".tif", ".rpb")):
                src_rpb = oriName.replace(".tiff", ".rpb").replace(".tif", ".rpb")
                dst_rpb = saveName.replace(".tiff", ".rpb").replace(".tif", ".rpb").replace(".geotiff", ".rpb")
                # copy
                shutil.copy(src_rpb, dst_rpb)


def create_image(saveName,
                 image_MATRIX,
                 saveType="ENVI",
                 wavelength=None,
                 gain=None,
                 offset=None,
                 fwhm=None,
                 dtype=None,
                 interleave=None,
                 signal=None,
                 crs=None,
                 rpc=None,
                 transform=None):
    if dtype is None:
        dtype = image_MATRIX.dtype  # 根据numpy矩阵设置数据类型
    if saveType.upper() not in ["ENVI", "GTIFF"]:
        raise ValueError("saveType must be ENVI or GTiff")

    if signal is not None and signal.stop_flag is True:  # 停止标记
        signal.mySignal.emit(-2)
        return None

    # 写入新影像，同时写入矩阵大小、坐标信息（地理、投影）
    with rasterio.open(saveName,
                       'w',
                       driver=saveType,
                       height=image_MATRIX.shape[0],
                       width=image_MATRIX.shape[1],
                       count=image_MATRIX.shape[2],
                       dtype=dtype,
                       fwhm=fwhm,
                       wavelength=wavelength,
                       rpc=rpc,
                       interleave=interleave,
                       gain=gain,
                       offset=offset,
                       crs=crs,
                       transform=transform) as dataset:

        # 逐波段写入数据，并传递信号
        for i in range(image_MATRIX.shape[2]):
            print("正在写入第{}波段".format(i + 1))
            if signal is not None and signal.stop_flag is True:  # 停止标记
                signal.mySignal.emit(-2)
                return None

            dataset.write(image_MATRIX[:, :, i], i + 1)
            if signal is not None:
                signal.mySignal.emit(int((i + 1) / image_MATRIX.shape[2] * 100))


def saveimage(dataset, filename_out, filename_in):
    if len(dataset.shape) > 2:
        [rows, cols, nb] = dataset.shape
    else:
        [rows, cols] = dataset.shape
        nb = 1
        dataset = dataset.reshape(rows, cols, 1)
    # [rows, cols,nb] = dataset.shape

    outform = str(filename_out)

    format = "ENVI"
    driver = gdal.GetDriverByName(format)
    gdal.AllRegister()
    outDataset = driver.Create(outform, cols, rows, nb, gdal.GDT_Float32)

    for i in range(nb):
        outDataset.GetRasterBand(i + 1).WriteArray(dataset[:, :, i], 0, 0)
    filename_in = gdal.Open(filename_in)
    geoTransform = filename_in.GetGeoTransform()
    outDataset.SetGeoTransform(geoTransform)
    proj = filename_in.GetProjection()
    outDataset.SetProjection(proj)
    print('SAVE!')
    return None


if __name__ == "__main__":
    oriName = r"F:\kewei2023\deep_learning_models\landuse_classification\data\GF2_PMS1_E121.0_N31.2_20190124_L1A0003784990-MSS1.tiff"
    saveName = r"F:\kewei2023\deep_learning_models\landuse_classification\data\GF2_PMS1_E121.0.tiff"

    image_MATRIX = read_image(oriName)  # row, col, band
    # write_image(oriName, saveName, image_MATRIX, saveType="ENVI", interleave="BAND")
    write_image(oriName, saveName, image_MATRIX, saveType="GTiff", interleave="BAND")
