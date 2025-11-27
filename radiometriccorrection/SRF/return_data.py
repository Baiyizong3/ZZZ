import pandas as pd

# 读取xlsx文件
df = pd.read_excel('ZY1E/ZY-1 02D.xlsx_ZY1E_1.xlsx')

# 根据卫星信息填写波段长度
column1_data = df[(df.iloc[:, 0] >= 452) & (df.iloc[:, 0] <= 521)].iloc[:, 1]

column2_data = df[(df.iloc[:, 0] >= 522) & (df.iloc[:, 0] <= 607)].iloc[:, 2]

column3_data = df[(df.iloc[:, 0] >= 635) & (df.iloc[:, 0] <= 694)].iloc[:, 3]

column4_data = df[(df.iloc[:, 0] >= 776) & (df.iloc[:, 0] <= 895)].iloc[:, 4]

column5_data = df[(df.iloc[:, 0] >= 416) & (df.iloc[:, 0] <= 452)].iloc[:, 5]

column6_data = df[(df.iloc[:, 0] >= 591) & (df.iloc[:, 0] <= 633)].iloc[:, 6]

column7_data = df[(df.iloc[:, 0] >= 708) & (df.iloc[:, 0] <= 752)].iloc[:, 7]

column8_data = df[(df.iloc[:, 0] >= 871) & (df.iloc[:, 0] <= 1047)].iloc[:, 8]

# 打印结果，以逗号分隔每个数据
print('B1谱段:', ','.join(map(str, column1_data.values)))
print('B2谱段:', ','.join(map(str, column2_data.values)))
print('B3谱段:', ','.join(map(str, column3_data.values)))
print('B4谱段:', ','.join(map(str, column4_data.values)))
print('B5谱段:', ','.join(map(str, column5_data.values)))
print('B6谱段:', ','.join(map(str, column6_data.values)))
print('B7谱段:', ','.join(map(str, column7_data.values)))
print('B8谱段:', ','.join(map(str, column8_data.values)))