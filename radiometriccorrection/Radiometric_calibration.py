import json
import os
import re
import numpy as np
from osgeo import gdal
import xml.etree.ElementTree as ET
import dask.array as da
from dask.diagnostics import ProgressBar
import xml.dom.minidom
import datetime

from tqdm import tqdm

# from show_RGB import show_RGB
from utils.meandem import MeanDEM
from Py6S import *
import collections

collections.Iterable = collections.abc.Iterable

SixS.test()

pattern = re.compile(
    r"(GF\d|ZY1[E|F])_(PMS\d|WFV\d|AHSI|VIMS|IRS_NSR|VNIC|WFV|PMS)_(?:E\d+\.\d+_N\d+\.\d+_)?(\d{4})(?:.*?)(MSS\d|PAN\d|MUX|MSS|PAN)?(?=\.tiff)")
# data_folder = r"./data"
config_file = 'Calibration_Coefficient.json'
config = json.load(open(config_file))



def filter_xml_files(satellite, sensor, imagetype, xml_files):
    # 构建匹配模式的字符串
    pattern = f"{satellite}_{sensor}_"
    # 根据是否存在imagetype来修改pattern
    if sensor[0:3] == 'WFV':
        pattern += r'[^_]+_[^_]+_[^_]+_[^_]+\.xml$'
    else:
        pattern += f'.*-{imagetype}\.xml$'

    # 筛选符合条件的文件
    # matching_files = [file for file in xml_files if re.search(pattern, file)]
    matching_files = [file for file in xml_files if re.search(pattern, file) and not file.endswith('.aux.xml')]
    # print("matching_files:",matching_files)
    return matching_files


# 从文件夹中提取出各个卫星的文件名称
def get_files_path(data_folder):
    SW_tiff_path = []
    VN_tiff_path = []
    VIMS_path = []
    Ordinary_path = []
    xml_path = []

    for root, dirs, files in os.walk(data_folder):
        for file_name in files:
            file_path = os.path.join(root, file_name)
            base_name, ext = os.path.splitext(file_name)
            parts = base_name.split("_")
            # 对于GF6_WFV卫星，只返回tiff文件
            if len(parts) >= 4 and parts[1] == "WFV" and parts[0] == "GF6":
                # 拼接后的影像，如果存在，则只处理拼接后的
                parts_final = base_name.split("-")[0] + ".tiff"
                xml_final = base_name.split("-")[0] + ".xml"
                if parts_final in files:
                    ordinary_path = [os.path.join(root, parts_final)]
                    xml_path = [os.path.join(root, xml_final)]
                    return SW_tiff_path, VN_tiff_path, VIMS_path, ordinary_path, xml_path
            # print(parts)
            if len(parts) >= 4:
                sensor = parts[1]
                # print(file_path)
                if sensor == "AHSI":
                    if ext.lower() in [".tif", ".geotiff", ".raw", ".tiff"]:
                        if parts[-1] == "SW":
                            SW_tiff_path.append(file_path)
                        elif parts[-1] == "VN":
                            VN_tiff_path.append(file_path)
                elif sensor == "VIMS":
                    if ext.lower() in [".xml"]:
                        VIMS_path.append(file_path)
                    if "B" in parts[-1] and ext.lower() in [".tiff"]:
                        VIMS_path.append(file_path)
                elif parts[1] + "_" + parts[2] == "IRS_NSR":
                    continue
                else:
                    if ext.lower() == ".tiff":
                        Ordinary_path.append(file_path)
                    elif ext.lower() in [".xml", ".XML"]:
                        xml_path.append(file_path)
    return SW_tiff_path, VN_tiff_path, VIMS_path, Ordinary_path, xml_path


