# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : stretchimage.py
# Time       : 2023/7/31 19:30
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""
import numpy as np

def stretch_image(image_MATRIX):
    """
    stretch the image to 0-255
    :param image_MATRIX:
    :return:
    """
    # MAX = np.max(image_MATRIX)
    # MIN = np.min(image_MATRIX)
    
    # 多波段拉伸
    if image_MATRIX.ndim == 3:    
        _, _, nb = image_MATRIX.shape
        image_matrix = np.zeros((image_MATRIX.shape))
        for i in range(nb):
            image_MATRIX_i = image_MATRIX[:, :, i]
            image_matrix_none = image_MATRIX_i > -9999
            image_MATRIX_true = image_MATRIX_i[image_MATRIX_i > -9999]
            MAX = np.percentile(image_MATRIX_true, 98)
            MIN = np.percentile(image_MATRIX_true, 2)
            image_MATRIX[:, :, i][np.where(image_MATRIX[:, :, i] > MAX)] = MAX
            image_MATRIX[:, :, i][np.where(image_MATRIX[:, :, i] < MIN)] = MIN
            image_matrix[:, :, i] = (image_MATRIX[:, :, i] - MIN) * 255 / (MAX - MIN)
            image_matrix[:, :, i][np.where(image_matrix_none == False)] = -9999
    # 单波段拉伸
    else:
        image_matrix = np.zeros((image_MATRIX.shape))
        image_matrix_none = image_MATRIX > -9999
        image_MATRIX_true = image_MATRIX[image_MATRIX > -9999]
        MAX = np.percentile(image_MATRIX_true, 98)
        MIN = np.percentile(image_MATRIX_true, 2)
        image_MATRIX[np.where(image_MATRIX > MAX)] = MAX
        image_MATRIX[np.where(image_MATRIX < MIN)] = MIN
        image_matrix = (image_MATRIX - MIN) * 255 / (MAX - MIN)
        image_matrix[np.where(image_matrix_none == False)] = -9999
    return image_matrix.astype(np.int16)

def stretch_image_1(image_MATRIX):
    """
    stretch the image to -1-1
    :param image_MATRIX:
    :return:
    """
    image_matrix = np.zeros((image_MATRIX.shape))
    image_MATRIX_true = image_MATRIX[image_MATRIX > -9999]
    MAX = np.percentile(image_MATRIX_true, 98)
    MIN = np.percentile(image_MATRIX_true, 2)
    image_MATRIX[np.where(image_MATRIX > MAX)] = MAX
    image_MATRIX[np.where(image_MATRIX < MIN)] = MIN
    image_matrix = (image_MATRIX - MIN) * 2 / (MAX - MIN) - 1
    return image_matrix.astype(np.float32)