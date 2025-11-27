# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : read_image_GDAL.py
# Time       : 2022/4/25 10:03
# Author     : Renjie Ji
# Email      : busbyjrj@gmail.com
# Description:
# Reference  :
"""

import rasterio
import numpy as np
from osgeo import gdal


def stretch_image(image_MATRIX, percent=2):
    """
    stretch the image to 0-255
    :param image_MATRIX:
    :return:
    """
    # MAX = np.max(image_MATRIX)
    # MIN = np.min(image_MATRIX)
    _, _, nb = image_MATRIX.shape
    image_matrix = np.zeros((image_MATRIX.shape))
    for i in range(nb):
        MAX = np.percentile(image_MATRIX[:, :, i], 100 - percent)
        MIN = np.percentile(image_MATRIX[:, :, i], percent)
        image_MATRIX[:, :, i][np.where(image_MATRIX[:, :, i] > MAX)] = MAX
        image_MATRIX[:, :, i][np.where(image_MATRIX[:, :, i] < MIN)] = MIN
        image_matrix[:, :, i] = (image_MATRIX[:, :, i] - MIN) * 255 / (MAX - MIN)
    return image_matrix.astype(np.uint8)


def read_image(fileName, bands: list = None, signal=None):
    """
    read image with GDAL (rasterio)
    :param fileName:
    :param bands:
    :return:
    """
    if signal is not None and signal.stop_flag is True:  # 提前终止标记
        signal.mySignal.emit("-2")
        return None

    if bands is not None and len(bands) == 3 and bands[0] == bands[1] and bands[1] == bands[2]:
        bands = [bands[0]]

    with rasterio.open(fileName) as dataset:
        image_MATRIX = dataset.read(bands)
        image_MATRIX = image_MATRIX.transpose(1, 2, 0)  # -->  cols, rows, bands

        info = dataset.tags(ns="ENVI")
        classes = info.get("classes")
        class_lookup = info.get("class_lookup")

        if signal is not None and signal.stop_flag is True:  # 提前终止标记
            signal.mySignal.emit("-2")
            return None

        if classes is not None and class_lookup is not None:
            class_lookup = class_lookup.replace("{", "").replace("}", "").replace(" ", "").split(",")
            class_lookup = [int(i) for i in class_lookup]
            classes = [int(i) for i in range(int(classes))]
            new_MATRIX_1 = np.zeros((image_MATRIX.shape[0], image_MATRIX.shape[1]))
            new_MATRIX_2 = np.zeros((image_MATRIX.shape[0], image_MATRIX.shape[1]))
            new_MATRIX_3 = np.zeros((image_MATRIX.shape[0], image_MATRIX.shape[1]))
            for i in classes:
                if signal is not None and signal.stop_flag is True:  # 提前终止标记
                    signal.mySignal.emit("-2")
                    return None

                new_MATRIX_1[image_MATRIX[:, :, 0] == classes[i]] = class_lookup[i * 3 + 0]
                new_MATRIX_2[image_MATRIX[:, :, 0] == classes[i]] = class_lookup[i * 3 + 1]
                new_MATRIX_3[image_MATRIX[:, :, 0] == classes[i]] = class_lookup[i * 3 + 2]

            if signal is not None and signal.stop_flag is True:  # 提前终止标记
                signal.mySignal.emit("-2")
                return None

            image_MATRIX = np.array([new_MATRIX_1, new_MATRIX_2, new_MATRIX_3]).transpose((1, 2, 0))

    return image_MATRIX


def read_image_advanced(fileName, bands=None, xoff=None, yoff=None, xsize=None, ysize=None, signal=None):
    """
    读取影像，指定行列号、波段
    :param fileName:
    :param bands:
    :param xoff:
    :param yoff:
    :param xsize:
    :param ysize:
    :return:
    """
    dataset = gdal.Open(fileName)
    if bands is None:
        if signal is not None and signal.stop_flag is True:  # 提前终止标记
            signal.mySignal.emit("-2")
            return
        image_MATRIX = dataset.ReadAsArray(xoff, yoff, xsize, ysize)
        if len(image_MATRIX.shape) == 2:
            image_MATRIX = np.expand_dims(image_MATRIX, axis=2)
            return image_MATRIX
        image_MATRIX = image_MATRIX.transpose((1, 2, 0))
        return image_MATRIX
    else:
        image_MATRIX = np.zeros((ysize, xsize, len(bands)))
        for index, band in enumerate(bands):
            if signal is not None and signal.stop_flag is True:  # 提前终止标记
                signal.mySignal.emit("-2")
                return

            band_data = dataset.GetRasterBand(band).ReadAsArray(xoff, yoff, xsize, ysize)
            image_MATRIX[:, :, index] = band_data
        image_MATRIX = image_MATRIX.transpose((1, 0, 2))  # rows, cols, bands (GDAL) --> cols, rows, bands
        return image_MATRIX


def read_image_header(fileName):
    """
    读取影像头文件
    :param fileName:
    :return:
    """
    dataset = rasterio.open(fileName)
    nb = len(dataset.indexes)
    rows = dataset.height
    cols = dataset.width
    info = dataset.tags(ns="ENVI")
    wavelength = info.get("wavelength")
    if wavelength is not None:
        wavelength = wavelength.replace("{", "").replace("}", "").replace(" ", "").split(",")
    dtype = dataset.meta["dtype"]
    interleave = dataset.interleaving
    if str(dataset.interleaving) == "Interleaving.band":
        interleave = "BSQ"
    elif str(dataset.interleaving) == "Interleaving.pixel":
        interleave = "BIP"
    elif str(dataset.interleaving) == "Interleaving.line":
        interleave = "BIL"
    rpc = dataset.rpcs

    return nb, rows, cols, wavelength, dtype, interleave, rpc


def image_is_classification(fileName):
    """
    判断影像是否是分类影像
    :param fileName:
    :return:
    """
    dataset = rasterio.open(fileName)
    info = dataset.tags(ns="ENVI")
    classes = info.get("classes")
    if classes is None:
        return False
    else:
        return True


if __name__ == "__main__":
    import time

    start = time.time()
    fileName = r"E:\航天五院_CAST\RS-GUI\test_data\ZY1F_data\1.解码后L0数据\ZY1F_AHSI_SWIR_20220127_787_112_L00000006414\ZY1F_AHSI_SWIR_20220127_787_112_L00000006414_L0.img"
    # fileName = r"../test_data/test_BIL.img"
    # fileName = r"../test_data/GF5.dat"
    # image_MATRIX = read_image_advanced(fileName, xoff=1, yoff=0, xsize=1982, ysize=2083, bands=[1, 2, 3])  #
    # image_MATRIX = read_image(fileName, bands=[1, 2, 3])
    image_MATRIX = read_image(fileName)
    # image_info = read_image_header(fileName)
    print(time.time() - start)
