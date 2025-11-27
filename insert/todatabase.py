# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : xmlread.py
# Time       : 2023/4/3 20:30
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""
import os
import glob
from lxml import etree
import readrpbrpc
from osgeo import gdal, osr
import geopandas as gpd
from shapely import geometry
from PIL import Image
import numpy as np
import operator
import pytz
import datetime
import uuid
import pandas as pd
import getxmlrpctiffjpg
import getmsspan
import copy
import sys
from rpc_correction import run
import geoserver
from stretchimage import stretch_image
from pyproj import Transformer

# 解决proj报错
os.environ['PROJ_LIB'] = '/opt/conda/share/proj'


# 路径名称截短，将字段名称从最短叶子节点标签名开始，不断补充前缀内容，保证各个字段名称之间不冲突
def cutdown(xpath_extra_removed):
    conflict = True
    columns = []
    data = []
    for i in xpath_extra_removed:
        columns.append(i[-2])
        data.append(i[-1])
    num = [-2] * len(columns)
    # 循环遍历各字段，找到所有冲突字段并补充前缀内容，直至不冲突
    while conflict is True:
        for i in range(0, len(columns)):
            conflict = False
            index = [i]
            for j in range(i + 1, len(columns)):
                if operator.eq(columns[i], columns[j]) is True:
                    conflict = True
                    index.append(j)
            if conflict is True:
                for x in index:
                    num[x] = num[x] - 1
                    columns[x] = xpath_extra_removed[x][num[x]] + '_' + columns[x]
    return data, columns


# 路径名称去重
def removeduplication(xpath_extra):
    xpath_extra_removed = xpath_extra
    # 遍历各字段，若路径名称相同，重复路径的命名方式为'原名称'+‘_’+‘0’\'原名称'+‘_’+'1'\'原名称'+‘_’+'2'\'原名称'+‘_’+'3'以此类推
    for i in range(0, len(xpath_extra_removed)):
        num = 1
        judge = False
        for j in range(i + 1, len(xpath_extra_removed)):
            i1 = xpath_extra_removed[i][:-1]
            j1 = xpath_extra_removed[j][:-1]
            if operator.eq(i1, j1) is True:
                judge = True
                str = '%d' % num
                xpath_extra_removed[j][-2] = i1[-1] + '_' + str
                num = num + 1
        if judge is True:
            xpath_extra_removed[i][-2] = i1[-1] + '_' + '0'
    return xpath_extra_removed


# tiff四至点行列号转经纬度
def rpctransformpoint(tiff_path, rpc):
    dataset_tiff = gdal.Open(tiff_path)
    # 行数
    col = dataset_tiff.RasterXSize
    # 列数
    row = dataset_tiff.RasterYSize
    # 行列号转换为经纬度
    dataset_tiff.SetMetadata(rpc, "RPC")
    tr = gdal.Transformer(dataset_tiff, None, ['METHOD=RPC'])
    dataset_tiff = None
    (success, topleft) = tr.TransformPoint(0, 0, 0)
    (success, topright) = tr.TransformPoint(0, col, 0)
    (success, bottomleft) = tr.TransformPoint(0, 0, row)
    (success, bottomright) = tr.TransformPoint(0, col, row)
    points = [topleft, topright, bottomright, bottomleft]
    # 检索表中的geometry字段
    map_data = gpd.GeoDataFrame(
        data=None, geometry=gpd.GeoSeries(
            [geometry.Polygon([(topleft[0], topleft[1]), (topright[0], topright[1]),
                               (bottomright[0], bottomright[1]), (bottomleft[0], bottomleft[1]),
                               (topleft[0], topleft[1])])], index=['geometry'])
    )
    return map_data, points


