# !/usr/bin/env python
# -*-coding:utf-8 -*-

"""
# File       : minio_con.py
# Time       : 2023/3/31 14.15
# Author     : jins
# Email      : 51253901072@stu.ecnu.edu.cn
# Description:
"""

from sqlalchemy import create_engine


def CreateConnection(database_name,database_username,database_password,database_host,database_post):
    url = 'postgresql://{}:{}@{}:{}/{}'
    url = url.format(database_username,database_password,database_host,database_post,database_name)
    engine = create_engine(url)
    conn = engine.connect()
    return conn
