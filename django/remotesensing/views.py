from rest_framework.pagination import PageNumberPagination
from .models import TbSelect, TbCore, TbLog, TbOrderPrivilege, TbOrder, TbTool, TbProgress, TbOrbit, TbOrbit_P, TbModelzoo, TbModelzoocla, TbPara, TbOrbitInfo, User, ConfirmString, TbCountys, ChunkedUpload
from .serializers import TbSelectSerializer, AdminSerializer, TbLogSerializer, TbOrderPrivilegeSerializer, TbToolSerializer, TbProgressSerializer, TbOrbitSerializer, TbCalLogSerializer, TbModelzooSerializer, TbModelzooclaSerializer, TbParaSerializer, TbOrbitInfoSerializer, TbCountysSerializer, ChunkedUploadSerializer, ChunkedUploadSerializer2, TbOrbitPSerializer, ProductDownloadSerializer, ProcessedDataDownloadSerializer
from .exceptions import ChunkedUploadError
from django.views import View
from django.http import FileResponse
from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser
from django.http import HttpResponse, StreamingHttpResponse
from django.db import connection
import numpy as np
from django.db.models import Q, Count
from django.db.models.functions import TruncYear
from django.views.generic import View
import docker
from configparser import ConfigParser
from datetime import datetime, timedelta, time
from django.contrib.gis.geos import GEOSGeometry
import os
from .postgres import CreateConnection
import pandas as pd
import shutil
import uuid
import json
import remotesensing.minio as minio
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
import ssl
from python_on_whales import DockerClient
from django.shortcuts import render
import markdown
import redis
from django.core.paginator import InvalidPage
from rest_framework.exceptions import NotFound
import math
from django.shortcuts import redirect
import pytz
from rest_framework.decorators import action
from django.contrib.auth.models import User
from django.contrib import auth
from captcha.views import CaptchaStore, captcha_image
from django.http import JsonResponse
import base64
import random
import string
from email_validator import validate_email, EmailNotValidError
import re
from django.core.mail import EmailMultiAlternatives
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from rest_framework.authentication import SessionAuthentication,BaseAuthentication
from rest_framework.permissions import AllowAny,IsAuthenticatedOrReadOnly,IsAuthenticated,IsAdminUser
from django.middleware.csrf import get_token ,rotate_token
from django.utils.cache import patch_response_headers
from django.core.serializers import serialize
from rest_framework.generics import GenericAPIView
from rest_framework.mixins import ListModelMixin, RetrieveModelMixin
from remotesensing import settings as _settings
from django.views.decorators.cache import cache_page
from django.shortcuts import get_object_or_404
from django.db.models.functions import Cast
from django.db.models import DateField, Max
from shapely.geometry import shape, MultiPolygon
import pyproj
from keycloak import KeycloakOpenID
from keycloak.exceptions import KeycloakGetError, KeycloakError
from django.conf import settings
from sqlalchemy import create_engine



conf = ConfigParser()
conf.read('/code/remotesensing/config.ini')
docker_base_url = conf.get('docker', 'base_url')
postgres_db = conf.get('postgres', 'POSTGRES_DB')
postgres_user = conf.get('postgres', 'POSTGRES_USER')
postgres_password = conf.get('postgres', 'POSTGRES_PASSWORD')
postgres_host = conf.get('postgres', 'HOST')
postgres_port = conf.get('postgres', 'PORT')
postgres_uav_db = conf.get('postgres_uav', 'POSTGRES_DB')
postgres_uav_user = conf.get('postgres_uav', 'POSTGRES_USER')
postgres_uav_password = conf.get('postgres_uav', 'POSTGRES_PASSWORD')
postgres_uav_host = conf.get('postgres_uav', 'HOST')
postgres_uav_port = conf.get('postgres_uav', 'PORT')
minio_access_key = conf.get('minio', 'access_key')
minio_secret_key = conf.get('minio', 'secret_key')
minio_endpoint_url = conf.get('minio', 'endpoint_url')
redis_host = conf.get('redis', 'host')
redis_port = conf.get('redis', 'port')
redis_password = conf.get('redis', 'password')
redis_db_sta = conf.get('redis', 'db_sta')
redis_db_que = conf.get('redis', 'db_que')
email_host_user = conf.get('email', 'host_user')
cert_path = "./remotesensing/ssl/cert.pem"
key_path = "./remotesensing/ssl/key.pem"
ca_path = "./remotesensing/ssl/ca.pem"
tls_config = docker.tls.TLSConfig(client_cert=(cert_path, key_path), verify=ca_path, ssl_version=ssl.PROTOCOL_TLSv1_2)
#host = "tcp://49.52.30.87:12375"
#tlscert = "./remotesensing/ssl/gpu_docker/cert.pem"
#tlskey = "./remotesensing/ssl/gpu_docker/key.pem"
#tlscacert = "./remotesensing/ssl/gpu_docker/ca.pem"
host = "tcp://49.52.30.133:12375"
tlscert = "./remotesensing/ssl/yx2022-4090-docker-key/cert.pem"
tlskey = "./remotesensing/ssl/yx2022-4090-docker-key/key.pem"
tlscacert = "./remotesensing/ssl/yx2022-4090-docker-key/ca.pem"
docker_gpu = DockerClient(host=host,
                      tls=True,
                      tlsverify=True,
                      tlscacert=tlscacert,
                      tlscert=tlscert,
                      tlskey=tlskey)


# 连接postgres
postgres_con = CreateConnection(
    database_name=postgres_db,
    database_username=postgres_user,
    database_password=postgres_password,
    database_host=postgres_host,
    database_post=postgres_port
)
DATABASE_URL = f"postgresql://{postgres_user}:{postgres_password}@{postgres_host}:{postgres_port}/{postgres_db}"
postgres_uav_con = CreateConnection(
    database_name=postgres_uav_db,
    database_username=postgres_uav_user,
    database_password=postgres_uav_password,
    database_host=postgres_uav_host,
    database_post=postgres_uav_port
)
# 连接minio
minio_con = minio.S3(
    access_key=minio_access_key,
    secret_key=minio_secret_key,
    endpoint_url=minio_endpoint_url
)
# 连接redis
pool_sta = redis.ConnectionPool(host=redis_host, port=redis_port, password=redis_password, db=redis_db_sta)
redis_con_sta = redis.Redis(connection_pool=pool_sta)
pool_que = redis.ConnectionPool(host=redis_host, port=redis_port, password=redis_password, db=redis_db_que)
redis_con_que = redis.Redis(connection_pool=pool_que)


# Keycloak配置
keycloak_config = settings.KEYCLOAK_CONFIG
keycloak_openid = KeycloakOpenID(
    server_url=keycloak_config['SERVER_URL'],
    client_id=keycloak_config['CLIENT_ID'],
    realm_name=keycloak_config['REALM_NAME'],
    client_secret_key=keycloak_config['CLIENT_SECRET_KEY']
)

# 验证token，如果有效的话在django中创建user并登录
def verify_token(request):
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    try:
        # 验证Token
        token_info = keycloak_openid.introspect(token)
        if token_info['active']:
            try:
                userinfo = keycloak_openid.userinfo(token)
                User = get_user_model()
                # 查询或创建一个对应的用户
                user, created = User.objects.get_or_create(username=userinfo['preferred_username'], defaults={'email': userinfo['email']})
                # 将用户登录
                login(request, user)
                return JsonResponse({'message': 'User logged in'})
            except KeycloakGetError as e:
                return JsonResponse({'message': str(e)}, status=401)
        else:
            return JsonResponse({'message': 'Token is invalid'}, status=401)
    except KeycloakError as e:
        return JsonResponse({'message': str(e)}, status=401)