# 对jpg文件进行RPC正射校正
def rpcrectify(file_name, tiff_path, rpc, jpg_path):
    dataset_tiff = gdal.Open(tiff_path)
    # 行数
    col = dataset_tiff.RasterXSize
    # 列数
    row = dataset_tiff.RasterYSize
    # 行列号转换为经纬度
    dataset_tiff.SetMetadata(rpc, "RPC")
    tr = gdal.Transformer(dataset_tiff, None, ['METHOD=RPC'])
    dataset_tiff = None
    (success, topleft) = tr.TransformPoint(0, 0, 0)
    (success, topright) = tr.TransformPoint(0, col, 0)
    (success, bottomleft) = tr.TransformPoint(0, 0, row)
    (success, bottomright) = tr.TransformPoint(0, col, row)
    points = [topleft, topright, bottomright, bottomleft]
    # 检索表中的geometry字段
    map_data = gpd.GeoDataFrame(
        data=None, geometry=gpd.GeoSeries(
            [geometry.Polygon([(topleft[0], topleft[1]), (topright[0], topright[1]),
                               (bottomright[0], bottomright[1]), (bottomleft[0], bottomleft[1]),
                               (topleft[0], topleft[1])])], index=['geometry'])
    )
    polygon = [(topleft[0], topleft[1]), (topright[0], topright[1]),
               (bottomright[0], bottomright[1]), (bottomleft[0], bottomleft[1])]
    dataset_jpg = gdal.Open(jpg_path)
    im_width = dataset_jpg.RasterXSize
    im_height = dataset_jpg.RasterYSize
    # 创建四个角点的图片坐标
    polygon2 = [[0, 0], [im_width, 0], [im_width, im_height], [0, im_height]]
    # 根据四个角点的坐标，创建GCPs
    gcps_list = []
    for i in range(len(polygon)):
        gcps_list.append(gdal.GCP(polygon[i][0], polygon[i][1], 0, polygon2[i][0], polygon2[i][1]))
    sr = osr.SpatialReference()
    sr.ImportFromEPSG(4326)
    dataset_jpg.SetGCPs(gcps_list, sr.ExportToWkt())
    suffix = os.path.splitext(tiff_path)
    tif_path = suffix[0] + '_browser.tif'
    options = gdal.WarpOptions(
        dstSRS='EPSG:4326',
        resampleAlg=gdal.GRIORA_Average,
        format='GTiff',
        outputType=gdal.GDT_Byte,
        dstNodata=0,
        tps=True,
        metadataConflictValue=0,
        multithread=True,
        warpOptions=['NUM_THREADS=ALL_CPUS']
    )
    dataset_tif = gdal.Warp(
        tif_path, 
        dataset_jpg, 
        options=options
    )
    dataset_jpg = None
    dataset_tif = None
    return tif_path, map_data, points


# 详细信息表字段内容提取
def preordertraverersal(root):
    xpath_extra = []

    # 遍历树的节点，找出符合条件的并输出该节点的路径名称与内容
    def dfs(root):
        if len(root) == 0:
            return
        for child in root:
            # 若为叶子节点且属性非空，且非注释，则符合条件
            if len(child) == 0 and child.text is not None and isinstance(child.tag, str) is True:
                # 获取详细信息表中的路径
                parent = [child.tag.lower()]
                judge = child.getparent()
                # 递归寻找父节点，并存储至列表，得到路径
                while judge is not None:
                    parent.insert(0, judge.tag.lower())
                    judge = judge.getparent()
                parent.append(child.text)
                xpath_extra.append(parent)
            dfs(child)

    dfs(root)
    return xpath_extra


