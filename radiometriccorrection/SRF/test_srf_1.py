import numpy as np
import pandas as pd
from scipy.interpolate import interp1d

# 读取Excel文件
file_path = r'ZY1E/ZY-1 02D.xlsx'  # 替换为你的Excel文件路径
# 最好是把每个Sheet提取出来单独成表
df = pd.read_excel(file_path,'Sheet1',)

# 提取数据（如果第一行有标题，需要把标题去掉）
wavelength = df.iloc[:, 0].values
B1 = df.iloc[:, 1].values
B2 = df.iloc[:, 2].values
B3 = df.iloc[:, 3].values
B4 = df.iloc[:, 4].values
B5 = df.iloc[:, 5].values
B6 = df.iloc[:, 6].values
B7 = df.iloc[:, 7].values
B8 = df.iloc[:, 8].values
# 创建插值函数
interp_B1 = interp1d(wavelength, B1, kind='linear')
interp_B2 = interp1d(wavelength, B2, kind='linear')
interp_B3 = interp1d(wavelength, B3, kind='linear')
interp_B4 = interp1d(wavelength, B4, kind='linear')
interp_B5 = interp1d(wavelength, B5, kind='linear')
interp_B6 = interp1d(wavelength, B6, kind='linear')
interp_B7 = interp1d(wavelength, B7, kind='linear')
interp_B8 = interp1d(wavelength, B8, kind='linear')
# 定义插值点（根据波长范围）
new_wavelength = np.arange(350, 1100, 2.5)

# 获取插值结果
new_B1 = interp_B1(new_wavelength)
new_B2 = interp_B2(new_wavelength)
new_B3 = interp_B3(new_wavelength)
new_B4 = interp_B4(new_wavelength)
new_B5 = interp_B5(new_wavelength)
new_B6 = interp_B6(new_wavelength)
new_B7 = interp_B7(new_wavelength)
new_B8 = interp_B8(new_wavelength)
# 创建新的DataFrame保存结果
new_data = {
    '波长/nm': new_wavelength,
    'B1谱段': new_B1,
    'B2谱段': new_B2,
    'B3谱段': new_B3,
    'B4谱段': new_B4,
    'B5谱段': new_B5,
    'B6谱段': new_B6,
    'B7谱段': new_B7,
    'B8谱段': new_B8
}
new_df = pd.DataFrame(new_data)

# 保存结果到新的Excel文件
output_file_path = file_path + '_ZY1E_1.xlsx'  # 替换为你想保存的文件路径
new_df.to_excel(output_file_path, index=False)

print("插值完成并保存到文件：", output_file_path)
