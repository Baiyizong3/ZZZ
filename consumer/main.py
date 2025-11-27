# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : main.py
# Time       : 2023/11/8 16:00
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
# Reference  :
"""
import redis
from configparser import ConfigParser
from python_on_whales import DockerClient
import time
import os
import shutil
from prom_monitoring import monitoring





def func():
    # 读取config参数文件
    conf = ConfigParser()
    conf.read('config.ini')
    redis_host = conf.get('redis', 'host')
    redis_port = conf.get('redis', 'port')
    redis_password = conf.get('redis', 'password')
    redis_db_que = conf.get('redis', 'db_que')
    redis_queue = conf.get('redis', 'queue')
    redis_db_sta = conf.get('redis', 'db_sta')    
    
    
    host_yx2022_4090 = conf.get('docker', 'yx2022_4090_url')
    tlscert_yx2022_4090 = "/code/ssl/yx2022-4090-docker-key/cert.pem"
    tlskey_yx2022_4090 = "/code/ssl/yx2022-4090-docker-key/key.pem"
    tlscacert_yx2022_4090 = "/code/ssl/yx2022-4090-docker-key/ca.pem"
    docker_yx2022_4090 = DockerClient(
        host=host_yx2022_4090,
        tls=True,
        tlsverify=True,
        tlscacert=tlscacert_yx2022_4090,
        tlscert=tlscert_yx2022_4090,
        tlskey=tlskey_yx2022_4090
    )
    print('docker_yx2022_4090 up')
    host_master = conf.get('docker', 'base_url')
    tlscert_master = "/code/ssl/master-docker-key/cert.pem"
    tlskey_master = "/code/ssl/master-docker-key/key.pem"
    tlscacert_master = "/code/ssl/master-docker-key/ca.pem"
    docker_master = DockerClient(
        host=host_master,
        tls=True,
        tlsverify=True,
        tlscacert=tlscacert_master,
        tlscert=tlscert_master,
        tlskey=tlskey_master
    )
    print('docker_master up')
    # 连接redis
    pool_que = redis.ConnectionPool(host=redis_host, port=redis_port, password=redis_password, db=redis_db_que)
    redis_con_que = redis.Redis(connection_pool=pool_que)
    pool_sta = redis.ConnectionPool(host=redis_host, port=redis_port, password=redis_password, db=redis_db_sta)
    redis_con_sta = redis.Redis(connection_pool=pool_sta)
    print('redis up')
    while True:
      redis_mes = redis_con_que.xread({redis_queue: "0-0"}, 1, block=1000*5)
      if len(redis_mes) == 0:
          print('no data')
          continue
      else:
          print('there is a task')
          tool = redis_mes[0][1][0][1][b'tool'].decode('utf-8')
          print(tool)
          match tool:
              case 'index_calculation':
                  redis_id = redis_mes[0][1][0][0].decode('utf-8')
                  image_id_dst = redis_mes[0][1][0][1][b'image_id_dst'].decode('utf-8')
                  image_id = redis_mes[0][1][0][1][b'image_id'].decode('utf-8')
                  user_name = redis_mes[0][1][0][1][b'user_name'].decode('utf-8')
                  name = redis_mes[0][1][0][1][b'name'].decode('utf-8')
                  version = redis_mes[0][1][0][1][b'version'].decode('utf-8')
                  model = redis_mes[0][1][0][1][b'model'].decode('utf-8')
                  file_path_server = redis_mes[0][1][0][1][b'file_path_server'].decode('utf-8')
                  print(f'{image_id_dst}start, {user_name}, {name}, {model}')
                  cmd = ["python", "main.py", "--image_id", image_id, "--user_name", user_name, "--name", name, "--version", version, "--model", model, "--image_id_dst", image_id_dst, "--tool", tool]
                  container = docker_master.run("compose_{}".format(model),
                            volumes=[(file_path_server, "/temp", "rw"), ('/home/rsi-app/index_calculation', "/code", "rw")],
                            command=cmd,
                            remove=False,
                            detach=True,
                            )
                  redis_con_que.xdel(redis_queue, redis_id)
                  print(f'{image_id_dst} end')
              case 'orthographic_correction':
                  redis_id = redis_mes[0][1][0][0].decode('utf-8')
                  image_id_dst = redis_mes[0][1][0][1][b'image_id_dst'].decode('utf-8')
                  image_id = redis_mes[0][1][0][1][b'image_id'].decode('utf-8')
                  user_name = redis_mes[0][1][0][1][b'user_name'].decode('utf-8')
                  name = redis_mes[0][1][0][1][b'name'].decode('utf-8')
                  version = redis_mes[0][1][0][1][b'version'].decode('utf-8')
                  model = redis_mes[0][1][0][1][b'model'].decode('utf-8')
                  file_path_server = redis_mes[0][1][0][1][b'file_path_server'].decode('utf-8')
                  print(f'{image_id_dst}start, {user_name}, {name}, {model}')
                  match model:
                      case 'rpc_correction':
                          cmd = ["python", "main.py", "--image_id", image_id, "--user_name", user_name, "--name", name, "--version", version, "--model", model, "--image_id_dst", image_id_dst]
                          container = docker_yx2022_4090.run("compose_{}".format(model),
                                    volumes=[(file_path_server, "/temp", "rw")],
                                    command=cmd,
                                    remove=False,
                                    detach=True,
                                    )
                      case 'geometric_precision_correction':
                          cmd = ["python", "main.py", "--image_id", image_id, "--user_name", user_name, "--name", name, "--version", version, "--model", model, "--image_id_dst", image_id_dst, "--tool", tool]
                          container = docker_yx2022_4090.run("compose_geometric_precision_correction",
                                    volumes=[(file_path_server, "/temp", "rw"), ('/home/rsi-app/2023_moscia_overlap_part2_reproject.tif', "/home/rsi-app/2023_moscia_overlap_part2_reproject.tif", "rw")],
                                    command=cmd,
                                    remove=False,
                                    detach=True,
                                    )
                  redis_con_que.xdel(redis_queue, redis_id)
                  print(f'{image_id_dst} end')
              case 'radiation_correction':
                  redis_id = redis_mes[0][1][0][0].decode('utf-8')
                  image_id_dst = redis_mes[0][1][0][1][b'image_id_dst'].decode('utf-8')
                  image_id = redis_mes[0][1][0][1][b'image_id'].decode('utf-8')
                  user_name = redis_mes[0][1][0][1][b'user_name'].decode('utf-8')
                  name = redis_mes[0][1][0][1][b'name'].decode('utf-8')
                  version = redis_mes[0][1][0][1][b'version'].decode('utf-8')
                  model = redis_mes[0][1][0][1][b'model'].decode('utf-8')
                  file_path_server = redis_mes[0][1][0][1][b'file_path_server'].decode('utf-8')
                  print(f'{image_id_dst}start, {user_name}, {name}, {model}')
                  cmd = ["python", "main.py", "--image_id", image_id, "--user_name", user_name, "--name", name, "--version", version, "--model", model, "--image_id_dst", image_id_dst]
                  container = docker_yx2022_4090.run("compose_6s".format(model),
                            volumes=[(file_path_server, "/temp", "rw")],
                            command=cmd,
                            remove=False,
                            detach=True,
                            )
                  redis_con_que.xdel(redis_queue, redis_id)
                  print(f'{image_id_dst} end')
              case 'image_fusion':
                  redis_id = redis_mes[0][1][0][0].decode('utf-8')
                  image_id_dst = redis_mes[0][1][0][1][b'image_id_dst'].decode('utf-8')
                  image_id = redis_mes[0][1][0][1][b'image_id'].decode('utf-8')
                  user_name = redis_mes[0][1][0][1][b'user_name'].decode('utf-8')
                  name = redis_mes[0][1][0][1][b'name'].decode('utf-8')
                  version = redis_mes[0][1][0][1][b'version'].decode('utf-8')
                  model = redis_mes[0][1][0][1][b'model'].decode('utf-8')
                  file_path_server = redis_mes[0][1][0][1][b'file_path_server'].decode('utf-8')
                  print(f'{image_id_dst}start, {user_name}, {name}, {model}')
                  cmd = ["python", "main.py", "--image_id", image_id, "--user_name", user_name, "--name", name, "--version", version, "--model", model, "--image_id_dst", image_id_dst]
                  container = docker_yx2022_4090.run("compose-image_fusion".format(model),
                            volumes=[(file_path_server, "/temp", "rw")],
                            command=cmd,
                            remove=False,
                            detach=True,
                            )
                  redis_con_que.xdel(redis_queue, redis_id)
                  print(f'{image_id_dst} end')
              case 'building_extraction' | 'field_extraction' | 'water_extraction' | 'landuse_classification' | 'road_extraction' | 'object_detection_obb' | 'photovoltaic_extraction' | 'greenhouse_extraction':
                  gpu_list = monitoring()
                  if len(gpu_list) != 0:
                      gpu = gpu_list[0].split('-')[1]
                      print(f'free gpu{gpu}')
                      redis_id = redis_mes[0][1][0][0].decode('utf-8')
                      image_id_dst = redis_mes[0][1][0][1][b'image_id_dst'].decode('utf-8')
                      image_id = redis_mes[0][1][0][1][b'image_id'].decode('utf-8')
                      user_name = redis_mes[0][1][0][1][b'user_name'].decode('utf-8')
                      name = redis_mes[0][1][0][1][b'name'].decode('utf-8')
                      version = redis_mes[0][1][0][1][b'version'].decode('utf-8')
                      model = redis_mes[0][1][0][1][b'model'].decode('utf-8')
                      file_path_server = redis_mes[0][1][0][1][b'file_path_server'].decode('utf-8')
                      print(f'{image_id_dst}start, {user_name}, {name}, {model}, gpu{gpu}')
                      cmd = ["python", "main.py", "--image_id", image_id, "--user_name", user_name, "--name", name, "--version", version, "--model", model, "--image_id_dst", image_id_dst, "--tool", tool]
                      container = docker_yx2022_4090.run("compose_{}".format(tool, model),
                                volumes=[(file_path_server, "/temp", "rw")],
                                command=cmd,
                                remove=False,
                                runtime="nvidia",
                                gpus=f"device={gpu}",
                                detach=True,
                                # stream=True,
                                )
                      redis_con_sta.setex(f'gpu{gpu}', 30, 'nofree')
                      redis_con_que.xdel(redis_queue, redis_id)
                      print(f'{image_id_dst} end')
                  else:
                      print('waiting for free GPU')
              case 'change_detection':
                  gpu_list = monitoring()
                  if len(gpu_list) != 0:
                      gpu = gpu_list[0].split('-')[1]
                      print(f'free gpu{gpu}')
                      redis_id = redis_mes[0][1][0][0].decode('utf-8')
                      image_id_dst = redis_mes[0][1][0][1][b'image_id_dst'].decode('utf-8')
                      image_id = redis_mes[0][1][0][1][b'image_id'].decode('utf-8')
                      user_name = redis_mes[0][1][0][1][b'user_name'].decode('utf-8')
                      name = redis_mes[0][1][0][1][b'name'].decode('utf-8')
                      version = redis_mes[0][1][0][1][b'version'].decode('utf-8')
                      model = redis_mes[0][1][0][1][b'model'].decode('utf-8')
                      file_path_server = redis_mes[0][1][0][1][b'file_path_server'].decode('utf-8')
                      image_time1 = redis_mes[0][1][0][1][b'image_time1'].decode('utf-8')
                      image_time2 = redis_mes[0][1][0][1][b'image_time2'].decode('utf-8')
                      image_id = [image_time1, image_time2]
                      print(f'{image_id_dst}start, {user_name}, {name}, {model}, gpu{gpu}')
                      cmd = ["python", "main.py", "--image_id", image_id, "--user_name", user_name, "--name", name, "--version", version, "--model", model, "--image_id_dst", image_id_dst, "--tool", tool]
                      container = docker_yx2022_4090.run("compose_building_changedetection".format(tool, model),
                                volumes=[(file_path_server, "/temp", "rw")],
                                command=cmd,
                                remove=False,
                                runtime="nvidia",
                                gpus=f"device={gpu}",
                                detach=True,
                                # stream=True,
                                )
                      redis_con_sta.setex(f'gpu{gpu}', 30, 'nofree')
                      redis_con_que.xdel(redis_queue, redis_id)
                      print(f'{image_id_dst} end')
                  else:
                      print('waiting for free GPU')
              case 'insert':
                  redis_id = redis_mes[0][1][0][0].decode('utf-8')
                  id = redis_mes[0][1][0][1][b'id'].decode('utf-8')
                  path = redis_mes[0][1][0][1][b'path'].decode('utf-8')
                  filename = redis_mes[0][1][0][1][b'filename'].decode('utf-8')
                  print(f'{id}start, insert')
                  cmd = ["python", "main.py", "--path", path.replace('chunked_uploads', 'temp'), "--filename", filename, "--id", id]
                  container = docker_master.run("compose-insert",
                            volumes = [('/home/rsi-app/insert', "/code", "rw"), ('/home/rsi-app/django/chunked_uploads', "/temp", "rw")],
                            command=cmd,
                            remove=False,
                            detach=True
                            )
                  redis_con_que.xdel(redis_queue, redis_id)
                  print(f'{id} end')
                  
                  
          
          time.sleep(5)

if __name__ == '__main__':
    # volumes=[(file_path_server, "/temp", "rw"), ('/home/rsi-app/rpc_correction', "/code", "rw")],
    func()