# 从定标系数json文件中提取出Gain和Bias。
def ordinary_get_calibration_coefficient(BandId, SatelliteID, SensorID, Year, ImageType, config):
    # global cols,rows,SatelliteID,SensorID,Year,ImageType,config
    if SensorID[0:3] == "WFV":
        Gain_ = config["Parameter"][SatelliteID][SensorID][Year]["gain"][BandId - 1]
        Bias_ = config["Parameter"][SatelliteID][SensorID][Year]["offset"][BandId - 1]
    else:
        Gain_ = config["Parameter"][SatelliteID][SensorID][Year][ImageType]["gain"][BandId - 1]
        Bias_ = config["Parameter"][SatelliteID][SensorID][Year][ImageType]["offset"][BandId - 1]
    return Gain_, Bias_


# 除高光谱和vims外的卫星传感器进行辐射定标和大气校正
def ordinary_radiometric_correction(data_folder, tiffs_path, xml_path, config):
    for tiff_path in tiffs_path:
        print(tiff_path)
        dataset = gdal.Open(tiff_path)
        cols = dataset.RasterXSize
        rows = dataset.RasterYSize
        bands = dataset.RasterCount
        Driver = dataset.GetDriver()
        geoTransform1 = dataset.GetGeoTransform()
        ListgeoTransform1 = list(geoTransform1)
        ListgeoTransform1[5] = -ListgeoTransform1[5]
        newgeoTransform1 = tuple(ListgeoTransform1)
        proj1 = dataset.GetProjection()
        base_name = os.path.splitext(os.path.basename(tiff_path))[0]
        tiff_rc_path = os.path.join(data_folder, f'py6s_atomosphere_correction/{base_name}_atomosphere_coorection.tif')
        print('tiff_rc_path: ', tiff_rc_path)
        outDataset = Driver.Create(tiff_rc_path, cols, rows, bands, gdal.GDT_Int16)
        outDataset.SetGeoTransform(newgeoTransform1)
        outDataset.SetProjection(proj1)
        for m in range(1, bands + 1):
            match = pattern.search(os.path.basename(tiff_path))
            if match:
                satellite, sensor, year, image_type = match.groups(default='N/A')
            else:
                print("Error: Could not extract satellite and sensor information from file name")
                return
            if sensor in ["AHSI", "VIMS", "IRS_NSR"]:
                continue
            else:
                gain, bias = ordinary_get_calibration_coefficient(m, satellite, sensor, year, image_type[0:3], config)
                xml_file = filter_xml_files(satellite, sensor, image_type, xml_path)
                print("xml_file", xml_file[0])
            ReadBand = dataset.GetRasterBand(m).ReadAsArray()
            image_np = da.from_array(ReadBand, chunks=(10240, 10240))
            image_cor_np = gain * image_np + bias
            if image_type[0:3] == "PAN":
                continue
            else:
                AtcCofa, AtcCofb, AtcCofc = AtmosphericCorrection(xml_file[0], m, satellite, sensor)

                image_cor_np = AtcCofa * image_cor_np - AtcCofb
                image_cor_np = (image_cor_np / (1 + image_cor_np * AtcCofc)) * 10000
                image_cor_np = np.where(image_np > 0, image_cor_np, -9999)

            # 保存校正后的数据
            res_MATRIX = np.zeros_like(ReadBand)
            with ProgressBar():
                # 获取Dask数组的块形状
                chunks = image_cor_np.chunks
                y_chunk_size, x_chunk_size = chunks[0][0], chunks[1][0]

                # 计算并写入每个块
                for y_block_index in range(image_cor_np.numblocks[0]):
                    for x_block_index in range(image_cor_np.numblocks[1]):
                        # 计算块的偏移量
                        y_offset = y_block_index * y_chunk_size
                        x_offset = x_block_index * x_chunk_size

                        # 获取当前块的数据
                        block = image_cor_np.blocks[y_block_index, x_block_index]
                        result = block.compute()

                        # 拼接到结果数组中
                        res_MATRIX[y_offset:y_offset + y_chunk_size, x_offset:x_offset + x_chunk_size] = result

            # 写入当前块的数据
            outband = outDataset.GetRasterBand(m)
            outband.SetNoDataValue(-9999)
            # outband.WriteArray(result, x_offset, y_offset)
            outband.WriteArray(res_MATRIX)

    return None