# 读取xml中的metadata信息
def xmlread(file_path, minio_con, minio_endpoint_url):
    xpath_extra = []
    file_name = os.path.basename(file_path)
    # 得到xml文件
    xml_list = getxmlrpctiffjpg.getxml(file_path)
    # 分别读取xml文件信息并汇总
    for xml in xml_list:
        # 读取xml文件，并保存为树
        tree = etree.parse(xml)
        # 获取树根节点
        root = tree.getroot()
        node_list = []
        # 删除个别遥感影像的冗余节点
        # SV1,ZY1E_VNIC
        node_list.extend(root.findall('.//AuxInfo'))
        # GF3
        node_list.extend(root.findall('.//GPS'))
        node_list.extend(root.findall('.//ATTI'))
        if len(node_list) != 0:
            for node in node_list:
                parent = node.getparent()
                parent.remove(node)
        # 得到详细信息表的字段与内容
        xpath_extra1 = preordertraverersal(root)
        xpath_extra.extend(xpath_extra1)
    # 读取rpc文件得到rpc信息，读取tiff文件。校正tiff得到准确四至点坐标，若tiff已经过rpc校正，则直接读取四至点坐标。校正jpg文件（若未校正）
    rpc_list, rpc_rectify = getxmlrpctiffjpg.getrpc(file_path)
    tiff = getxmlrpctiffjpg.gettiff(file_path)
    jpg = getxmlrpctiffjpg.getjpg(file_path)
    if jpg is None:
        if file_name.startswith('LC'):
            tiff_image_b4 = Image.open(tiff)
            image_array_b4 = np.array(tiff_image_b4)
            image_array_b4 = stretch_image(image_array_b4)
            tiff_b3 = tiff.replace('B4', 'B3')
            tiff_image_b3 = Image.open(tiff_b3)
            image_array_b3 = np.array(tiff_image_b3)
            image_array_b3 = stretch_image(image_array_b3)
            tiff_b2 = tiff.replace('B4', 'B3')
            tiff_image_b2 = Image.open(tiff_b2)
            image_array_b2 = np.array(tiff_image_b2)
            image_array_b2 = stretch_image(image_array_b2)
            rgb_img = np.stack((image_array_b4, image_array_b3, image_array_b2), axis=-1).astype(np.uint8)
            tiff_image = Image.fromarray(rgb_img)
            # tiff_image = tiff_image.convert('L')
            jpg = tiff.replace(".TIF", ".jpg")
            tiff_image.save(jpg)
            tiff_image.close()
        tif = jpg
    # 若tiff未进行rpc校正，写入rpc信息并读取四至点坐标
    if rpc_rectify  is  None:
        rpc = readrpbrpc.readrpc(rpc_list[0])
        png = getxmlrpctiffjpg.getpng(file_path)
        # 若jpg已进行rpc校正，忽略jpg进行rpc校正的操作
        if png is not None:
            map_data, points = rpctransformpoint(tiff, rpc)
            tif = png
        # 若jpg未进行rpc校正，则对jpg进行校正，输出tif
        else:
            tif, map_data, points = rpcrectify(file_name, tiff, rpc, jpg)
    else:
        # 遥感影像无rpc文件，但tiff已经经过rpc校正，直接读取影像文件tiff的四至点坐标
        tif = jpg
        dataset_tiff = gdal.Open(tiff)
        # 行数
        col = dataset_tiff.RasterXSize
        col_list = [0, col]
        # 列数
        row = dataset_tiff.RasterYSize
        row_list = [0, row]
        # 行列号转换为经纬度
        adfGeoTransform = dataset_tiff.GetGeoTransform()
        points = []
        if file_name.startswith(('ZY02C_HRC', 'LC', 'Flight')):
            transformer = Transformer.from_crs("EPSG:32651", "EPSG:4326")
            for row in row_list:
                for col in col_list:
                    px = adfGeoTransform[0] + col * adfGeoTransform[1] + row * adfGeoTransform[2]
                    py = adfGeoTransform[3] + col * adfGeoTransform[4] + row * adfGeoTransform[5]
                    points.append([py, px])
            points = [transformer.transform(utm_y, utm_x) for utm_x, utm_y in points]
            points = [(y, x) for x, y in points]
                
        else:
            for row in row_list:
                for col in col_list:
                    px = adfGeoTransform[0] + col * adfGeoTransform[1] + row * adfGeoTransform[2]
                    py = adfGeoTransform[3] + col * adfGeoTransform[4] + row * adfGeoTransform[5]
                    points.append([px, py])
        map_data = gpd.GeoDataFrame(data=None, geometry=gpd.GeoSeries(
            [geometry.Polygon([(points[0][0], points[0][1]), (points[1][0], points[1][1]),
                              (points[3][0], points[3][1]), (points[2][0], points[2][1]),
                              (points[0][0], points[0][1])])], index=['geometry']))
        dataset_tiff = None
    # tif文件另存为webp文件
    print(tif)
    im = Image.open(tif)
    # 将背景值为0的像素点转换为透明
    im = im.convert("RGBA")
    image_MATRIX = np.array(im)
    image_MATRIX[(image_MATRIX[:, :, 0] == 0) & (image_MATRIX[:, :, 1] == 0) & (image_MATRIX[:, :, 2] == 0)] = [0, 0, 0, 0]
    # 转为P模式，可以保存为png格式
    im = Image.fromarray(image_MATRIX)
    
    image_MATRIX = None
    suffix = os.path.splitext(tif)[0]
    if not suffix.endswith('_browser'):
        suffix = suffix + '_browser'
    webp_path = suffix + '.webp'
    im.save(webp_path)  # 保存
    im.close()
    # jpg与webp上传至minio
    minio_con.uploadfile(
        file_path=jpg,
        bucket_name='jpg',
        object_name=file_name.split('_')[0] + '/' + file_name + '/' + os.path.basename(jpg),
        content_type='image/jpeg'
    )
    jpg_url = minio_endpoint_url+'/jpg/' + file_name.split('_')[0] + '/' + file_name + '/' + os.path.basename(jpg)
    minio_con.uploadfile(
        file_path=webp_path,
        bucket_name='jpg',
        object_name=file_name.split('_')[0] + '/' + file_name + '/' + os.path.basename(webp_path),
        content_type='image/webp'
    )
    webp_url = minio_endpoint_url+'/jpg/' + file_name.split('_')[0] + '/' + file_name + '/' + os.path.basename(webp_path)
    return xpath_extra, map_data, jpg_url, webp_url, rpc_rectify, points


