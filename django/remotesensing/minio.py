# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : minio_con.py
# Time       : 2023/3/31 14.15
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
"""
import boto3
import os
import logging
from botocore.exceptions import ClientError
import sys
import threading
import time


class S3:
    def __init__(self, access_key, secret_key, endpoint_url):
        self.s3 = boto3.client(
            's3',
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            endpoint_url=endpoint_url
        )
        self.s3_resource = boto3.resource(
            's3',
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            endpoint_url=endpoint_url
        )

    # 上传文件
    def uploadfile(self, file_path, bucket_name, object_name=None, content_type="binary/octet-stream"):
        if object_name is None:
            object_name = os.path.basename(file_path)
        try:
            response = self.s3.upload_file(
                file_path, bucket_name, object_name,
                ExtraArgs={'ContentType': "{}".format(content_type)}
            )
        except ClientError as e:
            logging.error(e)
            return False
        return True

    # 上传文件夹
    def uploaddir(self,dir, bucket_name, object_dir):
        file_name = os.path.basename(dir)
        for root, dirs, files in os.walk(dir):
            for file in files:
                dest_path = root.replace(dir, "").replace(os.sep, '/')
                s3_file = f'{file_name}/{dest_path}/{file}'.replace('//', '/')
                s3_file = object_dir + '/' + s3_file
                local_file = os.path.join(root, file)
                self.s3.upload_file(local_file, bucket_name, s3_file)
                
    # 上传文件附进度
    def uploadfile_progress(self, file_path, bucket_name, object_name=None, content_type="binary/octet-stream"):
        if object_name is None:
            object_name = os.path.basename(file_path)
        try:
            file_size = os.path.getsize(file_path)
            with open(file_path, 'rb') as file:
                response = self.s3.upload_file(
                    file_path, bucket_name, object_name,
                    ExtraArgs={'ContentType': "{}".format(content_type)},
                    Callback=ProgressPercentage(file_path, file_size)
                )
        except ClientError as e:
            logging.error(e)
            return False
        return True
        
    # 上传文件夹附进度
    def uploaddir_progress(self,dir, bucket_name, object_dir):
        # 读取文件夹总大小    
        def get_folder_size(folder_path):
            total_size = 0
            for dirpath, dirnames, filenames in os.walk(folder_path):
                for filename in filenames:
                    file_path = os.path.join(dirpath, filename)
                    total_size += os.path.getsize(file_path)
            return total_size
        
        file_name = os.path.basename(dir)
        total_size = get_folder_size(dir)
        current_size = 0
        for root, dirs, files in os.walk(dir):
            for file in files:
                dest_path = root.replace(dir, "").replace(os.sep, '/')
                s3_file = f'{file_name}/{dest_path}/{file}'.replace('//', '/')
                s3_file = object_dir + '/' + s3_file
                local_file = os.path.join(root, file)
                self.s3.upload_file(local_file, bucket_name, s3_file)
                current_size += os.path.getsize(local_file)
                sys.stdout.write(
                    '\x1b[2K'
                )
                sys.stdout.flush()
                print('上传解压文件至对象存储_{}'.format(int(100 * current_size / total_size)))

    # 下载文件
    def downloadfiles(self, bucket_name, object_name, local_dir):
        bucket = self.s3_resource.Bucket(bucket_name)
        for obj in bucket.objects.filter(Prefix=object_name):
            target = obj.key if local_dir is None \
                else os.path.join(local_dir, os.path.relpath(obj.key, object_name))
            if not os.path.exists(os.path.dirname(target)):
                os.makedirs(os.path.dirname(target))
            if obj.key[-1] == '/':
                continue
            bucket.download_file(obj.key, target)
        #self.s3.download_file(bucket_name, object_name, file_path)
    
    # 统计已用空间大小
    def total_size(self, bucket_name):
        bucket = self.s3_resource.Bucket(bucket_name)
        files_in_bucket = list(bucket.objects.all())
        sizes = [f.size for f in files_in_bucket]
        sizes = sum(sizes) /1024 / 1024 / 1024 / 1024
        return sizes
        
    
    
#上传与下载进度函数
class ProgressPercentage(object):
    def __init__(self, filename, file_size):
        self._filename= filename
        self._size = file_size
        self._seen_so_far = 0
        self._lock = threading.Lock()
    def __call__(self, bytes_amount):
        with self._lock:
            self._seen_so_far += bytes_amount
            if self._seen_so_far % (1024 * 1024 * 50) ==0:
                percentage = (self._seen_so_far / self._size) * 100
                sys.stdout.write(
                    '\x1b[2K'
                )
                sys.stdout.flush()
                print('上传文件至对象存储_{}'.format(int(100 * self._seen_so_far / self._size)))