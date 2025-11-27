# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : getmsspan.py
# Time       : 2023/7/28 17:00
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""
import os
import glob
            

# 读取tiff\rpc文件名称            
def getmsspanrpc(file_path, image_name):
    tiff_list = []
    rpc_list = []
    pan_tiff = False
    pan_rpc = False
    file_name = image_name
    if file_name.startswith('TRIPLESAT'):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*MS*{}.tif'.format(file_name[-3:]))))
            rpc_list.extend(glob.glob(os.path.join(root, '*MS*{}_rpc.txt'.format(file_name[-3:]))))
        pan_tiff = tiff_list[0].replace("MS", "PAN")
        pan_rpc = rpc_list[0].replace("MS", "PAN")
    elif file_name.startswith(('GF1_WFV', 'GF6_WFV')):
        tiff_list = [file_path + '/' + file_name + '.tiff']
        rpc_list = [file_path + '/' + file_name + '.rpb']
    elif file_name.startswith(('GF1_PMS', 'GF2')):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*MSS1.tiff')))
            tiff_list.extend(glob.glob(os.path.join(root, '*MSS2.tiff')))
            rpc_list.extend(glob.glob(os.path.join(root, '*MSS1.rpb')))
            rpc_list.extend(glob.glob(os.path.join(root, '*MSS2.rpb')))
        pan_tiff = tiff_list[0].replace("MSS", "PAN")
        pan_rpc = rpc_list[0].replace("MSS", "PAN")
    elif file_name.startswith('GF3'):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*.tiff')))
            rpc_list.extend(glob.glob(os.path.join(root, '*.rpc')))
    elif file_name.startswith('GF4_IRS'):
        tiff_list = [file_path + '/' + file_name + '.tiff']
        rpc_list = [file_path + '/' + file_name + '.rpb']
    elif file_name.startswith('GF4_PMI'):
        tiff_list = [file_path + '/' + file_name[:6] + 'S' + file_name[7:] + '.tiff']
        rpc_list = [file_path + '/' + file_name[:6] + 'S' + file_name[7:] + '.rpb']
        pan_tiff = tiff_list[0].replace("PMS", "IRS")
        pan_rpc = rpc_list[0].replace("PMS", "IRS")
    elif file_name.startswith('GF5_AHSI'):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*VN.geotiff')))
            rpc_list.extend(glob.glob(os.path.join(root, '*VN.rpb')))
        pan_tiff = tiff_list[0].replace("VN", "SW")
        pan_rpc = rpc_list[0].replace("VN", "SW")
    elif file_name.startswith(('GF1C', 'GF6_PMS', 'ZY02C_PMS', 'ZY1E_VNIC', 'SV1')):
        tiff_list = [file_path + '/' + file_name + '-MUX.tiff']
        rpc_list = [file_path + '/' + file_name + '-MUX.rpb']
        pan_tiff = tiff_list[0].replace("MUX", "PAN")
        pan_rpc = rpc_list[0].replace("MUX", "PAN")
    elif file_name.startswith('ZY1E_AHSI'):
        tiff_list = [file_path + '/' + file_name + '_VN.tiff']
        rpc_list = [file_path + '/' + file_name + '_VN.rpb']
        pan_tiff = tiff_list[0].replace("VN", "SW")
        pan_rpc = rpc_list[0].replace("VN", "SW")
    elif file_name.startswith(('ZY1F_AHSI', 'GF5A', 'GF5B')):
        tiff_list = [file_path + '/' + file_name + '_VN.tif']
        rpc_list = [file_path + '/' + file_name + '_VN.rpb']
        pan_tiff = tiff_list[0].replace("VN", "SW")
        pan_rpc = rpc_list[0].replace("VN", "SW")
    elif file_name.startswith(('ZY1F_IRS')):
        # tql补充,但ZY1F_IRS不是彩色影像
        tiff_list = [file_path + '/' + file_name + '.sensor1.tiff']
        rpc_list = [file_path + '/' + file_name + '.sensor1.rpb']
        pan_tiff = tiff_list[0].replace("sensor1", "sensor2")
        pan_rpc = rpc_list[0].replace("sensor1", "sensor2")
        
    elif file_name.startswith(('zy30', 'GF701')):
        tiff_list = [file_path + '/' + file_name + '.tif']
        rpc_list = [file_path + '/' + file_name + '_rpc.txt']
    elif file_name.startswith('JL1'):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*MSS.tif')))
            rpc_list.extend(glob.glob(os.path.join(root, '*MSS_rpc.txt')))
        pan_tiff = tiff_list[0].replace("MSS", "PAN")
        pan_rpc = rpc_list[0].replace("MSS", "PAN")
    elif file_name.startswith('Flight'):
        tiff_list = [file_path + '/' + file_name + '.dat']
        rpc_list = []
    if len(rpc_list) == 0:
        rpc = None
    else:
        rpc = rpc_list[0]
    return tiff_list[0], rpc, pan_tiff, pan_rpc