def readtb(file_name, data_extra, columns_extra, map_tb, jpg_url, webp_url, points, image_url, start_time):
    # 读取检索表内容
    image_satellite = []
    image_sensor = []
    image_cloud_percent = []
    image_date = []
    endtime = []
    solar_z = []
    solar_a = []
    core = [['image_id'], ['source_image_name'], ['operation_image_name'], ['operation_list'], ['start_time'], ['operation_user'], ['image_url'], ['jpg_url'], ['webp_url'], ['end_time']]
    select = [['image_id'], ['image_satellite'], ['image_sensor'], ['image_cloud_percent'],
              ['image_date']]
    calculate = [['image_id'], ['image_satellite'], ['image_sensor'], ['topleft_lat'], ['topleft_lon'], ['topright_lat'], ['topright_lon'], ['bottomright_lat'], ['bottomright_lon'], ['bottomleft_lat'], ['bottomleft_lon'], ['solar_z'], ['solar_a'], ['center_time']]
    log = [['image_id'], ['image_id_original'], ['image_name'], ['operation_name'], ['start_time'], ['end_time'], ['operation_user'], ['feedback']]
    # 遍历详细信息表字段，找出符合条件的核心检索表字段
    for i in range(0, len(columns_extra)):
        if columns_extra[i] in map_tb:
            column = columns_extra[i]
            eval(map_tb[column]).append(data_extra[i])
    if image_satellite:
        image_satellite[0] = image_satellite[0].replace('-', '')
    else:
        image_satellite.append('')
    if len(endtime) == 0:
        endtime = image_date
    # BJ2的卫星名称
    if file_name.startswith('TRIPLESAT') is True:
        # image_satellite[0] = 'BJ' + file_name.split('_')[1]
        image_satellite[0] = 'BJ2'
    # GF1，2的传感器名称
    if file_name.startswith(('GF1', 'GF2')) is True:
        image_sensor[0] = image_sensor[0][0:3]
    # GF3的传感器名称
    if file_name.startswith('GF3') is True:
        index = columns_extra.index('imagingmode')
        image_sensor[0] = data_extra[index]
    # GF6的传感器名称
    if file_name.startswith('GF6_PMS') is True:
        image_satellite[0] = 'GF6'
        image_sensor[0] = 'PMS'
    # GF7的卫星名称
    if file_name.startswith('GF701') is True:
        image_satellite[0] = 'GF7'
    # HY1的卫星名称
    if file_name.startswith('H1') is True:
        image_satellite[0] = 'HY1'
    # JL1的卫星名称与传感器名称
    if file_name.startswith('JL1') is True:
        image_satellite[0] = 'JL1'
        image_sensor[0] = 'PMS'
    # OHS的卫星名称
    if file_name.startswith('HAM1') is True:
        image_satellite[0] = 'OHS2'
    if file_name.startswith('HGM2') is True:
        image_satellite[0] = 'OHS3'
    # SV1的卫星名称
    if file_name.startswith('SV1') is True:
        image_satellite[0] = 'SV1'
    # ZY1C的卫星名称
    if file_name.startswith('ZY02C_PMS') is True:
        image_satellite[0] = 'ZY02C'
        image_sensor[0] = 'PMS'
    # ZY1E的卫星名称
    if file_name.startswith('ZY1E') is True:
        image_satellite[0] = 'ZY02D'
    # ZY1E的卫星名称
    if file_name.startswith('ZY1F') is True:
        image_satellite[0] = 'ZY02E'
    if file_name.startswith('LC08') is True:
        image_satellite[0] = 'Landsat8'
    if file_name.startswith('LC09') is True:
        image_satellite[0] = 'Landsat9'
    # 云量修正
    if len(image_cloud_percent) == 0:
        image_cloud_percent.append(0)
    if image_cloud_percent[0] == 'NULL':
        image_cloud_percent[0] = 0.0
    # 日期修正
    if image_date[0].find('.') is not None:
        image_date = image_date[0][:image_date[0].find('.')]
    try:
        image_date = datetime.datetime.strptime(image_date, '%Y-%m-%d %H:%M:%S')
    except:
        image_date = datetime.datetime.strptime(image_date, '%Y-%m-%dT%H:%M:%S')
    if endtime[0].find('.') is not None:
        endtime = endtime[0][:endtime[0].find('.')]
    try:
        endtime = datetime.datetime.strptime(endtime, '%Y-%m-%d %H:%M:%S')
    except:
        endtime = datetime.datetime.strptime(endtime, '%Y-%m-%dT%H:%M:%S')
    time_duration = endtime - image_date
    center_time = image_date + time_duration / 2
    # image_id生成
    image_id = str(uuid.uuid3(uuid.NAMESPACE_DNS, file_name))
    # 当前时间生成
    end_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    # 核心表列表生成
    core[0].append(image_id)
    core[1].append(file_name)
    core[2].append(None)
    core[3].append(None)
    core[4].append(start_time)
    core[5].append('admin')
    core[6].append(image_url)
    core[7].append(jpg_url)
    core[8].append(webp_url)
    core[9].append(end_time)
    # 检索表列表生成
    select[0].append(image_id)
    select[1].append(image_satellite[0])
    select[2].append(image_sensor[0])
    select[3].append(float(image_cloud_percent[0]))
    select[4].append(image_date)
    # 计算表列表生成
    calculate[0].append(image_id)
    calculate[1].append(image_satellite[0])
    calculate[2].append(image_sensor[0])
    calculate[3].append(points[0][0])
    calculate[4].append(points[0][1])
    calculate[5].append(points[1][0])
    calculate[6].append(points[1][1])
    calculate[7].append(points[3][0])
    calculate[8].append(points[3][1])
    calculate[9].append(points[2][0])
    calculate[10].append(points[2][1])
    if len(solar_z) > 0:
        calculate[11].append(float(solar_z[0]))
        calculate[12].append(float(solar_a[0]))
    else:
        calculate[11].append(None)
        calculate[12].append(None)
    calculate[13].append(center_time)
    # 日志表列表生成
    log[0].append(image_id)
    log[1].append(None)
    log[2].append(file_name)
    log[3].append('insert')
    log[4].append(start_time)
    log[5].append(end_time)
    log[6].append('admin')
    log[7].append('Success!')
    # 信息表表名生成
    table_name = image_satellite[0] + '_' + image_sensor[0]
    return table_name, image_satellite[0], image_sensor[0], core, select, calculate, log


