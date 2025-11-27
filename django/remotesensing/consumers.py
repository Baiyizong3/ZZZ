# -*-coding:gbk -*-

from channels.generic.websocket import WebsocketConsumer, AsyncWebsocketConsumer
from channels.consumer import StopConsumer
import json
from configparser import ConfigParser
from .postgres import CreateConnection
from datetime import datetime
import uuid
import asyncio
import os
import pandas as pd
import docker
import traceback
#import aiostream
from threading import Thread
import queue
from .md5_test import calculate_md5
import shutil
import ssl


conf = ConfigParser()
conf.read('/code/remotesensing/config.ini')
docker_base_url = conf.get('docker', 'base_url')
postgres_db = conf.get('postgres', 'POSTGRES_DB')
postgres_user = conf.get('postgres', 'POSTGRES_USER')
postgres_password = conf.get('postgres', 'POSTGRES_PASSWORD')
postgres_host = conf.get('postgres', 'HOST')
postgres_port = conf.get('postgres', 'PORT')
cert_path = "./remotesensing/ssl/cert.pem"
key_path = "./remotesensing/ssl/key.pem"
ca_path = "./remotesensing/ssl/ca.pem"
tls_config = docker.tls.TLSConfig(client_cert=(cert_path, key_path), verify=ca_path, ssl_version=ssl.PROTOCOL_TLSv1_2)
# 连接postgres
postgres_con = CreateConnection(
    database_name=postgres_db,
    database_username=postgres_user,
    database_password=postgres_password,
    database_host=postgres_host,
    database_post=postgres_port
)


class UploadConsumer(AsyncWebsocketConsumer):
    def __init(self, *args, **kwargs):
        super().init__(*args, **kwargs)
        self.name = None
        self.zipname = None
        self.size = None
        self.file_path = None
        self.upload_path = None
        self.current_size = None
        self.progress_percent = None
        self.md5 = None
        self.start_time = None
        
    async def websocket_connect(self, message):
        await self.accept()
        await self.send(text_data = json.dumps({'message': "connect"}))
        
    async def websocket_disconnect(self, message):
        raise StopConsumer()
        
    async def websocket_receive(self, message):
        if message.get('text') is not None:
            self.start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            text = message.get('text')
            file_name = text.split('|')[0]
            self.size = int(text.split('|')[1])
            self.md5 = text.split('|')[2]
            self.zipname = file_name
            if file_name.endswith(('.tar', '.zip', '.rar')) is True:
                self.name = file_name[:-4]
            if file_name.endswith('.tar.gz') is True:
                self.name = file_name[:-7]
            results = postgres_con.execute(
                """select 1 from tb_core where source_image_name = '{}' LIMIT 1;""".format(self.name)
            ).first()
            if results is None:
                current_time = datetime.now().strftime('%Y_%m_%dT%H_%M_%S')
                self.upload_path = '/temp/upload/' + 'admin' + current_time
                self.file_path = os.path.join(self.upload_path, self.zipname)
                self.current_size = 0
                os.makedirs(self.upload_path, exist_ok=True)
                await self.send(text_data = json.dumps({'message': "bytestrue"}))
            else:
                log_column = ['image_id', 'image_id_original', 'image_name', 'operation_name', 'start_time', 'end_time','operation_user', 'feedback']
                image_id = str(uuid.uuid3(uuid.NAMESPACE_DNS, self.name))
                end_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                log_data = [image_id, None, self.name, 'insert', self.start_time, end_time, 'admin', 'Data already exists! Skip']
                log_data = [log_data]
                dataframe = pd.DataFrame(data=log_data, columns=log_column)
                dataframe.to_sql('tb_log', postgres_con, if_exists='append', index=False)
                await self.send(text_data = json.dumps({'message': "影像已入库"}))
                await self.send(text_data = json.dumps({'message': "missiondown"}))
        else:
            bytes = message.get('bytes')
            with open(self.file_path, 'ab') as file:
                chunk_size = 1024 * 1024 * 100
                total_size = self.size
                end_size = min(self.current_size + chunk_size, total_size)
                data_chunk = bytes
                file.write(data_chunk)
            self.current_size = end_size
            progress_percent = (self.current_size / total_size) * 100
            self.progress_percent = int(progress_percent)
            await asyncio.sleep(0)
            await self.send(text_data = json.dumps({'message': "上传文件至服务端", 'progress': self.progress_percent}))
            if self.progress_percent == 100:
                md5 = calculate_md5(self.file_path)
                await self.send(text_data = json.dumps({'message': "验证文件完整性", 'progress': 0}))
                if self.md5 ==md5:
                    await self.send(text_data = json.dumps({'message': "验证文件完整性", 'progress': 100}))
                else:
                    await self.send(text_data = json.dumps({'message': "文件缺失"}))
                    self.close()
                client = docker.DockerClient(base_url=docker_base_url, tls=tls_config)
                container = client.containers.run(
                    image="compose-insert",
                    volumes={'/home/rsi-app/insert': {'bind': '/code', 'mode': 'rw'},
                        '/home/rsi-app/temp': {'bind': '/temp', 'mode': 'rw'}},
                    command="python main.py --path {}".format(self.upload_path),
                    detach=True,
                    auto_remove=False)
                logs = container.logs(stream=True, follow=True, tail=0)
                for log in logs:
                    log = log.decode('utf-8')
                    log_tablein = log.replace("\n", " ")
                    latest_log = log.replace("\n", "")
                    latest_log = latest_log.split('_')
                    try: 
                        message = latest_log[0][4:]
                        progress_percent = latest_log[1]
                        await asyncio.sleep(0)
                        await self.send(text_data = json.dumps({'message': message, 'progress': progress_percent}))
                        message_record = message
                    except Exception as e:
                        error_message = f"错误:{message_record}"
                        log_column = ['image_id', 'image_id_original', 'image_name', 'operation_name', 'start_time', 'end_time','operation_user', 'feedback']
                        image_id = str(uuid.uuid3(uuid.NAMESPACE_DNS, self.name))
                        end_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        log_data = [image_id, None, self.name, 'insert', self.start_time, end_time, 'admin', 'Failed!']
                        log_data = [log_data]
                        dataframe = pd.DataFrame(data=log_data, columns=log_column)
                        dataframe.to_sql('tb_log', postgres_con, if_exists='append', index=False)
                        # 删除文件夹
                        shutil.rmtree(self.upload_path)
                        await self.send(text_data = json.dumps({'message': 'Failed, please check the log'}))
                        self.close()
                await self.send(text_data = json.dumps({'message': "missiondown"}))
                
                
