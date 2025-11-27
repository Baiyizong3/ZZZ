# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : show_RGB.py
# Time       : 2024/8/15 下午9:15
# Author     : Renjie Ji
# Email      : busbyjrj@gmail.com
# Description:
# Reference  :
"""

from osgeo import gdal
import numpy as np


def match_RGB_file(image_name, image_satellite, image_sensor):
    match image_satellite:
        case 'GF1':
            match image_sensor:
                case 'WFV':
                    RGB_suffix = None
                case 'PMS':
                    if image_name.split('_')[1] == 'PMS1':
                        RGB_suffix = "MSS1"
                    else:
                        RGB_suffix = "MSS2"
        case 'GF2':
            match image_sensor:
                case 'PMS':
                    if image_name.split('_')[1] == 'PMS1':
                        RGB_suffix = "MSS1"
                    else:
                        RGB_suffix = "MSS2"
        case 'GF5':
            match image_sensor:
                case 'AHSI':
                    RGB_suffix = "VN"
        case 'GF5A':
            match image_sensor:
                case 'AHSI':
                    RGB_suffix = "VN"
        case 'GF5B':
            match image_sensor:
                case 'AHSI':
                    RGB_suffix = "VN"
        case 'GF6':
            match image_sensor:
                case 'WFV':
                    RGB_suffix = None
                case 'PMS':
                    RGB_suffix = "MUX"
        case 'ZY1-02D':
            match image_sensor:
                case 'AHSI':
                    RGB_suffix = "VN"
                case 'VNIC':
                    RGB_suffix = "MUX"
        case 'ZY1-02E':
            match image_sensor:
                case 'AHSI':
                    RGB_suffix = "VN"
                case 'VNIC':
                    RGB_suffix = "MUX"

    if image_sensor in ["AHSI"]:
        RGB_name = image_name + "_" + RGB_suffix + "_atomosphere_coorection.tif"
    else:
        if RGB_suffix is not None:
            RGB_name = image_name + "-" + RGB_suffix + "_atomosphere_coorection.tif"
        else:
            RGB_name = image_name + "_atomosphere_coorection.tif"
    return RGB_name


if __name__ == "__main__":
    image_name = "GF1_PMS1_E121.2_N30.8_20210313_L1A0005534869"
    RGB_name = match_RGB_file(image_name)
    print(RGB_name)

#
# # select RGB bands from the image matrix
# def show_RGB(data_folder, dst_name, RGB_bands):
#     """
#     :param image: image matrix
#     :param RGB_bands: RGB bands
#     :return: RGB image matrix
#     """
#     # if isinstance(image, str):
#     #     image_MATRIX = gdal.Open(image).ReadAsArray()
#     # elif isinstance(image, gdal.Dataset):
#     #     image_MATRIX = image.ReadAsArray()
#     # elif isinstance(image, np.ndarray):
#     #     image_MATRIX = image
#     # else:
#     #     raise ValueError('image type error')
#     #
#     # band, width, height = image_MATRIX.shape
#     # RGB_MATRIX = np.zeros((3, width, height), dtype=np.uint8)
#     # for i in range(3):
#     #     RGB_MATRIX[i] = image_MATRIX[RGB_bands[i] - 1]
#     # return RGB_MATRIX
#