# 建立信息表，若表已经存在，则写入信息表
def tb_inf(data_extra, columns_extra, table_name, file_name, postgres_con):
    table_name = table_name.lower()
    table_name = table_name + '_inf'
    # 将字段名称与属性值保存为dataframe，为建立详细信息表做准备
    data_extra.insert(0, file_name)
    data_extra = [data_extra]
    columns_extra.insert(0, 'image_name')
    dataframe = pd.DataFrame(data=data_extra, columns=columns_extra)
    dataframe['image_id'] = uuid.uuid3(uuid.NAMESPACE_DNS, file_name)
    # dataframe写入数据库
    # 判断信息表是否存在，若不存在，创建信息表
    results = postgres_con.execute("""select count(*) from pg_class where relname = '{}';""".format(table_name)).first()
    if results[0] == 0:
        postgres_con.execute(
            """CREATE TABLE {}.{}(image_id    uuid    PRIMARY KEY, FOREIGN KEY (image_id) REFERENCES tb_core(image_id) ON DELETE CASCADE);""".format('postgres', table_name))
    try:
        dataframe.to_sql(table_name, postgres_con,if_exists='append', index=False)
    except:
        # 动态调整信息表字段
        results1 = postgres_con.execute(
            """select column_name from information_schema.columns 
            where table_schema='postgres' and table_name='{}';""".format(table_name)).fetchall()
        columns_list = []
        for i in results1:
            columns_list.append(','.join(i))
        fields = '\"'+'\" text, ADD COLUMN \"'.join(set(columns_extra) - set(columns_list)) + '\" text'
        postgres_con.execute("""ALTER TABLE {}.{} ADD COLUMN {};"""
                        .format('postgres',table_name,fields))
        dataframe.to_sql(table_name, postgres_con, if_exists='append', index=False)
    return None


# 建立核心表
def tb_core(core, rpc_rectify, postgres_con, map_data):
    map_data_core = map_data.copy()
    if rpc_rectify is True:
        core[3][1] = ['{rpc_correction}']
    # 将core中内容插入map_data中
    core = list(reversed(core))
    for i in core:
        map_data_core.insert(loc=0, column=i[0], value=i[1])
    # 默认地理坐标系为WGS84
    # map_data_core['geometry'] = map_data_core['geometry'].apply(lambda geom: geom.wkt)
    map_data_core = map_data_core.set_crs(4326)
    map_data_core.to_postgis('tb_core', schema='postgres', con=postgres_con, if_exists='append')
    return None
    
# 建立检索表
def tb_select(select, table_name, image_satellite, image_sensor, postgres_con, map_data):
    map_data_select = map_data.copy()
    # 将select中内容插入geodataframe格式的map_data中
    select = list(reversed(select))
    for i in select:
        map_data_select.insert(loc=0, column=i[0], value=i[1])
    # 默认地理坐标系为WGS84
    map_data_select = map_data_select.set_crs(4326)
    # 建立分区表
    table_name0 = table_name.split('_')
    table_name1 = image_satellite
    table_name2 = image_sensor
    table_name_lower = table_name.lower()
    table_name_lower1 = image_satellite.lower()
    # 判断卫星分区表是否存在，若不存在，创建分区表
    results1 = postgres_con.execute(
        """select count(*) from pg_class where relname = '{}';"""
        .format(table_name_lower1)).first()
    if results1[0] == 0:
        postgres_con.execute(
            """CREATE TABLE {} PARTITION OF tb_select FOR VALUES IN ('{}') PARTITION BY LIST(image_sensor);"""
                    .format(table_name_lower1, table_name1))
    # 判断传感器分区表是否存在，若不存在，创建分区表
    results2 = postgres_con.execute(
        """select count(*) from pg_class where relname = '{}';""".format(table_name_lower)).first()
    if results2[0] == 0:
        postgres_con.execute(
            """CREATE TABLE {} PARTITION OF {} FOR VALUES IN ('{}')"""
                    .format(table_name_lower,table_name_lower1, table_name2))
    # 检索表入库
    map_data_select.to_postgis('tb_select', schema='postgres', con=postgres_con, if_exists='append')
    return None


