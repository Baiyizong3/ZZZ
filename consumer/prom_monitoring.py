# ! C:\ProgramData\anaconda3\envs\kewei
# -*-coding:utf-8 -*-

"""
# File       : prom_monitoring.py
# Time       : 2024/4/3 16:30
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description: 基于promethus的资源监控调度
# Reference  :
"""
import requests
from configparser import ConfigParser
import redis

conf = ConfigParser()
conf.read('config.ini')
prom_url = conf.get('prometheus', 'url')
yx2022_4090_gpu0 = conf.get('prometheus', 'yx2022_4090_gpu0')
yx2022_4090_gpu1 = conf.get('prometheus', 'yx2022_4090_gpu1')
yx2022_4090_gpu2 = conf.get('prometheus', 'yx2022_4090_gpu2')
yx2022_4090_gpu3 = conf.get('prometheus', 'yx2022_4090_gpu3')

redis_host = conf.get('redis', 'host')
redis_port = conf.get('redis', 'port')
redis_password = conf.get('redis', 'password')
redis_db_sta = conf.get('redis', 'db_sta') 
pool_sta = redis.ConnectionPool(host=redis_host, port=redis_port, password=redis_password, db=redis_db_sta)
redis_con_sta = redis.Redis(connection_pool=pool_sta) 

def util(gpu):
    return float(requests.get(
        url=prom_url + 'avg(avg_over_time(nvidia_smi_utilization_gpu_ratio{uuid=~"' + gpu + '"}[2s]))'
    ).json().get('data').get('result')[0].get('value')[1])

def monitoring():
    gpu_util_dict = {
    'yx2022_4090-0': util(yx2022_4090_gpu0),
    'yx2022_4090-1': util(yx2022_4090_gpu1),
    'yx2022_4090-2': util(yx2022_4090_gpu2),
    'yx2022_4090-3': util(yx2022_4090_gpu3)
    }
    filtered_gpu_util_dict = {gpu: util for gpu, util in gpu_util_dict.items() if redis_con_sta.get('gpu{}'.format(gpu.split('-')[1])) is None}
    filtered_gpu_util_dict = {gpu: util for gpu, util in filtered_gpu_util_dict.items() if util < 0.4}
    print(filtered_gpu_util_dict)
    sorted_gpu_list = sorted(filtered_gpu_util_dict, key=lambda x: filtered_gpu_util_dict[x])
    


    return sorted_gpu_list


if __name__ == "__main__":
    monitoring()