# 获取高光谱文件中的.raw里面的参数
def hsi_parse_calibration_file(path):
    with open(path) as f:
        lines = f.read().strip().split('\n')
        # 检查第一行的格式
        if ',' in lines[0]:
            # 使用逗号作为分隔符
            data = np.array([[float(j) for j in i.split(',')] for i in lines])
        else:
            # 使用空格作为分隔符
            data = np.array([[float(j) for j in i.split()] for i in lines])
    return data


# 对高光谱进行辐射定标和大气校正
def hsi_radiometric_calibration(data_folder, tiff_path):
    for path in tiff_path:
        # parts = path.split('\\')
        # print(parts)
        # if 'SW' in parts[-1]:
        #     cal_path = '\\'.join([parts[0], parts[1], parts[2], parts[1] + "_" + 'AHSI_SWIR_RadCal.raw'])
        #     band_path = '\\'.join([parts[0], parts[1], parts[2], parts[1] + "_" + 'AHSI_SWIR_Spectralresponse.raw'])
        # else:
        #     cal_path = '\\'.join([parts[0], parts[1], parts[2], parts[1] + "_" + 'AHSI_VNIR_RadCal.raw'])
        #     band_path = '\\'.join([parts[0], parts[1], parts[2], parts[1] + "_" + 'AHSI_VNIR_Spectralresponse.raw'])
        # xml_file = '\\'.join([parts[0], parts[1], parts[2], parts[2] + ".xml"])
        base_dir = os.path.dirname(path)
        base_name = os.path.basename(path)
        base_name = os.path.splitext(base_name)[0]
        satellite_name = base_name.split("_")[0]
        if satellite_name.upper() in ["GF5", "ZY1E", "ZY1F"]:
            if "SW" in base_name:
                cal_path = os.path.join(base_dir, satellite_name + '_AHSI_SWIR_RadCal.raw')
                band_path = os.path.join(base_dir, satellite_name + '_AHSI_SWIR_Spectralresponse.raw')
            else:
                cal_path = os.path.join(base_dir, satellite_name + '_AHSI_VNIR_RadCal.raw')
                band_path = os.path.join(base_dir, satellite_name + '_AHSI_VNIR_Spectralresponse.raw')
        elif satellite_name.upper() in ["GF5A", "GF5B"]:
            if "SW" in base_name:
                cal_path = os.path.join(base_dir, satellite_name + '_AHSI_RadCal_SWIR.raw')
                band_path = os.path.join(base_dir, satellite_name + '_AHSI_Spectralresponse_SWIR.raw')
            else:
                cal_path = os.path.join(base_dir, satellite_name + '_AHSI_RadCal_VNIR.raw')
                band_path = os.path.join(base_dir, satellite_name + '_AHSI_Spectralresponse_VNIR.raw')
        xml_file = os.path.join(base_dir, base_name.replace("_SW", "").replace("_VN", "") + ".xml")
        print(path)
        print("cal_path", cal_path)
        print("band_path", band_path)
        print("xml_file", xml_file)
        f = gdal.Open(path)
        data = f.ReadAsArray()
        # 获取定标文件
        cal_data = hsi_parse_calibration_file(cal_path)
        band_data = hsi_parse_calibration_file(band_path)
        # print(cal_data)
        # print(band_data)
        # 辐射校正
        data = data * cal_data[:, 0].reshape([-1, 1, 1])
        # cal1 = cal_data[:, 0].reshape([-1, 1, 1])
        # 大气校正
        corr, dd = hsi_AtmosphericCorrection(xml_file, band_data)

        corr_data = np.zeros_like(data)  # 初始化校正后的数据数组
        for i in tqdm(range(data.shape[0])):  # 遍历所有波段
            band_data = data[i, :, :].ravel()  # 获取当前波段数据并展平
            corr1 = corr[i]  # 获取当前波段的校正系数
            a = corr1[0]
            b = corr1[1]
            c = corr1[2]
            y = np.where(band_data != -9999, a * band_data - b, -9999)
            atc = np.where(y != -9999, (y / (1 + y * c)) * 10000, -9999)
            corr_data[i, :, :] = atc.reshape(data[i, :, :].shape)  # 将校正后的数据重塑并存储

        # 保存校正后的数据
        # 生成输出文件名
        base_name = os.path.splitext(os.path.basename(path))[0]
        print('data_folder: ', data_folder)
        output_file = os.path.join(data_folder, f'py6s_atomosphere_correction/{base_name}_atomosphere_coorection.tif')
        print('output_file: ', output_file)
        # gdal_array.SaveArray(data.astype('int32'), output_file, "GTIFF", gdal.Open(path))

        # 获取原始图像的投影信息
        projection = f.GetProjection()

        # 保存校正后的数据为新的GeoTIFF文件
        driver = gdal.GetDriverByName("GTiff")
        output_dataset = driver.Create(output_file, f.RasterXSize, f.RasterYSize, f.RasterCount, gdal.GDT_Int16)
        output_dataset.SetProjection(projection)
        output_dataset.SetGeoTransform(f.GetGeoTransform())
        for i in tqdm(range(1, f.RasterCount + 1)):
            output_band = output_dataset.GetRasterBand(i)
            output_band.WriteArray(data[i - 1, :, :])
            # output_band.FlushCache()

        # 关闭原始图像文件
        f = None
        output_dataset = None