# 建立计算表
def tb_calculate(calculate, postgres_con):
    calculate_data = [i[1] for i in calculate]
    calculate_column = [i[0] for i in calculate]
    calculate_data = [calculate_data]
    dataframe = pd.DataFrame(data=calculate_data, columns=calculate_column)
    dataframe.to_sql('tb_calculate', postgres_con,if_exists='append', index=False)
    return None


# 建立日志表
def tb_log(log, postgres_con):
    log_data = [i[1] for i in log]
    log_column = [i[0] for i in log]
    log_data = [log_data]
    dataframe = pd.DataFrame(data=log_data, columns=log_column)
    dataframe.to_sql('tb_log', postgres_con,if_exists='append', index=False)
    return None

'''
def togeoserver(table_name, file_path, postgres_con, geoserver_url, geoserver_user, geoserver_password, geoserver_workspace):
    file_name = os.path.basename(file_path)
    # 对tiff进行rpc校正，并上传geoserver
    if file_name.startswith(('GF1', 'GF2', 'GF6_PMS')):
        tiff_path = getxmlrpctiffjpg.gettiff(file_path)
        rpc_list, rpc_rectify = getxmlrpctiffjpg.getrpc(file_path)
        image_id = str(uuid.uuid3(uuid.NAMESPACE_DNS, file_name))
        dst_path = os.path.join(os.path.dirname(tiff_path), image_id + '.tiff')
        results = postgres_con.execute(
            """SELECT res FROM tb_para WHERE sat = '{}' AND sen = '{}'""".format(table_name.split('_')[0], table_name.split('_')[1])
        ).first()
        res = results[0]
        dst_ds = run(tiff_path, rpc_list[0], dst_path, 'v1.0.0', res)
        geoserver_path = dst_path[:-1]
        geoserver.save_tiff(dst_ds, geoserver_path)
        geoserver.push_wmts(geoserver_path, geoserver_workspace, geoserver_user, geoserver_password, geoserver_url)
'''
def togeoserver(table_name, image_satellite, image_sensor, file_path, postgres_con, geoserver_url, geoserver_user, geoserver_password, geoserver_workspace):
    file_name = os.path.basename(file_path)  # 文件夹名称
    image_id = str(uuid.uuid3(uuid.NAMESPACE_DNS, file_name))  # uuid
    print("image_satellite:", image_satellite)
    print("image_sensor:", image_sensor)
    print("togeoserver file_path: ", file_path) 
    print("togeoserver file_name: ", file_name)
    print("togeoserver image_id: ", image_id)
    
    match image_satellite:
        case 'ZY02C':
            image_satellite = 'ZY1-02C'
        case 'ZY02D':
            image_satellite = 'ZY1-02D'
            if image_sensor == 'VNIC':
                image_sensor = 'MUX'
        case 'ZY02E':
            image_satellite = 'ZY1-02E'
        case 'ZY31':
            image_satellite = 'ZY3-01'
        case 'ZY32':
            image_satellite = 'ZY3-02'
        case 'ZY33':
            image_satellite = 'ZY3-03'
    
    tiff, rpc, _, _ = getmsspan.getmsspanrpc(file_path, file_name)  # tiff\rpc路径
    dst_path = os.path.splitext(tiff)[0] + '_rpc.tiff'  # rpc校正结果路径
    print("togeoserver tiff: ", tiff)
    print("togeoserver rpc: ", rpc)
    print("image_satellite:", image_satellite)
    print("image_sensor:", image_sensor)

    # 读取相关参数
    results = postgres_con.execute(
        """SELECT res, bands, scale_factor FROM tb_para WHERE sat = '{}' AND sen = '{}'""".format(image_satellite,
                                                                                                  image_sensor)
    ).first()

    res = results[0]  # 分辨率
    bands = results[1]  # RGB/单波段
    scale_factor = results[2]  # 下采样比例因子(减少资源占用，提升速度)

    if image_satellite == 'Flight':
        dst_ds = gdal.Open(tiff)
    else:
        dst_ds = run(tiff, rpc, dst_path, 'v1.0.0', res)  # 执行rpc校正

    geoserver_path = dst_path.replace('_rpc.tiff', '_rpc_rgb.tif')  # rgb/单波段tif保存路径
    geoserver_downsampling_path = dst_path.replace('.tif', '_downsampling.tif')  # 下采样结果路径

    if len(bands) == 3:  # RGB
        image_MATRIX = geoserver.save_tiff(dst_ds, geoserver_path, bands, geoserver_downsampling_path, scale_factor)
        dst_ds = None
        image_MATRIX = None
    else:  # 单波段
        geoserver.save_tif(dst_ds, geoserver_path, geoserver_downsampling_path, scale_factor)
        dst_ds = None
    if scale_factor == 1:
        geoserver_downsampling_path = geoserver_path
    geoserver.push_wmts(image_id, geoserver_downsampling_path, geoserver_workspace, geoserver_user,
                        geoserver_password, geoserver_url)