# 分页
class Pagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    page_query_param = "page"
    max_page_size = 100
  
    def paginate_queryset(self, queryset, request, view=None):
        """
        Paginate a queryset if required, either returning a
        page object, or `None` if pagination is not configured for this view.
        """
        if 'pagesize' in request.data:
            page_size = request.data['pagesize']
        else:
            page_size = self.get_page_size(request)
        if not page_size:
            return None

        paginator = self.django_paginator_class(queryset, page_size)
        if 'page' in request.data:
            page_number = request.data['page']
        else:
            page_number = 1
        if page_number in self.last_page_strings:
            page_number = paginator.num_pages

        try:
            self.page = paginator.page(page_number)
        except InvalidPage as exc:
            msg = self.invalid_page_message.format(
                page_number=page_number, message=str(exc)
            )
            raise NotFound(msg)

        if paginator.num_pages > 1 and self.template is not None:
            # The browsable API should display pagination controls.
            self.display_page_controls = True

        self.request = request
        return list(self.page)
        
    def get_pagenum(self, queryset, request):
        if 'pagesize' in request.data:
            page_size = request.data['pagesize']
        else:
            page_size = self.get_page_size(request)
        try: 
            pagenum = math.ceil(queryset.count() / page_size)
            return pagenum
        except (AttributeError, TypeError):
            pagenum = math.ceil(len(queryset) / page_size)
            return pagenum
 
# 注册登录登出注销
class ApiUser(viewsets.ViewSet):
    
    # 用户登录
    @action(methods=['post'], detail=False)
    def login(self, request): 
        # 重复登录
        if request.user.is_authenticated:
            result = {
                "code": 200,
                "msg": "用户已登录",
                "body": ""
            }
            return Response(result)
        else:
            # 验证码验证
            try:
                captcha_key = request.session.get('captcha_key')
                captcha_obj = CaptchaStore.objects.get(hashkey=captcha_key)
            except:
                sessionid = request.COOKIES.get('sessionid')
                result = {
                        "code": 200,
                        "msg": "请刷新验证码",
                        "body": {"sessionid": sessionid}
                    }
                return Response(result)
            captcha_value = request.data.get('captcha_value')
            username = request.data.get('username')
            password = request.data.get('password')
            current_time = datetime.now().replace(tzinfo=None)
            expiration = captcha_obj.expiration
            if current_time > expiration + timedelta(seconds=60):
                result = {
                        "code": 200,
                        "msg": "验证码超时",
                        "body": ""
                    }
                return Response(result)
            captcha_jud = CaptchaStore.objects.filter(challenge=captcha_value, hashkey=captcha_key)
            if captcha_jud:
                user_obj = auth.authenticate(username=username, password=password)
                # 登录
                if user_obj is not None and user_obj.is_active:
                    last_login = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    User.objects.filter(username=username).update(last_login=last_login)
                    login(request, user_obj)
                    sessionid = request.COOKIES.get('sessionid')
                    result = {
                        "code": 200,
                        "msg": "登录成功",
                        "body": {"sessionid": sessionid, "username": username, "last_login": user_obj.last_login}
                    }
                    return Response(result)
                # 登录失败
                else:
                    result = {
                        "code": 200,
                        "msg": "用户名或密码错误",
                        "body": ""
                    }
                    return Response(result)
            else:
                result = {
                        "code": 200,
                        "msg": "验证码错误",
                        "body": ""
                } 
                return Response(result)
                
    # 用户登出
    @action(methods=['post'], detail=False)
    def logout(self, request):
        if not request.user.is_authenticated:
            result = {
                "code": 200,
                "msg": "用户未登录",
                "body": ""
            }
            return Response(result)
        else:
            logout(request)
            result = {
                "code": 200,
                "msg": "用户已退出",
                "body": ""
            }
            return Response(result)
    
    # 用户注销
    # @action(methods=['post'], detail=False)
    # def logoff(self, request):

    
    # 用户注册
    @action(methods=['post'], detail=False)
    def register(self, request):
        
        # 密码规范判断
        def password_re(password):
            lowerRegex = re.compile('[a-z]')
            upperRegex = re.compile('[A-Z]')
            digitRegex = re.compile('[0-9]')
            wrongRegex = re.compile('[^a-zA-Z0-9]')
            if len(password) < 8:
                msg = '密码小于8位'
            elif wrongRegex.search(password) != None:
                msg = '密码包含无效字符'
            elif lowerRegex.search(password) == None:
                msg = '密码未包含小写字母'
            elif upperRegex.search(password) == None:
                msg = '密码未包含大写字母'
            elif digitRegex.search(password) == None:
                msg = '密码未包含数字'
            else:
                msg = 'password_true'
            return msg

        username = request.data['username']
        password = request.data['password']
        password_confim = request.data['password_confim']
        email = request.data['email']
        email_code = request.data['email_code']
        if User.objects.filter(username=username).exists():
            result = {
                "code": 200,
                "msg": "用户名已存在",
                "body": ""
            }
            return Response(result)
        if password != password_confim:
            result = {
                "code": 200,
                "msg": "两次密码不一致",
                "body": ""
            }
            return Response(result)
        password_msg = password_re(password)
        if password_msg != 'password_true':
            result = {
                "code": 200,
                "msg": "{}".format(password_msg),
                "body": ""
            }
            return Response(result)
        try:
            emailObject = validate_email(email)
        except EmailNotValidError as e:
            result = {
                "code": 200,
                "msg": "邮箱格式错误",
                "body": ""
            }
            return Response(result)
        if User.objects.filter(email=email, is_active=True).exists():
            result = {
                "code": 200,
                "msg": "邮箱已注册",
                "body": ""
            }
            return Response(result)
        try:
            confirm = ConfirmString.objects.get(email=email)
        except:
            result = {
                "code": 200,
                "msg": "验证码错误",
                "body": ""
            }
            return Response(result)
        current_time = datetime.now().replace(tzinfo=None)
        date_joined = confirm.date_joined
        if current_time > date_joined + timedelta(minutes=10):
            result = {
                "code": 200,
                "msg": "验证码已过期",
                "body": ""
            }
            return Response(result)
        if email_code != confirm.code:
            result = {
                "code": 200,
                "msg": "验证码错误",
                "body": ""
            }
            return Response(result)
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        if User.objects.filter(email=email).exists():
            user = User.objects.get(email=email)
            user.set_password(password)
            User.objects.filter(email=email).update(username=username, last_login=current_time, is_active=True)
        else:
            User.objects.create_user(username=username, password=password, last_login=current_time,email=email)
        result = {
            "code": 200,
            "msg": "注册成功",
            "body": ""
        }
        return Response(result)


# 邮箱验证
class EmailConfirmView(View):
    def post(self, request):
        
        def send_email(email, code):
            subject, from_email, to = '【欢迎注册面向智慧城市的遥感大数据智能解译平台】', email_host_user, email
            text_content = '''验证码{}用于邮箱身份验证，有效期10分钟，请勿泄露和转发。如非本人操作，请忽略此邮件。'''.format(code)
            html_content = '''
                        <p>尊敬的用户：</p>
                        <p>验证码<u>{}</u>用于邮箱身份验证，有效期10分钟，请勿泄露和转发。如非本人操作，请忽略此邮件。</p>
                        '''.format(code)
            msg = EmailMultiAlternatives(subject, text_content, from_email, [to])
            msg.attach_alternative(html_content, "text/html")
            msg.send()
            data = json.loads(request.body)
            email = data.get('email')
        data = json.loads(request.body)
        email = data.get('email')
        try:
            emailObject = validate_email(email)
            email_jud = User.objects.filter(email=email, is_active=True).exists()
            if email_jud:
                result = {
                    "code": 200,
                    "msg": "邮箱已注册",
                    "body": ""
                }
                return JsonResponse(result)
            else:
                code = "".join(random.sample([x for x in string.ascii_letters + string.digits],6))
                current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                if ConfirmString.objects.filter(email=email).exists():
                    ConfirmString.objects.filter(email=email).update(code=code, date_joined=current_time)
                else:
                    ConfirmString.objects.create(email=email, code=code, date_joined=current_time)
                send_email(email, code)
                result = {
                    "code": 200,
                    "msg": "验证码已发送",
                    "body": ""
                }
                return JsonResponse(result)
        except EmailNotValidError as e:
            result = {
                "code": 200,
                "msg": "邮箱格式错误",
                "body": ""
            }
            return JsonResponse(result)
        
        