# 从xml文件中获取定标系数
def vims_get_calibration_coefficient(xml_path):
    """解析XML文件以获取定标系数"""
    tree = ET.parse(xml_path)
    root = tree.getroot()
    gains = root.find('.//GAINS').text.split(',')
    offsets = root.find('.//OFFSETS').text.split(',')
    gains = [float(gain) for gain in gains]
    offsets = [float(offset) for offset in offsets]
    return gains, offsets


def vims_calibration_tiff(tiff_path, gain, offset, xml_file, band_number, satellite, sensor):
    """应用定标系数进行辐射定标并使用GDAL保存结果"""
    # 打开原始TIFF文件
    dataset = gdal.Open(tiff_path, gdal.GA_ReadOnly)
    band = dataset.GetRasterBand(1)
    rows, cols = band.YSize, band.XSize
    # 读取波段数据
    data = band.ReadAsArray()
    # 应用定标系数
    calibrated_data = data * gain + offset
    # 大气校正
    '''
    AtcCofa, AtcCofb, AtcCofc = AtmosphericCorrection(xml_file, band_number, satellite, sensor)
    calibrated_data = AtcCofa * calibrated_data - AtcCofb
    calibrated_data = (calibrated_data / (1 + calibrated_data * AtcCofc)) * 10000
    calibrated_data = np.where(data > 0, calibrated_data, -9999)
    '''
    # 创建输出路径
    base_name = os.path.basename(tiff_path)
    tiff_rc_path = f'辐射定标结果/vims_radiometric_correction_{base_name}'
    # 创建新的TIFF文件
    driver = gdal.GetDriverByName('GTiff')
    outDataset = driver.Create(tiff_rc_path, cols, rows, 1, gdal.GDT_Float32)
    outBand = outDataset.GetRasterBand(1)
    # 写入辐射定标后的数据
    outBand.WriteArray(calibrated_data)
    outBand.FlushCache()
    # 设置地理变换和投影
    outDataset.SetGeoTransform(dataset.GetGeoTransform())
    outDataset.SetProjection(dataset.GetProjection())
    # 清理
    outBand = None
    outDataset = None
    dataset = None


def vims_get_band_number(tiff_path):
    """从TIFF文件名中提取波段编号"""
    return int(tiff_path.split('_B')[-1].split('.')[0])


