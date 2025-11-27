# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : readrpbrpc.py
# Time       : 2023/4/4 9:30
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""


#读取.rpb文件，获取rpc
def readrpbrpc(filepath):
    rpc={}
    with open(filepath, 'r') as f:
        try:
            line = f.read().splitlines()
            n = len(line)
            A = []  # 记录每一个
            num = 0  # num为行数
            for fileline in line:
                num += 1
                fileline = str(fileline)
                if 'errBias =' in fileline:
                    rpc['ERR_BIAS']=fileline[fileline.find('=') + 1:-1].strip()
                if 'errRand =' in fileline:
                    rpc['ERR_RAND']=fileline[fileline.find('=') + 1:-1].strip()
                if 'lineOffset =' in fileline:
                    rpc['LINE_OFF'] = fileline[fileline.find('=') + 1:-1].strip()
                if 'sampOffset =' in fileline:
                    rpc['SAMP_OFF'] = fileline[fileline.find('=') + 1:-1].strip()
                if 'latOffset =' in fileline:
                    rpc['LAT_OFF'] = fileline[fileline.find('=') + 1:-1].strip()
                if 'longOffset =' in fileline:
                    rpc['LONG_OFF'] = fileline[fileline.find('=') + 1:-1].strip()
                if 'heightOffset =' in fileline:
                    rpc['HEIGHT_OFF'] = fileline[fileline.find('=') + 1:-1].strip()
                if 'lineScale =' in fileline:
                    rpc['LINE_SCALE'] = fileline[fileline.find('=') + 1:-1].strip()
                if 'sampScale =' in fileline:
                    rpc['SAMP_SCALE'] = fileline[fileline.find('=') + 1:-1].strip()
                if 'latScale =' in fileline:
                    rpc['LAT_SCALE'] = fileline[fileline.find('=') + 1:-1].strip()
                if 'longScale =' in fileline:
                    rpc['LONG_SCALE'] = fileline[fileline.find('=') + 1:-1].strip()
                if 'heightScale =' in fileline:
                    rpc['HEIGHT_SCALE'] = fileline[fileline.find('=') + 1:-1].strip()
                if 'lineNumCoef =' in fileline:
                    lineNum = num  # linenum为lineNumCoef下一行的索引值
                    for j in range(num, n):
                        if ');' in str(line[j]):
                            A.append(j + 1)
            if len(A) != 0:
                # 将行数利用逗号转换为字符串数组
                lineNumCoef = []
                lineDenCoef = []
                sampNumCoef = []
                sampDenCoef = []
                for i in range(lineNum, A[0]):
                    if i == A[0] - 1:
                        lineNumCoef.append(eval(line[i][:-2]))
                        break
                    lineNumCoef.append(eval(line[i][:-1]))
                for i in range(A[0] + 1, A[1]):
                    if i == A[1] - 1:
                        lineDenCoef.append(eval(line[i][:-2]))
                        break
                    lineDenCoef.append(eval(line[i][:-1]))
                for i in range(A[1] + 1, A[2]):
                    if i == A[2] - 1:
                        sampNumCoef.append(eval(line[i][:-2]))
                        break
                    sampNumCoef.append(eval(line[i][:-1]))
                for i in range(A[2] + 1, A[3]):
                    if i == A[3] - 1:
                        sampDenCoef.append(eval(line[i][:-2]))
                        break
                    sampDenCoef.append(eval(line[i][:-1]))
            lineNumCoef =' '.join(str(i) for i in lineNumCoef)
            lineDenCoef =' '.join(str(i) for i in lineDenCoef)
            sampNumCoef =' '.join(str(i) for i in sampNumCoef)
            sampDenCoef =' '.join(str(i) for i in sampDenCoef)
            rpc['LINE_NUM_COEFF'] = lineNumCoef
            rpc['LINE_DEN_COEFF'] = lineDenCoef
            rpc['SAMP_NUM_COEFF'] = sampNumCoef
            rpc['SAMP_DEN_COEFF'] = sampDenCoef
        finally:
            f.close()
    return rpc

