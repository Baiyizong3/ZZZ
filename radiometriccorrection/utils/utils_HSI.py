# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : utils_HSI.py
# Time       : 2022/12/14 10:59
# Author     : Renjie Ji
# Email      : busbyjrj@gmail.com
# Description:
# Reference  :
"""
import numpy as np
from matplotlib import pyplot as plt
from sklearn.decomposition import PCA
import matplotlib

matplotlib.use('Agg')


# 对高光谱数据 X 应用 PCA 变换
def applyPCA(X, numComponents):
    newX = np.reshape(X, (-1, X.shape[2]))  # h, w, c -> (h*w), c
    pca = PCA(n_components=numComponents, whiten=True)
    newX = pca.fit_transform(newX)
    newX = np.reshape(newX, (X.shape[0], X.shape[1], numComponents))  # (h*w), c_pca -> h, w, c_pca
    return newX


def display_dataset(arr_2d, palette=None, mask=None, saveName=None):
    """Convert an array of labels to RGB color-encoded image.

    Args:
        arr_2d: int 2D array of labels
        palette: dict of colors used (label number -> RGB tuple)

    Returns:
        arr_3d: int 2D images of color-encoded labels in RGB format

    """
    saveName = saveName if saveName is not None else 'test.png'

    # 设置显示的颜色
    if palette is None:
        # palette = {0: (255, 255, 255)}
        palette = {0: (0, 0, 0)}
        palette[1] = tuple((255, 0, 0))
        palette[2] = tuple((0, 255, 0))
        palette[3] = tuple((0, 0, 255))
        palette[4] = tuple((255, 255, 0))
        palette[5] = tuple((0, 255, 255))
        palette[6] = tuple((255, 0, 255))
        palette[7] = tuple((176, 48, 96))
        palette[8] = tuple((46, 139, 87))
        palette[9] = tuple((160, 32, 240))
        palette[10] = tuple((255, 126, 80))
        palette[11] = tuple((126, 255, 213))
        palette[12] = tuple((217, 191, 217))
        palette[13] = tuple((237, 0, 0))
        palette[14] = tuple((217, 112, 215))
        palette[15] = tuple((161, 80, 44))
        palette[16] = tuple((126, 255, 0))

        # 新的配色方案
        # palette[1] = tuple((141, 211, 199))  # 8dd3c7
        # palette[2] = tuple((255, 255, 179))  # ffffb3
        # palette[3] = tuple((190, 186, 218))  # bebada
        # palette[4] = tuple((251, 128, 114))  # fb8072
        # palette[5] = tuple((128, 177, 211))  # 80b1d3
        # palette[6] = tuple((253, 180, 98))  # fdb462
        # palette[7] = tuple((179, 222, 105))  # b3de69
        # palette[8] = tuple((252, 205, 229))  # fccde5
        # palette[9] = tuple((217, 217, 217))  # d9d9d9
        # palette[10] = tuple((188, 128, 189))  # bc80bd
        # palette[11] = tuple((204, 235, 197))  # ccebc5
        # palette[12] = tuple((255, 237, 111))  # ffed6f
        # palette[13] = tuple((224, 250, 100))  # e0fa64
        # palette[14] = tuple((115, 153, 206))  # 7399ce
        # palette[15] = tuple((189, 191, 77))  # bdbf4d
        # palette[16] = tuple((238, 124, 48))  # ee7c30

        palette = {v: k for k, v in palette.items()}

    arr_3d = np.zeros((arr_2d.shape[0], arr_2d.shape[1], 3), dtype=np.uint8)

    for i, c in palette.items():
        m = arr_2d == c
        arr_3d[m] = i

    # mask the backgroud value as black
    if mask is not None:
        m = mask == 0
        arr_3d[m] = 0

    dpi = 300
    fig = plt.figure(frameon=False)
    fig.set_size_inches(arr_3d.shape[1] * 2.0 / dpi, arr_3d.shape[0] * 2.0 / dpi)
    ax = plt.Axes(fig, [0., 0., 1., 1.])
    ax.set_axis_off()
    ax.xaxis.set_visible(False)
    ax.yaxis.set_visible(False)
    fig.add_axes(ax)
    ax.imshow(arr_3d)
    fig.savefig(saveName, dpi=dpi)

    return arr_3d


def display_image(image, saveName=None):
    # display the HSI image
    saveName = saveName if saveName is not None else 'test.png'

    dpi = 300
    fig = plt.figure(frameon=False)
    fig.set_size_inches(image.shape[1] * 2.0 / dpi, image.shape[0] * 2.0 / dpi)
    ax = plt.Axes(fig, [0., 0., 1., 1.])
    ax.set_axis_off()
    ax.xaxis.set_visible(False)
    ax.yaxis.set_visible(False)
    fig.add_axes(ax)
    ax.imshow(image)
    fig.savefig(saveName, dpi=dpi)