def vims_radiometric_calibration(VIMS_path):
    xml_files = [file for file in VIMS_path if file.endswith('.XML')]
    tiff_files = [file for file in VIMS_path if file.endswith('.tiff')]

    # 建立一个字典来存储每个XML文件的起始波段编号
    start_band_numbers = {}
    for xml_file in xml_files:
        parts = xml_file.split("\\")[2].split("_")
        print(parts)
        satellite, sensor = parts[0], parts[1]
        gains, offsets = vims_get_calibration_coefficient(xml_file)
        # 获取与当前XML文件同一目录下的TIFF文件
        tiff_files_in_same_dir = [tiff for tiff in tiff_files if os.path.dirname(tiff) == os.path.dirname(xml_file)]
        # 找到最小的波段编号作为起始波段编号
        start_band_number = min(vims_get_band_number(tiff_file) for tiff_file in tiff_files_in_same_dir)
        start_band_numbers[xml_file] = start_band_number

        for tiff_file in tiff_files_in_same_dir:
            band_number = vims_get_band_number(tiff_file)
            # 计算当前波段在定标系数列表中的索引
            print("band_number", band_number)
            index = band_number - start_band_numbers[xml_file]
            if 0 <= index < len(gains):
                vims_calibration_tiff(tiff_file, gains[index], offsets[index], xml_file, index, satellite, sensor)


