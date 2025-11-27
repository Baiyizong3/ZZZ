# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : getxmlrpctiffjpg.py
# Time       : 2023/7/6 18:30
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""
import os
import glob


# 读取xml文件名称
def getxml(file_path):
    xml_list = []
    file_name = os.path.basename(file_path)
    if file_name.startswith('TRIPLESAT'):
        for root, dirs, files in os.walk(file_path):
            xml_list.extend(glob.glob(os.path.join(root, '*MS*meta.xml')))
            xml_list.extend(glob.glob(os.path.join(root, 'PAN*meta.xml')))
    elif file_name.startswith(('GF1_WFV', 'GF6_PMS', 'GF6_WFV', 'GF1C', 'GF5A', 'GF5B', 'ZY1E', 'ZY1F_AHSI', 'ZY02C', 'zy30', 'GF701', 'Flight')):
        xml_list = [file_path + '/' + file_name + '.xml']
    elif file_name.startswith(('GF2', 'GF1_PMS')):
        for root, dirs, files in os.walk(file_path):
            xml_list.extend(glob.glob(os.path.join(root, '*MSS1.xml')))
            xml_list.extend(glob.glob(os.path.join(root, '*PAN1.xml')))
            xml_list.extend(glob.glob(os.path.join(root, '*MSS2.xml')))
            xml_list.extend(glob.glob(os.path.join(root, '*PAN2.xml')))
    elif file_name.startswith(('GF3', 'ZY1F_IRS', 'JL1', 'H1', 'HAM1', 'HGM2')):
        for root, dirs, files in os.walk(file_path):
            xml_list.extend(glob.glob(os.path.join(root, '*meta.xml')))
    elif file_name.startswith('GF4'):
        xml_list = [file_path + '/' + file_name[:6] + 'S' + file_name[7:] + '.xml']
    elif file_name.startswith('GF5_VIMS'):
        xml_list = [file_path + '/' + file_name + '.XML']
    elif file_name.startswith(('GF5_AHSI', 'LC')):
        for root, dirs, files in os.walk(file_path):
            xml_list.extend(glob.glob(os.path.join(root, '*.xml')))
    elif file_name.startswith('SV1'):
        for root, dirs, files in os.walk(file_path):
            xml_list.extend(glob.glob(os.path.join(root, '*MUX.xml')))
            xml_list.extend(glob.glob(os.path.join(root, '*PAN.xml')))
            
    return xml_list
            

# 读取rpc文件名称            
def getrpc(file_path):
    rpc_rectify = None
    rpc_list = []
    file_name = os.path.basename(file_path)
    if file_name.startswith('TRIPLESAT'):
        for root, dirs, files in os.walk(file_path):
            rpc_list.extend(glob.glob(os.path.join(root, '*MS*rpc.txt')))
    elif file_name.startswith(('GF1_WFV', 'GF6_WFV')):
        rpc_list = [file_path + '/' + file_name + '.rpb']
    elif file_name.startswith(('GF2', 'GF1_PMS')):
        for root, dirs, files in os.walk(file_path):
            rpc_list.extend(glob.glob(os.path.join(root, '*MSS1.rpb')))
            rpc_list.extend(glob.glob(os.path.join(root, '*MSS2.rpb')))
    elif file_name.startswith('GF3'):
        for root, dirs, files in os.walk(file_path):
            rpc_list.extend(glob.glob(os.path.join(root, '*.rpc')))
    elif file_name.startswith('GF4'):
        rpc_list = [file_path + '/' + file_name[:6] + 'S' + file_name[7:] + '.rpb']
    elif file_name.startswith('GF5_AHSI'):
        for root, dirs, files in os.walk(file_path):
            rpc_list.extend(glob.glob(os.path.join(root, '*SW.rpb')))
    elif file_name.startswith('GF5_VIMS'):
        rpc_list = [file_path + '/' + file_name + '_B7.rpb']
    elif file_name.startswith(('GF6_PMS', 'GF1C', 'ZY1E_VNIC', 'ZY02C_PMS', 'SV1')):
        rpc_list = [file_path + '/' + file_name + '-MUX.rpb']
    elif file_name.startswith(('GF5A', 'GF5B', 'ZY1E_AHSI', 'ZY1F_AHSI')):
        rpc_list = [file_path + '/' + file_name + '_VN.rpb']
    elif file_name.startswith('ZY1F_IRS'):
        rpc_list = [file_path + '/' + file_name + '.sensor1.rpb']
    elif file_name.startswith(('zy30', 'GF701')):
        rpc_list = [file_path + '/' + file_name + '_rpc.txt']
    elif file_name.startswith('JL1'):
        for root, dirs, files in os.walk(file_path):
            rpc_list.extend(glob.glob(os.path.join(root, '*MSS_rpc.txt')))
    elif file_name.startswith(('HAM1', 'HGM2')):
        for root, dirs, files in os.walk(file_path):
            rpc_list.extend(glob.glob(os.path.join(root, '*_B01_*_rpc.txt')))
    if len(rpc_list) == 0:
        rpc_rectify = True
    return rpc_list, rpc_rectify
            