def wfv_con(file_path, minio_con):
    
    def readtiff(tiff):
        ds = gdal.Open(tiff)
        cols = ds.RasterXSize
        rows = ds.RasterYSize
        bands = ds.RasterCount
        image_MATRIX = []
        for i in range(1, bands + 1):
            band = ds.GetRasterBand(i).ReadAsArray()
            image_MATRIX.append(band)
        image_MATRIX = np.stack(image_MATRIX, axis=0)
        ds = None
        return image_MATRIX, cols, rows, bands

    file_name = os.path.basename(file_path)
    tiff_path1 = file_path + '/' + file_name + '-1.tiff'
    tiff_path2 = file_path + '/' + file_name + '-2.tiff'
    tiff_path3 = file_path + '/' + file_name + '-3.tiff'
    image_MATRIX1, cols1, rows, bands = readtiff(tiff_path1)
    image_MATRIX2, cols2, rows, bands = readtiff(tiff_path2)
    image_MATRIX3, cols3, rows, bands = readtiff(tiff_path3)
    image_MATRIX_all = np.zeros((bands, rows, cols1 + cols2 + cols3), dtype=np.int16)
    image_MATRIX_all[:, :, :cols1] = image_MATRIX1
    image_MATRIX1 = None
    image_MATRIX_all[:, :, cols1:cols1 + cols2] = image_MATRIX2
    image_MATRIX2 = None
    image_MATRIX_all[:, :, cols1 + cols2:] = image_MATRIX3
    image_MATRIX3 = None
    Driver = gdal.GetDriverByName('GTiff')
    tiff_path = file_path + '/' + file_name + '.tiff'
    outDataset = Driver.Create(tiff_path, cols1 + cols2 + cols3, rows, bands, gdal.GDT_Int16)
    for m in range(1, bands + 1):
        ReadBand = image_MATRIX_all[m-1, :, :]
        outband = outDataset.GetRasterBand(m)
        outband.WriteArray(ReadBand)
    outDataset = None
    minio_con.uploadfile(
        file_path=tiff_path,
        bucket_name='rsimg',
        object_name='GF6' + '/' + file_name + '/' + os.path.basename(tiff_path)
    )
    return None
    
def hrc_con(file_path, minio_con):
    file_name = os.path.basename(file_path)
    tiff_path1 = file_path + '/' + file_name + '-HR1.tiff'
    tiff_path2 = file_path + '/' + file_name + '-HR2.tiff'
    rpc_path1 = file_path + '/' + file_name + '-HR1.rpb'
    rpc_path2 = file_path + '/' + file_name + '-HR2.rpb'
    dst_1 = run(tiff_path1, rpc_path1, 'dst_1', 'v1.0.0', 2.36)
    dst_2 = run(tiff_path2, rpc_path2, 'dst_2', 'v1.0.0', 2.36)
    input_proj = dst_1.GetProjection()
    options = gdal.WarpOptions(srcSRS=input_proj, dstSRS=input_proj, format='GTiff',
                               resampleAlg=gdal.GRA_NearestNeighbour)
    path_out = file_path + '/' + file_name + '_merge.tiff'
    gdal.Warp(path_out, [dst_1, dst_2], options=options)
    Image.MAX_IMAGE_PIXELS = None
    tiff_image = Image.open(path_out)
    tiff_image = tiff_image.convert('L')
    new_width = int(tiff_image.width * 0.1)
    new_height = int(tiff_image.height * 0.1)
    new_size = (new_width, new_height)
    tiff_image_resize = tiff_image.resize(new_size, Image.LANCZOS)
    jpg_out = file_path + '/' + file_name + '_merge.jpg'
    tiff_image_resize.save(jpg_out, 'JPEG')
    minio_con.uploadfile(
        file_path=path_out,
        bucket_name='rsimg',
        object_name='ZY02C' + '/' + file_name + '/' + os.path.basename(path_out)
    )
    