def read_xmlfile(xml_file):
    # 获取太阳高度角等参数
    # filename = os.path.split(pathname)[1]
    DOMTree = xml.dom.minidom.parse(xml_file)
    collection = DOMTree.documentElement

    # solar_z =float(collection.getElementsByTagName('SolarZenith')[0].childNodes[0].data)
    solar_z = 90 - float(collection.getElementsByTagName('SolarZenith')[0].childNodes[0].data)
    solar_a = float(collection.getElementsByTagName('SolarAzimuth')[0].childNodes[0].data)
    print("solar_z:", solar_z)
    print("solar_a:", solar_a)
    view_z = 0
    view_a = 0
    # view_z = float(collection.getElementsByTagName('SatelliteZenith')[0].childNodes[0].data)
    # view_a = float(collection.getElementsByTagName('SatelliteAzimuth')[0].childNodes[0].data)
    print("view_z:", view_z)
    print("view_a:", view_a)

    # st = datetime.datetime.fromisoformat(collection.getElementsByTagName('StartTime')[0].childNodes[0].data)
    # month = st.month
    # day = st.day
    # print("st:", st)
    # print("day", day)
    # 日期
    DateTimeparm = collection.getElementsByTagName('StartTime')[0].firstChild.data
    DateTime = DateTimeparm.split(' ')
    Date = DateTime[0].split('-')
    year = Date[0]
    month_1 = Date[1] if len(Date[1]) == 2 else '0' + Date[1]
    day_1 = Date[2] if len(Date[2]) == 2 else '0' + Date[2]

    # 重新组合成正确的 ISO 8601 日期字符串
    corrected_date_str = f"{year}-{month_1}-{day_1}"

    hour, minute, second = DateTime[1].split(':')
    hour = hour if len(hour) == 2 else '0' + hour
    minute = minute if len(minute) == 2 else '0' + minute
    second = second.split(".")[0]
    second = second if len(second) == 2 else '0' + second
    corrected_time_str = f"{hour}:{minute}:{second}"

    corrected_date_str += "T" + corrected_time_str

    # 打印修正后的日期字符串以进行调试
    print(f"Corrected StartTime string: '{corrected_date_str}'")

    # 使用 corrected_date_str 进行日期解析
    st = datetime.datetime.fromisoformat(corrected_date_str)
    month = int(month_1)
    day = int(day_1)
    TopLeftLatitude = float(collection.getElementsByTagName('TopLeftLatitude')[0].childNodes[0].data)
    TopLeftLongitude = float(collection.getElementsByTagName('TopLeftLongitude')[0].childNodes[0].data)
    TopRightLatitude = float(collection.getElementsByTagName('TopRightLatitude')[0].childNodes[0].data)
    TopRightLongitude = float(collection.getElementsByTagName('TopRightLongitude')[0].childNodes[0].data)
    print("TopLeftLatitude", TopLeftLatitude)
    print("TopLeftLongitude", TopLeftLongitude)
    print("TopRightLatitude", TopRightLatitude)
    print("TopRightLongitude", TopRightLongitude)

    BottomLeftLatitude = float(collection.getElementsByTagName('BottomLeftLatitude')[0].childNodes[0].data)
    BottomLeftLongitude = float(collection.getElementsByTagName('BottomLeftLongitude')[0].childNodes[0].data)
    BottomRightLatitude = float(collection.getElementsByTagName('BottomRightLatitude')[0].childNodes[0].data)
    BottomRightLongitude = float(collection.getElementsByTagName('BottomRightLongitude')[0].childNodes[0].data)
    print("BottomLeftLatitude", BottomLeftLatitude)
    print("BottomLeftLongitude", BottomLeftLongitude)
    print("BottomRightLatitude", BottomRightLatitude)
    print("BottomRightLongitude", BottomRightLongitude)

    lat_max = (lambda x, y: x if x > y else y)(TopLeftLatitude, TopRightLatitude)
    lat_min = (lambda x, y: x if x < y else y)(BottomRightLatitude, BottomLeftLatitude)
    lon_max = (lambda x, y: x if x > y else y)(TopRightLongitude, BottomRightLongitude)
    lon_min = (lambda x, y: x if x < y else y)(TopLeftLongitude, BottomLeftLongitude)

    lat_center = (lat_max + lat_min) / 2
    print("lat_center", lat_center)
    # 通过影像成像时间和影像中心点的经纬度坐标来判断大气模式
    if lat_center < 25:
        atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.Tropical)
    elif lat_center < 35:
        if st > datetime.datetime(st.year, 6, 15) and st < datetime.datetime(st.year, 10, 15):
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.Tropical)
        else:
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.MidlatitudeSummer)
    elif lat_center < 45:
        if st > datetime.datetime(st.year, 6, 15) and st < datetime.datetime(st.year, 10, 15):
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.MidlatitudeSummer)
        else:
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.SubarcticSummer)
    elif lat_center < 55:
        if st > datetime.datetime(st.year, 4, 15):
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.SubarcticSummer)
        else:
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.MidlatitudeWinter)
    elif lat_center < 65:
        if st > datetime.datetime(st.year, 6, 15) and st < datetime.datetime(st.year, 10, 15):
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.SubarcticSummer)
        else:
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.MidlatitudeWinter)
    elif lat_center < 75:
        if st > datetime.datetime(st.year, 4, 15) and st < datetime.datetime(st.year, 10, 15):
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.MidlatitudeWinter)
        else:
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.SubarcticWinter)
    else:
        if st > datetime.datetime(st.year, 6, 15) and st < datetime.datetime(st.year, 10, 15):
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.MidlatitudeWinter)
        else:
            atmos_profile = AtmosProfile.PredefinedType(AtmosProfile.SubarcticWinter)
    print("atmos_profile", atmos_profile)
    # 通过研究去区的范围去求DEM高度。
    pointUL = dict()
    pointDR = dict()
    pointUL["lat"] = max(TopLeftLatitude, TopRightLatitude, BottomRightLatitude, BottomLeftLatitude)
    pointUL["lon"] = min(TopLeftLongitude, TopRightLongitude, BottomRightLongitude, BottomLeftLongitude)
    pointDR["lat"] = min(TopLeftLatitude, TopRightLatitude, BottomRightLatitude, BottomLeftLatitude)
    pointDR["lon"] = max(TopLeftLongitude, TopRightLongitude, BottomRightLongitude, BottomLeftLongitude)
    meanDEM = (MeanDEM(pointUL, pointDR)) * 0.001
    print("meanDEM", meanDEM)
    return solar_z, solar_a, view_z, view_a, month, day, lat_center, meanDEM, atmos_profile