# 图形验证码 
class CaptchaAPIView(APIView):
    
    @method_decorator(never_cache)
    def get(self, request):
        csrf_token = get_token(request)
        captcha_key = CaptchaStore.generate_key()
        image = captcha_image(request, captcha_key)
        #将图片转换为base64
        image_base = 'data:image/png;base64,%s' % base64.b64encode(image.content).decode('utf-8')
        request.session['captcha_key'] = captcha_key
        sessionid = request.COOKIES.get('sessionid')
        json_data = json.dumps({"image_base": image_base ,"sessionid": sessionid})
        # 批量删除过期验证码
        CaptchaStore.remove_expired()
        response = HttpResponse(json_data, content_type="application/json")
        response.set_cookie('csrftoken', csrf_token)
        #patch_response_headers(response)
        return response
        

# 检索信息
class SelectResViewSet(viewsets.ModelViewSet):
    serializer_class = TbSelectSerializer

    def create(self, request, *args, **kwargs):
        
        def GetIndex(lst=None, item=''):
            return [index for (index, value) in enumerate(lst) if value == item]
        
        queryset = TbSelect.objects.all()
        data = request.data
        # 执行查询
        image_cloud_percent_min = data.get('image_cloud_percent_min', None)
        image_cloud_percent_max = data.get('image_cloud_percent_max', None)
        image_date_start = data.get('image_date_start', None)
        image_date_end = data.get('image_date_end', None)
        image_satellite_sensor = data.get('image_satellite_sensor', None)
        geometry = data.get('geometry', None)
        county = data.get('county', None)
        if geometry == '':
            geometry = None
        if county == '':
            county = None
        print('image_satellite_sensor:', image_satellite_sensor)
        if image_satellite_sensor is not None:
            image_satellite_sensor = image_satellite_sensor.split(',')
            satellite = []
            sensor = []
            sensor_list = []
            for satellite_sensor in image_satellite_sensor:
                satellite_sensor = satellite_sensor.split('-')
                satellite.append(satellite_sensor[0])
                sensor.append(satellite_sensor[1])
            sensor_ndarry = np.array(sensor)
            satellite_list = list(set(satellite))
            satellite_list.sort(key=satellite.index)
            print('sensor_ndarry:', sensor_ndarry)
            print('satellite_list:', satellite_list)
            for element in satellite_list:
                index = GetIndex(satellite, element)
                sensor = sensor_ndarry[index]
                sensor_list.append(sensor)
            querysets_satellite = []
            print('sensor_list: ', sensor_list)
            for i in range(len(satellite_list)):
                queryset_satellite = TbSelect.objects.filter(image_satellite=satellite_list[i])
                querysets_sensor = []
                for sensor in sensor_list[i]:
                    print('sensor: ', sensor)
                    queryset_sensor = queryset_satellite.filter(image_sensor=sensor)
                    querysets_sensor.append(queryset_sensor)
                combined_queryset_sensor = querysets_sensor[0]
                if len(querysets_sensor) > 1:
                    for queryset in querysets_sensor[1:]:
                        combined_queryset_sensor |= queryset
                querysets_satellite.append(combined_queryset_sensor)
            combined_queryset_satellite = querysets_satellite[0]
            if len(querysets_satellite) > 1:
                for queryset in querysets_satellite[1:]:
                    combined_queryset_satellite |= queryset
        else:
            combined_queryset_satellite = queryset
        if image_date_start is not None:
            image_date_start = image_date_start.split('-')
            combined_queryset_satellite = combined_queryset_satellite.filter(image_date__gte=datetime(int(image_date_start[0]), int(image_date_start[1]), int(image_date_start[2]), 0, 0, 0))
        if image_date_end is not None:
            image_date_end = image_date_end.split('-')
            combined_queryset_satellite = combined_queryset_satellite.filter(image_date__lte=datetime(int(image_date_end[0]), int(image_date_end[1]), int(image_date_end[2]), 0, 0, 0))
        if image_cloud_percent_min is not None:
            combined_queryset_satellite = combined_queryset_satellite.filter(image_cloud_percent__gte=image_cloud_percent_min)
        if image_cloud_percent_max is not None:
            combined_queryset_satellite = combined_queryset_satellite.filter(image_cloud_percent__lte=image_cloud_percent_max)
        if geometry is not None:
            polygon = GEOSGeometry(geometry)
            queryset = combined_queryset_satellite.filter(geometry__intersects=polygon)
        elif county is not None:
            county_list = county.split(',')
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM tb_countys WHERE district_name = %s", [county_list[0]])
                row = cursor.fetchone()[4]
                polygon = GEOSGeometry(row)
            if len(county_list) > 1:
                for county_name in county_list[1:]:
                    with connection.cursor() as cursor:
                        cursor.execute("SELECT * FROM tb_countys WHERE district_name = %s", [county_name])
                        row = cursor.fetchone()[4]
                        polygon = polygon.union(GEOSGeometry(row))
            # county = data['county']
            # county_list = county.split(',')
            # with connection.cursor() as cursor:
            #     cursor.execute("SELECT * FROM sh_wgs84 WHERE county = %s", [county_list[0]])
            #     row = cursor.fetchone()[2]
            #     polygon = GEOSGeometry(row)
            # if len(county_list) > 1:
            #     for county_name in county_list[1:]:
            #         with connection.cursor() as cursor:
            #             cursor.execute("SELECT * FROM sh_wgs84 WHERE county = %s", [county_name])
            #             row = cursor.fetchone()[2]
            #             polygon = polygon.union(GEOSGeometry(row))
            queryset = combined_queryset_satellite.filter(geometry__intersects=polygon)
        else:
            queryset = combined_queryset_satellite
        result_page = Pagination().paginate_queryset(queryset, request)
        pagenum = Pagination().get_pagenum(queryset, request)
        serializer = self.get_serializer(result_page, many=True)
        data_dict = {'pagenum': pagenum, 'count': len(queryset), 'results': serializer.data}
        return Response(data_dict)
        

# 核心表信息
class CoreResViewSet(viewsets.ModelViewSet):
    #authentication_classes = [SessionAuthentication]
    #permission_classes = [IsAuthenticated]
    serializer_class = AdminSerializer
    
    def create(self, request, *args, **kwargs):  
        queryset = TbCore.objects.all().order_by('-start_time')
        data = request.data
        result_page = Pagination().paginate_queryset(queryset, request)
        pagenum = Pagination().get_pagenum(queryset, request)
        serializer = self.get_serializer(result_page, many=True)
        data_dict = {'pagenum': pagenum, 'count': len(queryset), 'results': serializer.data}
        return Response(data_dict)


# 日志信息
class TbLogResViewSet(viewsets.ModelViewSet):
    #authentication_classes = [SessionAuthentication]
    #permission_classes = [IsAuthenticated]
    serializer_class = TbLogSerializer
    
    def create(self, request, *args, **kwargs):  
        queryset = TbLog.objects.order_by('-start_time')
        data = request.data
        result_page = Pagination().paginate_queryset(queryset, request)
        pagenum = Pagination().get_pagenum(queryset, request)
        serializer = self.get_serializer(result_page, many=True)
        data_dict = {'pagenum': pagenum, 'count': len(queryset), 'results': serializer.data}
        return Response(data_dict)