# 读取tiff文件名称            
def gettiff(file_path):
    tiff_list = []
    file_name = os.path.basename(file_path)
    if file_name.startswith('TRIPLESAT'):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*MS*.tif')))
    elif file_name.startswith(('GF1_WFV', 'GF6_WFV', 'H1')):
        tiff_list = [file_path + '/' + file_name + '.tiff']
    elif file_name.startswith(('GF2', 'GF1_PMS')):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*MSS1.tiff')))
            tiff_list.extend(glob.glob(os.path.join(root, '*MSS2.tiff')))
    elif file_name.startswith('GF3'):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*.tiff')))
    elif file_name.startswith('GF4'):
        tiff_list = [file_path + '/' + file_name[:6] + 'S' + file_name[7:] + '.tiff']
    elif file_name.startswith('GF5_AHSI'):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*SW.geotiff')))
    elif file_name.startswith('GF5_VIMS'):
        tiff_list = [file_path + '/' + file_name + '_B7.tiff']
    elif file_name.startswith(('GF6_PMS', 'GF1C', 'ZY1E_VNIC', 'ZY02C_PMS', 'SV1')):
        tiff_list = [file_path + '/' + file_name + '-MUX.tiff']
    elif file_name.startswith(('GF5A', 'GF5B', 'ZY1F_AHSI')):
        tiff_list = [file_path + '/' + file_name + '_VN.tif']
    elif file_name.startswith('ZY1E_AHSI'):
        tiff_list = [file_path + '/' + file_name + '_VN.tiff']
    elif file_name.startswith('ZY1F_IRS'):
        tiff_list = [file_path + '/' + file_name + '.sensor1.tiff']
    elif file_name.startswith(('zy30', 'GF701')):
        tiff_list = [file_path + '/' + file_name + '.tif']
    elif file_name.startswith('JL1'):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*MSS.tif')))
    elif file_name.startswith(('HAM1', 'HGM2')):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*_B01_*.tif')))
    elif file_name.startswith('ZY02C_HRC'):
        tiff_list = [file_path + '/' + file_name + '_merge.tiff']
    elif file_name.startswith('LC'):
        for root, dirs, files in os.walk(file_path):
            tiff_list.extend(glob.glob(os.path.join(root, '*_B4.TIF')))
    elif file_name.startswith('Flight'):
        tiff_list = [file_path + '/' + file_name + '.dat']
    return tiff_list[0]


# 读取jpg文件名称
def getjpg(file_path):
    jpg_list = []
    file_name = os.path.basename(file_path)
    if file_name.startswith('TRIPLESAT'):
        for root, dirs, files in os.walk(file_path):
            jpg_list.extend(glob.glob(os.path.join(root, '*MS*browser.jpg')))
    elif file_name.startswith(('GF1_WFV', 'GF6', 'GF1C', 'GF5_VIMS', 'GF5A', 'GF5B', 'ZY1E', 'ZY1F', 'ZY02C_PMS', 'H1', 'Flight')):
        jpg_list = [file_path + '/' + file_name + '.jpg']
    elif file_name.startswith(('GF2', 'GF1_PMS')):
        for root, dirs, files in os.walk(file_path):
            jpg_list.extend(glob.glob(os.path.join(root, '*MSS1.jpg')))
            jpg_list.extend(glob.glob(os.path.join(root, '*MSS2.jpg')))
    elif file_name.startswith('GF3'):
        for root, dirs, files in os.walk(file_path):
            jpg_list.extend(glob.glob(os.path.join(root, '*' + file_name.split('_')[-1] + '.jpg')))
    elif file_name.startswith('GF4'):
        jpg_list = [file_path + '/' + file_name[:6] + 'S' + file_name[7:] + '.jpg']
    elif file_name.startswith('GF5_AHSI'):
        jpg_list = [file_path + '/' + file_name + '.Browse.jpg']
    elif file_name.startswith(('zy30', 'GF701')):
        jpg_list = [file_path + '/' + file_name + '_pre.jpg']
    elif file_name.startswith('JL1'):
        for root, dirs, files in os.walk(file_path):
            jpg_list.extend(glob.glob(os.path.join(root, '*MSS.jpg')))
    elif file_name.startswith('SV1'):
        for root, dirs, files in os.walk(file_path):
            jpg_list.extend(glob.glob(os.path.join(root, '*MUX.jpg')))
    elif file_name.startswith(('HAM1', 'HGM2')):
        for root, dirs, files in os.walk(file_path):
            jpg_list.extend(glob.glob(os.path.join(root, '*_B01_*.jpg')))
    elif file_name.startswith('ZY02C_HRC'):
        jpg_list = [file_path + '/' + file_name + '_merge.jpg']
    if len(jpg_list) == 0:
        jpg = None
    else:
        jpg = jpg_list[0]
    return jpg
    
    
# 读取png文件名称
def getpng(file_path):
    png_list = []
    file_name = os.path.basename(file_path)
    png = None
    if file_name.startswith('TRIPLESAT'):
        for root, dirs, files in os.walk(file_path):
            png_list.extend(glob.glob(os.path.join(root, '*MS*browser.png')))
            png = png_list[0]
    if file_name.startswith('SV1'):
        for root, dirs, files in os.walk(file_path):
            png_list.extend(glob.glob(os.path.join(root, '*MUX.png')))
            png = png_list[0]
    elif file_name.startswith('ZY02C_HRC'):
        png_list = [file_path + '/' + file_name + '_merge.jpg']
    return png
    
  