class TestConsumer(AsyncWebsocketConsumer):
    def __init(self, *args, **kwargs):
        super().init__(*args, **kwargs)
        self.name = None
        self.zipname = None
        self.size = None
        self.file_path = None
        self.upload_path = None
        self.current_size = None
        self.progress_percent = None
        self.md5 = None
        self.start_time = None
        
    async def websocket_connect(self, message):
        await self.accept()
        await self.send(text_data = json.dumps({'message': "connect"}))
        
    async def websocket_disconnect(self, message):
        raise StopConsumer()
        
    async def websocket_receive(self, message):
            bytes = message.get('bytes')
            with open(self.file_path, 'ab') as file:
                chunk_size = 1024 * 1024 * 100
                data_chunk = bytes
                file.write(data_chunk)
            await asyncio.sleep(0)
            await self.send(text_data = json.dumps({'message': "上传文件至服务端"}))
            if self.progress_percent == 100:
                await self.send(text_data = json.dumps({'message': "missiondown"}))
    

class CalculateConsumer(AsyncWebsocketConsumer):
    #def __init(self, *args, **kwargs):
        #super().init__(*args, **kwargs)
        #self.name = None
        
    async def websocket_connect(self, message):
        await self.accept()
        await self.send(text_data = json.dumps({'message': "connect"}))
        
    async def websocket_disconnect(self, message):
        raise StopConsumer()
        
    async def websocket_receive(self, message):
        text = message.get('text')
        print(text)
        image_id = text.split('|')[0]
        calculate = text.split('|')[1]
        user_name = text.split('|')[2]
        client = docker.DockerClient(base_url=docker_base_url, tls=tls_config)
        container = client.containers.run(
            image="compose_{}".format(calculate),
            volumes={'/home/rsi-app/{}'.format(calculate): {'bind': '/code', 'mode': 'rw'},
                    '/home/rsi-app/temp': {'bind': '/temp', 'mode': 'rw'}},
            command="python main.py --image_id {} --user_name {}".format(image_id, user_name),
            detach=True,
            auto_remove=True)
        logs = container.logs(stream=True, follow=True, tail=0)
        for log in logs:
            log = log.decode('utf-8')
            latest_log = log.replace("\n", "")
            print(latest_log)
            latest_log = latest_log.split('_')
            message = latest_log[0][4:]
            progress_percent = latest_log[1]
            await asyncio.sleep(0)
            #await self.send(text_data = json.dumps({'message': message}))
            await self.send(text_data = json.dumps({'message': message, 'progress': progress_percent}))
        self.close()
        
    