# 计算日志信息
class TbCalLogResViewSet(viewsets.ModelViewSet):
    #authentication_classes = [SessionAuthentication]
    #permission_classes = [IsAuthenticated]
    serializer_class = TbCalLogSerializer
    
    def create(self, request, *args, **kwargs):
        data = request.data
        privilege_user = request.user_info.get('preferred_username')
        queryset = TbLog.objects.exclude(operation_name='insert').filter(operation_user=privilege_user).order_by(
            '-start_time')
        result_page = Pagination().paginate_queryset(queryset, request)
        pagenum = Pagination().get_pagenum(queryset, request)
        serializer = self.get_serializer(result_page, many=True)
        data_dict = {'pagenum': pagenum, 'count': len(queryset), 'results': serializer.data}
        return Response(data_dict)


# 添加订单
class AddOrderPrivilegeView(View):
    #authentication_classes = [SessionAuthentication]
    #permission_classes = [IsAuthenticated]
    
    def post(self, request):
        data = json.loads(request.body)
        privilege_user = request.user_info.get('preferred_username')
        # privilege_user = 'admin'
        image_id = data.get('image_id')
        for i in range(len(image_id)):
            postgres_con.execute(
                """INSERT INTO {}.tb_order_privilege (image_id, privilege_user) VALUES ('{}', '{}') ON CONFLICT (image_id, privilege_user) DO NOTHING""".format(postgres_db, image_id[i], privilege_user)
            )
        return HttpResponse('success')