# 元数据入库
def todatabase(file_path, minio_con, postgres_con, minio_endpoint_url, image_url, start_time, geoserver_url, geoserver_user, geoserver_password, geoserver_workspace):
    map_tb = {'satelliteid': 'image_satellite', 'satellite': 'image_satellite', 'satelliteid_0': 'image_satellite', 'spacecraft_id': 'image_satellite',
              'productmetadata_satelliteid_0': 'image_satellite', 'satellite_name_0': 'image_satellite',
              'productmetadata_satelliteid': 'image_satellite', 'sensorid': 'image_sensor', 'sensor_id': 'image_sensor',
              'productmetadata_sensorid': 'image_sensor', 'sensor': 'image_sensor', 'sensor_name': 'image_sensor',
              'productmetadata_sensorid_0': 'image_sensor', 'sensor_0': 'image_sensor', 'sensorid_0': 'image_sensor',
              'sensor_name_0': 'image_sensor', 'cloudpercent': 'image_cloud_percent', 'cloud_cover': 'image_cloud_percent',
              'cloudcover': 'image_cloud_percent', 'cloudpercent_0': 'image_cloud_percent', 'starttime': 'image_date',
              'start': 'image_date', 'begin_time_0': 'image_date', 'date_product_generated': 'image_date',
              'starttime_0': 'image_date', 'productmetadata_starttime_0': 'image_date', 'begin_time': 'image_date',
              'endtime': 'endtime', 'end': 'endtime', 'end_time_0': 'endtime',
              'endtime_0': 'endtime', 'productmetadata_endtime_0': 'endtime', 
              'solarazimuth': 'solar_a', 'solarzenith': 'solar_z', 'solarazimuth_0': 'solar_a', 'solarzenith_0': 'solar_z',    'productmetadata_solarazimuth_0': 'solar_a', 'productmetadata_solarzenith_0': 'solar_z',
              }
    # 宽幅卫星拼接
    file_name = os.path.basename(file_path)
    if file_name.startswith('GF6_WFV'):
        wfv_con(file_path, minio_con)
    if file_name.startswith('ZY02C_HRC'):
        hrc_con(file_path, minio_con)
    # 读取xml中的metadata信息
    xpath_extra, map_data, jpg_url, webp_url, rpc_rectify, points = xmlread(file_path, minio_con, minio_endpoint_url)
    sys.stdout.write(
        '\x1b[2K'
    )
    sys.stdout.flush()
    print('上传元数据至数据库_10')
    # 路径名称去重
    xpath_extra_removed = removeduplication(xpath_extra)
    sys.stdout.write(
        '\x1b[2K'
    )
    sys.stdout.flush()
    print('上传元数据至数据库_20')
    # 路径名称截短
    data_extra, columns_extra = cutdown(xpath_extra_removed)
    sys.stdout.write(
        '\x1b[2K'
    )
    sys.stdout.flush()
    print('上传元数据至数据库_30')
    # 从详细信息表中提取其它表字段
    table_name, image_satellite, image_sensor, core, select, calculate, log = readtb(
        os.path.basename(file_path), data_extra, columns_extra, map_tb, jpg_url, webp_url, points, image_url, start_time
    )
    # 上传geoserver
    togeoserver(table_name, image_satellite, image_sensor, file_path, postgres_con, geoserver_url, geoserver_user, geoserver_password, geoserver_workspace)
    sys.stdout.write(
        '\x1b[2K'
    )
    sys.stdout.flush()
    print('上传元数据至数据库_40')
    # 建立核心表
    tb_core(core, rpc_rectify, postgres_con, map_data)
    sys.stdout.write(
        '\x1b[2K'
    )
    sys.stdout.flush()
    print('上传元数据至数据库_50')
    # 建立信息表
    tb_inf(data_extra, columns_extra, table_name, os.path.basename(file_path), postgres_con)
    sys.stdout.write(
        '\x1b[2K'
    )
    sys.stdout.flush()
    print('上传元数据至数据库_60')
    # 建立检索表
    tb_select(select, table_name, image_satellite, image_sensor, postgres_con, map_data)
    sys.stdout.write(
        '\x1b[2K'
    )
    sys.stdout.flush()
    print('上传元数据至数据库_70')
    # 建立计算表
    tb_calculate(calculate, postgres_con)
    sys.stdout.write(
        '\x1b[2K'
    )
    sys.stdout.flush()
    print('上传元数据至数据库_80')
    # 建立日志表
    tb_log(log, postgres_con)
    sys.stdout.write(
        '\x1b[2K'
    )
    sys.stdout.flush()
    print('上传元数据至数据库_90')