#读取rpc.txt文件，获得rpc信息
def readrpctxt(filepath):
    rpc = {}
    with open(filepath, 'r') as f:
        try:
            line = f.read().splitlines()
            n = len(line)
            A = []  # 记录每一个
            num = 0  # num为行数
            for fileline in line:
                num += 1
                fileline = str(fileline)
                if 'LINE_OFF:' in fileline:
                    rpc['LINE_OFF'] = fileline[fileline.find(':') + 1:-7].strip()
                if 'SAMP_OFF:' in fileline:
                    rpc['SAMP_OFF'] = fileline[fileline.find(':') + 1:-7].strip()
                if 'LAT_OFF:' in fileline:
                    rpc['LAT_OFF'] = fileline[fileline.find(':') + 1:-8].strip()
                if 'LONG_OFF: ' in fileline:
                    rpc['LONG_OFF'] = fileline[fileline.find(':') + 1:-8].strip()
                if 'HEIGHT_OFF:' in fileline:
                    rpc['HEIGHT_OFF'] = fileline[fileline.find(':') + 1:-7].strip()
                if 'LINE_SCALE:' in fileline:
                    rpc['LINE_SCALE'] = fileline[fileline.find(':') + 1:-7].strip()
                if 'SAMP_SCALE:' in fileline:
                    rpc['SAMP_SCALE'] = fileline[fileline.find(':') + 1:-7].strip()
                if 'LAT_SCALE:' in fileline:
                    rpc['LAT_SCALE'] = fileline[fileline.find(':') + 1:-8].strip()
                if 'LONG_SCALE: ' in fileline:
                    rpc['LONG_SCALE'] = fileline[fileline.find(':') + 1:-8].strip()
                if 'HEIGHT_SCALE:' in fileline:
                    rpc['HEIGHT_SCALE'] = fileline[fileline.find(':') + 1:-7].strip()
                if 'LINE_NUM_COEFF' in fileline:
                    lineNum = num  # linenum为lineNumCoef下一行的索引值
                    for j in range(num, n):
                        if '_20:' in str(line[j]):
                            A.append(j + 1)
                    break
            if len(A) != 0:
                # 将行数利用逗号转换为字符串数组
                lineNumCoef = []
                lineDenCoef = []
                sampNumCoef = []
                sampDenCoef = []
                for i in range(lineNum-1, A[0]-1):
                    fileline=line[i]
                    fileline = str(fileline)
                    linenumcoef=fileline[fileline.find(':') + 1:].strip()
                    lineNumCoef.append(linenumcoef)
                for i in range(A[0], A[1]-1):
                    fileline=line[i]
                    fileline = str(fileline)
                    linedencoef=fileline[fileline.find(':') + 1:].strip()
                    lineDenCoef.append(linedencoef)
                for i in range(A[1], A[2] - 1):
                    fileline = line[i]
                    fileline = str(fileline)
                    sampnumcoef = fileline[fileline.find(':') + 1:].strip()
                    sampNumCoef.append(sampnumcoef)
                for i in range(A[2], A[3]-1):
                    fileline=line[i]
                    fileline = str(fileline)
                    sampdencoef=fileline[fileline.find(':') + 1:].strip()
                    sampDenCoef.append(sampdencoef)
            lineNumCoef =' '.join(str(i) for i in lineNumCoef)
            lineDenCoef =' '.join(str(i) for i in lineDenCoef)
            sampNumCoef =' '.join(str(i) for i in sampNumCoef)
            sampDenCoef =' '.join(str(i) for i in sampDenCoef)
            rpc['LINE_NUM_COEFF'] = lineNumCoef
            rpc['LINE_DEN_COEFF'] = lineDenCoef
            rpc['SAMP_NUM_COEFF'] = sampNumCoef
            rpc['SAMP_DEN_COEFF'] = sampDenCoef
            rpc['ERR_BIAS']=1.0
            rpc['ERR_RAND']=0.0
        finally:
            f.close()
    return rpc

def readrpc(filepath):
  if filepath.endswith('rpc.txt'):
      rpc = readrpctxt(filepath)
  elif filepath.endswith(('rpc', 'rpb')):
      rpc = readrpbrpc(filepath)
  return rpc