def read_wavelength(BandId, SatelliteID, SensorID):
    # 校正波段（根据波段名称）
    if SatelliteID in ["GF1", "GF2"]:
        if BandId == 1:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["1"]
            wavelength = Wavelength(0.450, 0.520, SRFband)
        elif BandId == 2:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["2"]
            wavelength = Wavelength(0.520, 0.590, SRFband)
        elif BandId == 3:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["3"]
            wavelength = Wavelength(0.630, 0.690, SRFband)
        elif BandId == 4:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["4"]
            wavelength = Wavelength(0.770, 0.890, SRFband)
    elif SatelliteID == "GF6":
        if SensorID == "PMS":
            if BandId == 1:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["1"]
                wavelength = Wavelength(0.450, 0.520, SRFband)
            elif BandId == 2:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["2"]
                wavelength = Wavelength(0.520, 0.600, SRFband)
            elif BandId == 3:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["3"]
                wavelength = Wavelength(0.630, 0.690, SRFband)
            elif BandId == 4:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["4"]
                wavelength = Wavelength(0.760, 0.900, SRFband)
        else:
            if BandId == 1:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["1"]
                wavelength = Wavelength(0.450, 0.520, SRFband)
            elif BandId == 2:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["2"]
                wavelength = Wavelength(0.520, 0.590, SRFband)
            elif BandId == 3:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["3"]
                wavelength = Wavelength(0.630, 0.690, SRFband)
            elif BandId == 4:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["4"]
                wavelength = Wavelength(0.770, 0.890, SRFband)
            elif BandId == 5:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["5"]
                wavelength = Wavelength(0.690, 0.730, SRFband)
            elif BandId == 6:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["6"]
                wavelength = Wavelength(0.730, 0.770, SRFband)
            elif BandId == 7:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["7"]
                wavelength = Wavelength(0.400, 0.450, SRFband)
            elif BandId == 8:
                SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["8"]
                wavelength = Wavelength(0.590, 0.630, SRFband)
    elif SatelliteID in ["ZY1E", "ZY1F"]:
        if BandId == 1:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["1"]
            wavelength = Wavelength(0.452, 0.522, SRFband)
        elif BandId == 2:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["2"]
            wavelength = Wavelength(0.522, 0.607, SRFband)
        elif BandId == 3:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["3"]
            wavelength = Wavelength(0.635, 0.695, SRFband)
        elif BandId == 4:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["4"]
            wavelength = Wavelength(0.776, 0.896, SRFband)
        elif BandId == 5:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["5"]
            wavelength = Wavelength(0.416, 0.4535, SRFband)
        elif BandId == 6:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["6"]
            wavelength = Wavelength(0.591, 0.6335, SRFband)
        elif BandId == 7:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["7"]
            wavelength = Wavelength(0.708, 0.753, SRFband)
        elif BandId == 8:
            SRFband = config["Parameter"][SatelliteID][SensorID]["SRF"]["8"]
            wavelength = Wavelength(0.871, 1.046, SRFband)

    return wavelength


# 读取大气校正参数
def AtmosphericCorrection(xml_file, m, satellite, sensor):
    # 配置6s模型
    s = SixS()
    s.geometry = Geometry.User()
    s.geometry.solar_z, s.geometry.solar_a, s.geometry.view_z, s.geometry.view_a, s.geometry.month, s.geometry.day, lat_center, meanDEM, s.atmos_profile = read_xmlfile(
        xml_file)
    # 研究区海拔、卫星传感器轨道高度
    s.altitudes = Altitudes()
    s.altitudes.set_target_custom_altitude(meanDEM)
    s.altitudes.set_sensor_satellite_level()
    # 气溶胶类型大陆
    s.aero_profile = AtmosProfile.PredefinedType(AeroProfile.Urban)
    # 下垫面类型
    s.ground_reflectance = GroundReflectance.HomogeneousLambertian(0.36)
    # 550nm气溶胶光学厚度,对应能见度为40km
    s.aot550 = 0.14497
    if sensor != "VIMS":
        s.wavelength = read_wavelength(m, satellite, sensor)
    else:
        DOMTree = xml.dom.minidom.parse(xml_file)
        collection = DOMTree.documentElement
        central_wavelengths = collection.getElementsByTagName('CentralWavelength')[0].childNodes[0].data
        # 将内容按逗号分隔成列表
        wavelength_list = central_wavelengths.split(',')
        s.wavelength = Wavelength(float(wavelength_list[m]))
        # print("wavelength",s.wavelength)
    s.atmos_corr = AtmosCorr.AtmosCorrLambertianFromReflectance(-0.1)
    # 运行6s大气模型
    s.run()
    xa = s.outputs.coef_xa
    xb = s.outputs.coef_xb
    xc = s.outputs.coef_xc
    # x = s.outputs.values
    return (xa, xb, xc)