# 订单信息
class OrderPrivilegeViewSet(viewsets.ModelViewSet):  
    #authentication_classes = [SessionAuthentication]
    #permission_classes = [IsAuthenticated]
    serializer_class = TbOrderPrivilegeSerializer
    
    @method_decorator(never_cache)
    def list(self, request, *args, **kwargs):
        privilege_user = request.user_info.get('preferred_username')
        # privilege_user = 'admin'
        queryset = TbOrderPrivilege.objects.filter(privilege_user=privilege_user)
        result_page = Pagination().paginate_queryset(queryset, request)
        pagenum = Pagination().get_pagenum(queryset, request)
        serializer = self.get_serializer(result_page, many=True)
        data_dict = {'pagenum': pagenum, 'count': len(queryset), 'results': serializer.data}
        return Response(data_dict)
    
    @method_decorator(never_cache) 
    def create(self, request, *args, **kwargs):
        # privilege_user = 'admin'
        privilege_user = request.user_info.get('preferred_username')
        queryset = TbOrderPrivilege.objects.filter(privilege_user=privilege_user)
        data = request.data
        result_page = Pagination().paginate_queryset(queryset, request)
        pagenum = Pagination().get_pagenum(queryset, request)
        serializer = self.get_serializer(result_page, many=True)
        data_dict = {'pagenum': pagenum, 'count': len(queryset), 'results': serializer.data}
        return Response(data_dict)
        
    @action(detail=False, methods=['post'], url_path='delete')
    def delete(self, request):
        product_id = request.data.get('product_id')
        privilege_user = request.user_info.get('preferred_username')

        if not product_id:
            return Response({"detail": "image_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # 根据 id 和 privilege_user 删除对应的记录
            privilege_record = TbOrderPrivilege.objects.get(image_id=product_id, privilege_user=privilege_user)
            privilege_record.delete()
            return Response({"detail": "success"}, status=status.HTTP_200_OK)
        except TbOrderPrivilege.DoesNotExist:
            return Response({"detail": "Record not found."}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
            
#  下载处理后的数据
class ProcessedDataDownloadView(APIView):
    def post(self, request):
        product_id = request.data.get('product_id')
        try:
            product_info = TbCore.objects.get(image_id=product_id)
            serializer = ProcessedDataDownloadSerializer(product_info)
            privilege_user = request.user_info.get('preferred_username')
            start_time = datetime.now()
            url = serializer.data['image_url']
            file_name = url.split('/')[-1]

            # 记录下载日志
            TbLog.objects.create(
                image_id=product_id,
                operation_user=privilege_user,
                operation_name='download',
                start_time=start_time,
                end_time=datetime.now(),
                feedback='Success!',
            )
            return Response(serializer.data)
        except TbCore.DoesNotExist:
            return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)


# 统计信息
class StatisticsViewSet(viewsets.ModelViewSet):
    #authentication_classes = [SessionAuthentication]
    #permission_classes = [IsAuthenticated]
    serializer_class = TbSelectSerializer
    
    def list(self, request):
        queryset = TbSelect.objects.values('image_satellite').annotate(num_of_satellites=Count('image_satellite'))
        name_of_satellite = [] 
        for item in queryset:
            sat = item['image_satellite']
            if sat.startswith('ZY3'):
                sat = sat[:3] + '-0' + sat[-1]
            elif sat.startswith('ZY0'):
                sat = sat[:2] + '1-' + sat[2:]
            name_of_satellite.append(sat)
        num_of_satellite = [item['num_of_satellites'] for item in queryset]
        para_dict = {}
        for i in range(len(name_of_satellite)):
            sat = name_of_satellite[i]
            queryset1 = TbPara.objects.filter(sat=sat)
            serializer = TbParaSerializer(queryset1, many=True)
            # 临时修改
            if len(serializer.data) > 1:
                sen_chi = '、'.join([i['sen_chi'] for i in serializer.data])
                res_chi = '、'.join([i['res_chi'] for i in serializer.data])
                sat_chi = serializer.data[0]['sat_chi']
                intro_data = {'sat_chi': sat_chi, 'sen_chi': sen_chi, 'res_chi': res_chi}
                para_dict[sat] = {'intro': [intro_data]}
            else:
                para_dict[sat] = {'intro': serializer.data}
            para_dict[sat]['num'] = num_of_satellite[i]
        num_of_satellite_dict = {}
        num_of_satellite_dict['categories'] = name_of_satellite
        num_of_satellite_dict['values'] = num_of_satellite
        rsimg_sizes = float(redis_con_sta.get('rsimg_sizes').decode('utf-8'))
        rsimgresult_sizes = float(redis_con_sta.get('rsimgresult_sizes').decode('utf-8'))
        rsimgzip_sizes = float(redis_con_sta.get('rsimgzip_sizes').decode('utf-8'))
        jpg_sizes = float(redis_con_sta.get('jpg_sizes').decode('utf-8'))
        total_size = round(rsimg_sizes + rsimgresult_sizes + rsimgzip_sizes + jpg_sizes, 2)
        queryset2 = TbOrder.objects.all()
        num_of_calculate = queryset2.count()
        queryset3 = TbSelect.objects.annotate(year=TruncYear('image_date')).values('year').annotate(count=Count('image_id_id'))
        queryset3 = sorted(queryset3, key=lambda x: x['year'].year)
        num_of_year_dict = {}
        num_of_year_dict['categories'] = [item['year'].year for item in queryset3]
        num_of_year_dict['values'] = [item['count'] for item in queryset3]
        queryset4 = TbLog.objects.exclude(operation_name='insert').order_by('-start_time')[:10]
        callog_10 = TbCalLogSerializer(queryset4, many=True).data
        queryset5 = TbLog.objects.exclude(operation_name='insert')
        queryset5 = queryset5.values('operation_name').annotate(num_of_operations=Count('operation_name'))
        name_of_operation = [] 
        for item in queryset5:
            operation = item['operation_name']
            name_of_operation.append(operation)
        num_of_operation = [item['num_of_operations'] for item in queryset5]
        num_of_operation_dict = {}
        num_of_operation_dict['categories'] = name_of_operation
        num_of_operation_dict['values'] = num_of_operation
        data_dict = {}
        data_dict['num_of_satellite'] = num_of_satellite_dict
        data_dict['total_size'] = total_size
        data_dict['num_of_calculate'] = num_of_calculate
        data_dict['num_of_year'] = num_of_year_dict
        data_dict['para'] = para_dict
        data_dict['callog_10'] = callog_10
        data_dict['num_of_operation'] = num_of_operation_dict
        return Response(data_dict)


# 工具信息
class ToolViewSet(viewsets.ModelViewSet):
    serializer_class = TbToolSerializer
    
    def list(self, request):
        data_dict = {'model': {}, 'version': {}}
        data_dict1 = {}
        data_dict2 = {}
        for record in TbTool.objects.all():
            if record.type not in data_dict2:
                data_dict1[record.type] = {}
                data_dict2[record.type] = {}
            if record.tool not in data_dict2[record.type]:
                data_dict1[record.type][record.tool] = []
                data_dict2[record.type][record.tool] = {}
            if record.model not in data_dict2[record.type][record.tool]:
                data_dict2[record.type][record.tool][record.model] = []
            if record.model not in data_dict1[record.type][record.tool]:
                data_dict1[record.type][record.tool].append(record.model)
            data_dict2[record.type][record.tool][record.model].append(record.version)
        data_dict['model'] = data_dict1
        data_dict['version'] = data_dict2
        return Response(data_dict)
        

# 进度信息
class ProgressViewSet(viewsets.ModelViewSet):
    #authentication_classes = [SessionAuthentication]
    #permission_classes = [IsAuthenticated]
    serializer_class = TbProgressSerializer
     
    @method_decorator(never_cache)
    def list(self, request, *args, **kwargs):
        privilege_user = request.user_info.get('preferred_username')
        # privilege_user = 'admin'
        queryset = TbProgress.objects.filter(user_name=privilege_user).order_by('-time_create')
        result_page = Pagination().paginate_queryset(queryset, request)
        pagenum = Pagination().get_pagenum(queryset, request)
        serializer = self.get_serializer(result_page, many=True)
        data_dict = {'pagenum': pagenum, 'count': len(queryset), 'results': serializer.data}
        return Response(data_dict)
        
    @method_decorator(never_cache) 
    def create(self, request, *args, **kwargs):
        # privilege_user = 'admin'
        privilege_user = request.user_info.get('preferred_username')
        queryset = TbProgress.objects.filter(user_name=privilege_user).order_by('-time_create')
        data = request.data
        result_page = Pagination().paginate_queryset(queryset, request)
        pagenum = Pagination().get_pagenum(queryset, request)
        serializer = self.get_serializer(result_page, many=True)
        data_dict = {'pagenum': pagenum, 'count': len(queryset), 'results': serializer.data}
        return Response(data_dict)


# 计算层请求
class CalculateView(View):
    #authentication_classes = [SessionAuthentication]
    #permission_classes = [IsAuthenticated]
    
    def post(self, request):
        data = json.loads(request.body)
        print(data)
        model = data.get('model')
        image_id_list = data.get('image_id')
        name_original = data.get('name')        
        version = data.get('version')
        image_time1 = data.get('image_time1', None)
        image_time2 = data.get('image_time2', None)
        user_name = request.user_info.get('preferred_username')
        # user_name = 'admin'
        tool = data.get('tool')
        tool = tool.lower()
        client = docker.DockerClient(base_url=docker_base_url, tls=tls_config)
        for i in range(len(image_id_list)):
            image_id = image_id_list[i]['image_id']
            if len(image_id_list) == 1:
                name = name_original
            else:
                name = name_original + '_' + str(i)
            current_time = datetime.now().strftime('%Y%m%dT%H%M%S')
            file_path_server = '/home/rsi-app/temp/calculate/' + model + '_' + user_name + '_' + current_time + '_' + str(i)
            match tool:
                case 'object_detection_obb':
                    image_id_dst = image_id + model + current_time
                    postgres_uav_con.execute(
                        """INSERT INTO tb_progress (productid, originalid, name, model, version, user_name, progress, state) VALUES ('{}', '{}', '{}', '{}', '{}', '{}', '{}', '{}')""".format(
                            image_id_dst, image_id, name, model, version, user_name, 0, 'waiting')
                    )
                    redis_mess = {'image_id_dst': image_id_dst, 'image_id': image_id, 'user_name': user_name, 'name': name, 'version': version, 'model': model, 'file_path_server': file_path_server, 'tool': tool}
                    print(redis_mess)
                    redis_con_que.xadd('rsi-queue', redis_mess)
                case 'change_detection':
                    image_id_dst = str(uuid.uuid3(uuid.NAMESPACE_DNS, image_id + model + current_time))
                    postgres_con.execute(
                        """INSERT INTO {}.tb_progress (task_id, image_id, name, model, version, user_name, progress, state) VALUES ('{}', '{}', '{}', '{}', '{}', '{}', {}, '{}')""".format(
                            postgres_db, image_id_dst, image_id, name, model, version, user_name, 0, 'waiting')
                    )
                    redis_mess = {'image_id_dst': image_id_dst, 'image_id': image_id, 'user_name': user_name, 'name': name, 'version': version, 'model': model, 'file_path_server': file_path_server, 'tool': tool, 'image_time1': image_time1, 'image_time2': image_time2}
                    print(redis_mess)
                    redis_con_que.xadd('rsi-queue', redis_mess)
                case _:
                    image_id_dst = str(uuid.uuid3(uuid.NAMESPACE_DNS, image_id + model + current_time))
                    postgres_con.execute(
                        """INSERT INTO {}.tb_progress (task_id, image_id, name, model, version, user_name, progress, state) VALUES ('{}', '{}', '{}', '{}', '{}', '{}', {}, '{}')""".format(
                            postgres_db, image_id_dst, image_id, name, model, version, user_name, 0, 'waiting')
                    )
                    redis_mess = {'image_id_dst': image_id_dst, 'image_id': image_id, 'user_name': user_name, 'name': name, 'version': version, 'model': model, 'file_path_server': file_path_server, 'tool': tool}
                    print(redis_mess)
                    redis_con_que.xadd('rsi-queue', redis_mess)
            #os.makedirs(file_path_server)
            #match tool:
            #    case 'orthographic_correction':
            #        #container = client.containers.run(
            #        #    image="compose_{}".format(model),
            #        #    volumes={'/home/rsi-app/{}'.format(model): {'bind': '/code', 'mode': 'rw'},
            #        #             file_path_server: {'bind': '/temp', 'mode': 'rw'}},
            #        #    command="python main.py --image_id {} --user_name {} --name {} --version {} --model {}".format(image_id, user_name, name, version, model),
            #        #    detach=True,
            #        #    auto_remove=False)
            #        cmd = ["python", "main.py", "--image_id", image_id, "--user_name", user_name, "--name", name, "--version", version, "--model", model]
            #        container = docker_gpu.run("compose_{}".format(model),
            #                  volumes=[(file_path_server, "/temp", "rw")],
            #                  command=cmd,
            #                  remove=False,
            #                  #runtime="nvidia",
            #                  #gpus="device=1",
            #                  detach=True,
            #                  # stream=True,
            #                  )
            #    case 'index_calculation':
            #        # container = client.containers.run(
            #        #     image="compose_{}".format(model),
            #        #     volumes={'/home/rsi-app/{}'.format(model): {'bind': '/code', 'mode': 'rw'},
            #        #             '/home/rsi-app/temp': {'bind': '/temp', 'mode': 'rw'}},
            #        #     command="python main.py --image_id {} --user_name {} --name {} --version {} --model {}".format(image_id, user_name, name, version, model),
            #        #     detach=True,
            #        #     auto_remove=False)
            #        cmd = ["python", "main.py", "--image_id", image_id, "--user_name", user_name, "--name", name, "--version", version, "--model", model]
            #        container = docker_gpu.run("compose_{}".format(model),
            #                  volumes=[(file_path_server, "/temp", "rw")],
            #                  command=cmd,
            #                  remove=False,
            #                  #runtime="nvidia",
            #                  #gpus="device=1",
            #                  detach=True,
            #                  # stream=True,
            #                  )
            #        # for output in container:
            #        #     print(output)
            #    case 'building_extraction' | 'field_extraction' | 'water_extraction':
            #        # container = client.containers.run(
            #        #     image="compose_{}_{}".format(tool, model),
            #        #     volumes={'/home/rsi-app/{}_{}'.format(tool, model): {'bind': '/code', 'mode': 'rw'},
            #        #             '/home/rsi-app/temp': {'bind': '/temp', 'mode': 'rw'}},
            #        #     command="python main.py --image_id {} --user_name {} --name {} --version '{}' --model {}".format(image_id, user_name, name, version, model),
            #        #     detach=True,
            #        #     auto_remove=False)
            #        cmd = ["python", "main.py", "--image_id", image_id, "--user_name", user_name, "--name", name, "--version", version, "--model", model]
            #        container = docker_gpu.run("compose_{}".format(tool, model),
            #                  volumes=[(file_path_server, "/temp", "rw")],
            #                  command=cmd,
            #                  remove=False,
            #                  runtime="nvidia",
            #                  gpus=f"device={str(gpus)}",
            #                  detach=True,
            #                  # stream=True,
            #                  )
            #shutil.rmtree(file_path_server)
        return HttpResponse('success')


# 卫星轨道预测卫星列表
class OrbitListViewSet(viewsets.ModelViewSet):
    serializer_class = TbOrbitInfoSerializer
    
    def list(self, request, *args, **kwargs):
        data_dict = {}
        categories = TbOrbitInfo.objects.values('chinese_name').distinct()
        name = [category['chinese_name'] for category in categories]
        data_dict['satellite_list'] = name
        return Response(data_dict)
        #else:
        #    queryset = TbOrbit.objects.filter(name=para).order_by('time_utc')
        #    serializer = self.get_serializer(queryset, many=True)
        #    return Response(serializer.data)


# 卫星轨道预测
class OrbitViewSet(viewsets.ModelViewSet):
    serializer_class = TbOrbitSerializer
    queryset = TbOrbit.objects.all()
    
    def create(self, request, *args, **kwargs):  
        data = request.data
        if 'satellite' in data:
            satellite_list = data['satellite']
        else:
            satellite_list = list(TbOrbitInfo.objects.values_list('chinese_name', flat=True))
        time_start = data['time_start']
        time_end = data['time_end']
        time_start = datetime.fromisoformat(time_start.replace('Z', '+00:00'))
        time_end = datetime.fromisoformat(time_end.replace('Z', '+00:00'))
        if 'geometry' in data:
            geometry = data['geometry']
            polygon = GEOSGeometry(geometry)
            sel_geo = True
        elif 'county' in data:
            county = data['county']
            county_list = county.split(',')
            with connection.cursor() as cursor:
                cursor.execute("SELECT * FROM tb_countys WHERE district_name = %s", [county_list[0]])
                row = cursor.fetchone()[4]
                polygon = GEOSGeometry(row)
            if len(county_list) > 1:
                for county_name in county_list[1:]:
                    with connection.cursor() as cursor:
                        cursor.execute("SELECT * FROM tb_countys WHERE district_name = %s", [county_name])
                        row = cursor.fetchone()[4]
                        polygon = polygon.union(GEOSGeometry(row))
            sel_geo = True
        else:
            sel_geo = False
        data_dict = {}
        for satellite in satellite_list:
            data_sat = {}
            queryset_satellite = TbOrbitInfo.objects.filter(chinese_name=satellite)
            satellite = queryset_satellite[0].name
            queryset = TbOrbit.objects.all()
            if sel_geo is False:
                queryset_orbit =queryset.filter(name=satellite)
                queryset_orbit = queryset_orbit.filter(time_utc__gte=datetime(time_start.year, time_start.month, time_start.day, time_start.hour, 0, 0), time_utc__lte=datetime(time_end.year, time_end.month, time_end.day, time_end.hour, 59, 59))
                queryset_orbit = queryset_orbit
                serializer_orbit = self.get_serializer(queryset_orbit, many=True)
                data_sat['orbit'] = serializer_orbit.data
            if sel_geo is True:
                wgs84 = pyproj.CRS('EPSG:4326')
                web_mercator = pyproj.CRS('EPSG:3857')
                transformer = pyproj.Transformer.from_crs(wgs84, web_mercator)
                features = []
                queryset_orbit =TbOrbit_P.objects.filter(name=satellite)
                queryset_orbit = queryset_orbit.filter(geometry__intersects=polygon)
                distinct_dates = queryset_orbit.annotate(date=Cast('time_local', DateField())).values_list('date', flat=True)
                distinct_dates = sorted(set(distinct_dates))
                for day in distinct_dates:
                    queryset_orbit_day = queryset_orbit.filter(time_local__gte=datetime.combine(day, time(hour=8, minute=0, second=0)), time_local__lte=datetime.combine(day, time(hour=16, minute=0, second=0)))
                    if queryset_orbit_day.exists():
                        geo_json = json.loads(serialize('geojson', queryset_orbit_day, geometry_field='geometry'))
                        geo_union = [shape(feature['geometry']) for feature in geo_json['features']]
                        geo_union = GEOSGeometry(MultiPolygon(geo_union).buffer(0).wkt)
                        geo_intersection = polygon.intersection(geo_union)
                        # multipolygon_list = json.loads(geo_intersection.json)['coordinates'][0]
                        multipolygon_list = json.loads(geo_union.json)['coordinates'][0]
                        for polygon_list in multipolygon_list:
                            if isinstance(polygon_list[0], float):
                                x, y = transformer.transform(polygon_list[1], polygon_list[0])
                                polygon_list[1] = y
                                polygon_list[0] = x
                            else:
                                for points in polygon_list:
                                    x, y = transformer.transform(points[1], points[0])
                                    points[1] = y
                                    points[0] = x
                        feature = {
                            "type": "Feature",
                            "geometry": multipolygon_list,
                            "properties": {
                                "time_local": day
                            }
                        }
                        features.append(feature)
                data_sat['orbit'] = features
            if queryset_orbit.exists():
                serializer_info = TbOrbitInfoSerializer(queryset_satellite, many=True)
                data_sat['info'] = serializer_info.data[0]
                data_dict[satellite] = data_sat
        return Response(data_dict)
        #return HttpResponse('success')
 
class ModelzooViewSet(viewsets.ModelViewSet):

    def list(self, request, *args, **kwargs):
        data_dict = {}
        queryset_cla = TbModelzoocla.objects.all()
        modelcla = TbModelzoo.objects.values('modelcla').distinct()
        modelcla_dict = {}
        for modelcla_value in modelcla:
            modelcla_value = modelcla_value['modelcla']
            queryset1 = TbModelzoo.objects.filter(modelcla=modelcla_value)
            serializer = TbModelzooSerializer(queryset1, many=True)
            modelcla_dict[modelcla_value] = serializer.data
        serializer_cla = TbModelzooclaSerializer(queryset_cla, many=True)
        data_dict['modelzoocla'] = serializer_cla.data
        data_dict['modelzoo'] = modelcla_dict
        return Response(data_dict)
         

class BaseIntroView(View):

    def get(self, request, *args, **kwargs):
        para = self.kwargs['para']
        response = FileResponse(open(f"remotesensing/media/{para}_intro.md", "rb"))
        response['Content-Type'] = 'application/octet-stream'
        response['Content-Disposition'] = f"attachment;filename={para}_intro.md"
        return response
        
        
class RegionView(View):
    serializer_class = TbCountysSerializer

    def get(self, request, *args, **kwargs):
        para = self.kwargs['para']
        queryset = TbCountys.objects.filter(province_name=para)
        county_list = list(queryset.values_list('district_name', flat=True))
        data_dict = {}
        data_dict['data'] = county_list
        return JsonResponse(data_dict)
        


class UploadView(View):
    def post(self, request):
        file = request.FILES['file']
        current_time = datetime.now().strftime('%Y_%m_%dT%H_%M_%S')
        upload_path = '/temp/upload/' + 'admin' + current_time
        os.makedirs(upload_path, exist_ok=True)
        file_name = file.name
        print(file)
        if file_name.endswith(('.tar', '.zip', '.rar')) is True:
            file_name = file_name[:-4]
        if file_name.endswith('.tar.gz') is True:
            file_name = file_name[:-7]
        file_path = os.path.join(upload_path, file_name)
        with open(file_path, 'wb') as destination:
            for chunk in file.chunks():
                destination.write(chunk)
        
        return JsonResponse({'message': 'File uploaded successfully'}, status=200)



#class UploadView(View):
#    def post(self, request):
#        def stream_response():
#            files = request.FILES.getlist('files')
#            current_time = datetime.now().strftime('%Y_%m_%dT%H_%M_%S')
#            upload_path = '/temp/upload/' + 'admin' + current_time
#            os.makedirs(upload_path, exist_ok=True)
#            client_judge = False
#            for file in files:
#                file_name = file.name
#                start_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
#                if file_name.endswith(('.tar', '.zip', '.rar')) is True:
#                    file_name = file_name[:-4]
#                if file_name.endswith('.tar.gz') is True:
#                    file_name = file_name[:-7]
#                results = postgres_con.execute(
#                    """select 1 from tb_core where source_image_name = '{}' LIMIT 1;""".format(file_name)
#                ).first()
#                if results is None:
#                    file_path = os.path.join(upload_path, file_name)
#                    yield 'Upload zip file to server: {}\n'.format(file_name)
#                    with open(file_path, 'wb') as destination:
#                        for chunk in file.chunks():
#                            destination.write(chunk)
#                    client_judge = True
#                    yield 'Upload zip file to server success!\n'     
#                else:
#                    yield 'Data already exists! Skip: {}\n'.format(file_name) 
#                    log_column = ['image_id', 'image_id_original', 'image_name', 'operation_name', 'start_time', 'end_time','operation_user', 'feedback']
#                    image_id = str(uuid.uuid3(uuid.NAMESPACE_DNS, file_name))
#                    end_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
#                    log_data = [image_id, None, file_name, 'insert', start_time, end_time, 'admin', 'Data already exists! Skip']
#                    log_data = [log_data]
#                    dataframe = pd.DataFrame(data=log_data, columns=log_column)
#                    dataframe.to_sql('tb_log', postgres_con, if_exists='append', index=False)
#            if client_judge is True:
#                client = docker.DockerClient(base_url=docker_base_url)
#                container = client.containers.run(
#                    "compose_insert",
#                    volumes={'/home/rsi-app/insert': {'bind': '/code', 'mode': 'rw'},
#                        '/home/rsi-app/temp': {'bind': '/temp', 'mode': 'rw'}},
#                    command="python main.py --path {}".format(upload_path),
#                    detach=True,
#                    auto_remove=True)
#                for line in container.logs(stream=True):
#                    yield line.decode('utf-8')
#            else:
#                shutil.rmtree(upload_path)
#        return StreamingHttpResponse(stream_response(), content_type='text/plain')


# 文件分块post上传
class ChunkedUploadBaseView(GenericAPIView):
    """
    Base view for the rest of chunked upload views.
    """

    # Has to be a ChunkedUpload subclass
    model = ChunkedUpload
    user_field_name = 'user'  # the field name that point towards the AUTH_USER in ChunkedUpload class or its subclasses
    serializer_class = ChunkedUploadSerializer

    @property
    def response_serializer_class(self):
        return self.serializer_class

    def get_queryset(self):
        """
        Get (and filter) ChunkedUpload queryset.
        By default, user can only continue uploading his/her own uploads.
        """
        if _settings.USER_RESTRICTED and hasattr(self.model, self.user_field_name):
            if hasattr(self.request, 'user') and self.request.user.is_authenticated:
                queryset = self.model.objects.filter(**{self.user_field_name: self.request.user})
            else:
                queryset = self.model.objects.none()
        else:
            queryset = self.model.objects.all()

        return queryset

    def _post(self, request, pk=None, *args, **kwargs):
        raise NotImplementedError

    def _put(self, request, pk=None, *args, **kwargs):
        raise NotImplementedError

    def _get(self, request, pk=None, *args, **kwargs):
        raise NotImplementedError

    def put(self, request, pk=None, *args, **kwargs):
        """
        Handle PUT requests.
        """
        try:
            return self._put(request, pk=pk, *args, **kwargs)
        except ChunkedUploadError as error:
            return Response(error.data, status=error.status_code)

    def post(self, request, pk=None, *args, **kwargs):
        """
        Handle POST requests.
        """
        try:
            return self._post(request, pk=pk, *args, **kwargs)
        except ChunkedUploadError as error:
            return Response(error.data, status=error.status_code)

    def get(self, request, pk=None, *args, **kwargs):
        """
        Handle GET requests.
        """
        try:
            return self._get(request, pk=pk, *args, **kwargs)
        except ChunkedUploadError as error:
            return Response(error.data, status=error.status_code)


class ChunkedUploadView(ListModelMixin, RetrieveModelMixin,
                        ChunkedUploadBaseView):
    """
    Uploads large files in multiple chunks. Also, has the ability to resume
    if the upload is interrupted. PUT without upload ID to create an upload
    and POST to complete the upload. POST with a complete file to upload a
    whole file in one go. Method `on_completion` is a placeholder to
    define what to do when upload is complete.
    """

    # I wouldn't recommend turning off the checksum check,
    # unless it is signifcantly impacting performance.
    # Proceed at your own risk.
    do_checksum_check = True

    field_name = 'file'
    content_range_pattern = re.compile(
        r'^bytes (?P<start>\d+)-(?P<end>\d+)/(?P<total>\d+)$'
    )
    max_bytes = _settings.MAX_BYTES  # Max amount of data that can be uploaded

    def on_completion(self, chunked_upload, request) -> Response:
        """
        Validation or operations to run when upload is complete.
        Returns an HTTP response.
        """
        return Response(
            self.response_serializer_class(
                chunked_upload,
                context={'request': request}
            ).data,
            status=status.HTTP_200_OK,
        )

    def get_max_bytes(self, request):
        """
        Used to limit the max amount of data that can be uploaded. `None` means
        no limit.
        You can override this to have a custom `max_bytes`, e.g. based on
        logged user.
        """

        return self.max_bytes

    def is_valid_chunked_upload(self, chunked_upload):
        """
        Check if chunked upload has already expired or is already complete.
        """
        if chunked_upload.expired:
            raise ChunkedUploadError(status=status.HTTP_410_GONE,
                                     detail='Upload has expired')
        error_msg = 'Upload has already been marked as "%s"'
        if chunked_upload.status == chunked_upload.COMPLETE:
            raise ChunkedUploadError(status=status.HTTP_400_BAD_REQUEST,
                                     detail=error_msg % 'complete')

    def _put_chunk(self, request, pk=None, whole=False, *args, **kwargs):
        try:
            chunk = request.data[self.field_name]
        except KeyError:
            raise ChunkedUploadError(status=status.HTTP_400_BAD_REQUEST,
                                     detail='No chunk file was submitted')

        if whole:
            start = 0
            total = chunk.size
            end = total - 1
        else:
            content_range = request.META.get('HTTP_CONTENT_RANGE', '')
            match = self.content_range_pattern.match(content_range)
            if not match:
                raise ChunkedUploadError(status=status.HTTP_400_BAD_REQUEST,
                                         detail='Error in request headers')

            start = int(match.group('start'))
            end = int(match.group('end'))
            total = int(match.group('total'))

        chunk_size = end - start + 1
        max_bytes = self.get_max_bytes(request)

        if end > total:
            raise ChunkedUploadError(
                status=status.HTTP_400_BAD_REQUEST,
                detail='End of chunk exceeds reported total (%s bytes)' % total
            )

        if max_bytes is not None and total > max_bytes:
            raise ChunkedUploadError(
                status=status.HTTP_400_BAD_REQUEST,
                detail='Size of file exceeds the limit (%s bytes)' % max_bytes
            )

        if chunk.size != chunk_size:
            raise ChunkedUploadError(
                status=status.HTTP_400_BAD_REQUEST,
                detail="File size doesn't match headers: file size is {} but {} reported".format(
                    chunk.size,
                    chunk_size,
                ),
            )

        if pk:
            upload_id = pk
            chunked_upload = get_object_or_404(self.get_queryset(),
                                               pk=upload_id)
            self.is_valid_chunked_upload(chunked_upload)
            if chunked_upload.offset != start:
                raise ChunkedUploadError(
                     status=status.HTTP_400_BAD_REQUEST,
                     detail='Offsets do not match',
                     expected_offset=chunked_upload.offset,
                     provided_offset=start,
                )

            chunked_upload.append_chunk(chunk, chunk_size=chunk_size)
        else:
            kwargs = {'offset': chunk.size}

            if hasattr(self.model, self.user_field_name):
                if hasattr(request, 'user') and request.user.is_authenticated:
                    kwargs[self.user_field_name] = request.user
                elif self.model._meta.get_field(self.user_field_name).null:
                    kwargs[self.user_field_name] = None
                else:
                    raise ChunkedUploadError(
                        status=status.HTTP_400_BAD_REQUEST,
                        detail="Upload requires user authentication but user cannot be determined",
                    )

            chunked_upload = self.serializer_class(data=request.data)
            if not chunked_upload.is_valid():
                raise ChunkedUploadError(status=status.HTTP_400_BAD_REQUEST,
                                         detail=chunked_upload.errors)

            # chunked_upload is currently a serializer;
            # save returns model instance
            chunked_upload.progress = 15
            
            chunked_upload = chunked_upload.save(**kwargs)

        return chunked_upload

    def _put(self, request, pk=None, *args, **kwargs):
        chunked_upload = self._put_chunk(request, pk=pk, *args, **kwargs)
        return Response(
            self.response_serializer_class(chunked_upload,
                                           context={'request': request}).data,
            status=status.HTTP_200_OK
        )

    def checksum_check(self, chunked_upload, checksum):
        """
        Verify if checksum sent by client matches generated checksum.
        """
        if chunked_upload.checksum != checksum:
            raise ChunkedUploadError(status=status.HTTP_400_BAD_REQUEST,
                                     detail='checksum does not match')

    def _post(self, request, pk=None, *args, **kwargs) -> Response:
        chunked_upload = None
        if pk:
            upload_id = pk
        else:
            chunked_upload = self._put_chunk(request, *args,
                                             whole=True, **kwargs)
            upload_id = chunked_upload.id

        checksum = request.data.get(_settings.CHECKSUM_TYPE)

        if self.do_checksum_check and not checksum:
            raise ChunkedUploadError(
                status=status.HTTP_400_BAD_REQUEST,
                detail="Checksum of type '{}' is required".format(_settings.CHECKSUM_TYPE),
            )

        if not chunked_upload:
            chunked_upload = get_object_or_404(self.get_queryset(), pk=upload_id)

        self.is_valid_chunked_upload(chunked_upload)

        if self.do_checksum_check:
            self.checksum_check(chunked_upload, checksum)

        chunked_upload.completed()

        return self.on_completion(chunked_upload, request)

    @method_decorator(cache_page(0))
    def _get(self, request, pk=None, *args, **kwargs):
        if pk:
            return self.retrieve(request, pk=pk, *args, **kwargs)
        else:
            return self.list(request, *args, **kwargs)
            

class IfExistView(View):
    
    @method_decorator(never_cache)
    def get(self, request, *args, **kwargs):
        para = self.kwargs['para']
        if para.endswith(('.tar', '.zip', '.rar')) is True:
            para = para[:-4]
        if para.endswith(('.tar.gz', '.tar.xz')) is True:
            para = para[:-7]
        results = postgres_con.execute(
                """select 1 from tb_core where source_image_name = '{}' LIMIT 1;""".format(para)
            ).first()
        msg = False if results is None else True
        result = {
                    "code": 200,
                    "msg": msg,
                    "body": ""
                }
        return JsonResponse(result)


# upload进度信息
class UploadProgressViewSet(viewsets.ModelViewSet):
    #authentication_classes = [SessionAuthentication]
    #permission_classes = [IsAuthenticated]
    serializer_class = ChunkedUploadSerializer2
     
    @method_decorator(never_cache)
    def list(self, request, *args, **kwargs):
        privilege_user = request.user_info.get('preferred_username')
        queryset = ChunkedUpload.objects.filter(user_name=privilege_user).order_by('-created_at')
        result_page = Pagination().paginate_queryset(queryset, request)
        pagenum = Pagination().get_pagenum(queryset, request)
        serializer = self.get_serializer(result_page, many=True)
        data_dict = {'pagenum': pagenum, 'count': len(queryset), 'results': serializer.data}
        return Response(data_dict)
        
    @method_decorator(never_cache) 
    def create(self, request, *args, **kwargs):
        privilege_user = request.user_info.get('preferred_username')
        queryset = ChunkedUpload.objects.filter(user_name=privilege_user).order_by('-created_at')
        data = request.data
        result_page = Pagination().paginate_queryset(queryset, request)
        pagenum = Pagination().get_pagenum(queryset, request)
        serializer = self.get_serializer(result_page, many=True)
        data_dict = {'pagenum': pagenum, 'count': len(queryset), 'results': serializer.data}
        return Response(data_dict)


# 下载数据    
class ProductDownloadView(APIView):
    def post(self, request):
        image_id = request.data.get('image_id')
        try:
            product_info = TbCore.objects.get(image_id=image_id)
            serializer = ProductDownloadSerializer(product_info)

            privilege_user = request.user_info.get('preferred_username')
            start_time = datetime.now()

            # 记录下载日志
            '''
            max_id = TbLog.objects.all().aggregate(Max('id'))['id__max'] or 0
            TbLog.objects.create(
                id=max_id + 1,
                image_id=image_id,
                operation_user=privilege_user,
                operation_name='download',
                start_time=start_time,
                end_time=datetime.now(),
                feedback='Success!',
            )
            '''
            engine = create_engine(DATABASE_URL)
            log = [
                ['image_id', image_id],
                ['operation_user', privilege_user],
                ['operation_name', 'download'],
                ['start_time', start_time],
                ['end_time', datetime.now()],
                ['feedback', 'Success!']
            ]
            log_column = [i[0] for i in log]
            log_data = [i[1] for i in log]
            dataframe = pd.DataFrame([log_data], columns=log_column)
            try:
                dataframe.to_sql('tb_log', con=engine, if_exists='append', index=False)
                
                print("Dataframe was written to SQL successfully!")
            except Exception as e:
                print("An error occurred:", e)
            
            return Response(serializer.data)
        except TbCore.DoesNotExist:
            return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)
            
            
            
            