def get_sesponse(x, y):
    lamda = y / 2
    sigma = (lamda ** 2 / np.log(2)) ** 0.5
    ty = (lamda ** 2 + sigma ** 2 * np.log(2)) ** 0.5
    xx = np.arange(-int(ty * 10), int(ty * 10), 25) / 10
    # xx=np.linspace(-ty,ty,10)
    wt = np.exp(-1 * xx ** 2 / sigma ** 2)
    return int(x * 10) / 10 + xx, wt


# 获取高光谱大气校正参数
def hsi_AtmosphericCorrection(xml_file, bands):
    # 配置6s模型
    s = SixS()
    s.geometry = Geometry.User()
    s.geometry.solar_z, s.geometry.solar_a, s.geometry.view_z, s.geometry.view_a, s.geometry.month, s.geometry.day, lat_center, meanDEM, s.atmos_profile = read_xmlfile(
        xml_file)
    # 研究区海拔、卫星传感器轨道高度
    s.altitudes = Altitudes()
    s.altitudes.set_target_custom_altitude(meanDEM)
    s.altitudes.set_sensor_satellite_level()
    s.atmos_corr = AtmosCorr.AtmosCorrLambertianFromReflectance(0.23)
    # 气溶胶类型大陆
    s.AeroProfile = AeroProfile.PredefinedType(AeroProfile.Urban)
    # 下垫面类型
    s.ground_reflectance = GroundReflectance.HomogeneousLambertian(0.35)
    # 550nm气溶胶光学厚度,对应能见度为40km
    s.aot550 = 0.2
    dd = []
    corr = []
    # 遍历bands中的数据
    for i in tqdm(bands):
        xx, wt = get_sesponse(*i)  # 调用函数获取xx和wt
        # 设置光谱波长范围和权重
        s.wavelength = Wavelength(xx[0] / 1000, xx[-1] / 1000, wt)
        # print("s.wavelength",s.wavelength)
        # 运行模型
        s.run()
        # 将apparent_radiance添加到dd列表中
        dd.append(s.outputs.apparent_radiance)
        # 将系数添加到corr列表中
        corr.append([s.outputs.coef_xa, s.outputs.coef_xb, s.outputs.coef_xc])
    # 将dd和corr转换成numpy数组
    dd = np.array(dd)
    corr = np.array(corr)

    return corr, dd


def run(data_folder, dst_name, model, version):
    print('data_folder: ', data_folder)
    if not os.path.exists(os.path.join(data_folder, "py6s_atomosphere_correction")):
        os.mkdir(os.path.join(data_folder, "py6s_atomosphere_correction"))
    SW_tiff_path, VN_tiff_path, VIMS_path, Ordinary_path, xml_path = get_files_path(data_folder)
    # print(xml_path)
    ordinary_radiometric_correction(data_folder, Ordinary_path, xml_path, config)
    hsi_radiometric_calibration(data_folder, SW_tiff_path)
    hsi_radiometric_calibration(data_folder, VN_tiff_path)
    # vims_radiometric_calibration(VIMS_path)
    # print("radiometric calibration is done")
    # show_RGB(data_folder, dst_name, RGB_bands)
    return os.path.join(data_folder, "py6s_atomosphere_correction")


if __name__ == '__main__':
    data_folder = "./data"
    dst_name = "py6s_atomosphere_correction"
    model = "test"
    version = "1.0"
    run(data_folder, dst_name, model, version)
