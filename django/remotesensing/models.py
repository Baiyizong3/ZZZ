from django.contrib.gis.db import models
from django.db.models import Manager as GeoManager
from geojson import Polygon
from django.contrib.postgres.fields import ArrayField
import uuid
from datetime import datetime,timedelta,timezone
import pytz
from remotesensing import settings as _settings
from django.db import transaction
import os
import time
from django.utils import timezone as _timezone
import hashlib
import shutil
from configparser import ConfigParser
import docker
import ssl
import redis


conf = ConfigParser()
conf.read('/code/remotesensing/config.ini')
docker_base_url = conf.get('docker', 'base_url')
postgres_db = conf.get('postgres', 'POSTGRES_DB')
postgres_user = conf.get('postgres', 'POSTGRES_USER')
postgres_password = conf.get('postgres', 'POSTGRES_PASSWORD')
postgres_host = conf.get('postgres', 'HOST')
postgres_port = conf.get('postgres', 'PORT')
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
# 连接redis
pool_sta = redis.ConnectionPool(host=redis_host, port=redis_port, password=redis_password, db=redis_db_sta)
redis_con_sta = redis.Redis(connection_pool=pool_sta)
pool_que = redis.ConnectionPool(host=redis_host, port=redis_port, password=redis_password, db=redis_db_que)
redis_con_que = redis.Redis(connection_pool=pool_que)


class User(models.Model):
    id = models.AutoField(db_column='id', primary_key=True)
    password = models.CharField(db_column='password', max_length=128, null=False)
    last_login = models.DateTimeField(db_column='last_login')
    authority = models.IntegerField(db_column='authority', null=False, default=2)
    username = models.CharField(db_column='username', max_length=150, unique=True)
    email = models.CharField(db_column='email', max_length=254, unique=True)
    is_active = models.BooleanField(db_column='is_active', null=False, default=True)
    is_superuser = models.BooleanField(db_column='is_superuser', null=False, default=False)
    is_staff = models.BooleanField(db_column='is_staff', null=False, default=False)
    date_joined = models.DateTimeField(db_column='date_joined',default=datetime.now())
    class Meta:
        managed = False
        db_table = 'auth_user'
    def __str__(self):
        return self.username
        
        
class ConfirmString(models.Model):
    email = models.CharField(db_column='email', max_length=254, primary_key=True)
    date_joined = models.DateTimeField(db_column='date_joined')
    code = models.CharField(max_length=256)
    class Meta:
        managed = False
        db_table = 'email_conf'
    def __str__(self):
        return self.email


class TbCore(models.Model):
    image_id = models.UUIDField(primary_key=True, db_column='image_id')
    source_image_name = models.TextField(db_column='source_image_name')
    operation_image_name = ArrayField(models.CharField(max_length=200), db_column='operation_image_name', blank=True, null=True)
    operation_list = ArrayField(models.CharField(max_length=200), db_column='operation_list', blank=True, null=True)
    start_time = models.DateTimeField(db_column='start_time')
    end_time = models.DateTimeField(db_column='end_time')
    operation_user = models.TextField(db_column='operation_user')
    geometry = models.PolygonField(srid=4326, db_column='geometry')
    image_url = models.TextField(db_column='image_url')
    jpg_url = models.TextField(db_column='jpg_url')
    webp_url = models.TextField(db_column='webp_url')
    objects = GeoManager()
    
    class Meta:
        managed = False
        db_table = 'tb_core'
    
    @property
    def image_coordinates(self):
        image_geo = [
            [self.geometry[0][0][0], self.geometry[0][0][1]], [self.geometry[0][1][0], self.geometry[0][1][1]],
            [self.geometry[0][2][0], self.geometry[0][2][1]], [self.geometry[0][3][0], self.geometry[0][3][1]],
            [self.geometry[0][4][0], self.geometry[0][4][1]]]
        image_coordinates = Polygon([image_geo])
        return image_coordinates

    def image_extent(self):
        image_geo = [[
                [self.geometry[0][0][0], self.geometry[0][0][1]], [self.geometry[0][1][0], self.geometry[0][1][1]],
                [self.geometry[0][2][0], self.geometry[0][2][1]], [self.geometry[0][3][0], self.geometry[0][3][1]],
                [self.geometry[0][4][0], self.geometry[0][4][1]]]]
        image_extent = []
        for image in image_geo:
            min_x = min([i[0] for i in image])
            min_y = min([i[1] for i in image])
            max_x = max([i[0] for i in image])
            max_y = max([i[1] for i in image])
            image_extent.append([min_x, min_y, max_x, max_y])
        return image_extent

    def __str__(self):
        return str(self.image_id)
    

class TbSelect(models.Model):
    image_id = models.OneToOneField(TbCore, on_delete=models.CASCADE, primary_key=True, db_column='image_id')
    image_satellite = models.TextField(db_column='image_satellite')
    image_sensor = models.TextField(db_column='image_sensor')
    image_cloud_percent = models.FloatField(db_column='image_cloud_percent')
    image_date = models.DateTimeField(db_column='image_date')
    geometry = models.PolygonField(srid=4326, db_column='geometry')
    objects = GeoManager()

    class Meta:
        managed = False
        db_table = 'tb_select'
        unique_together = (('image_id', 'image_satellite', 'image_sensor'),)

    @property
    def image_coordinates(self):
        image_geo = [
            [self.geometry[0][0][0], self.geometry[0][0][1]], [self.geometry[0][1][0], self.geometry[0][1][1]],
            [self.geometry[0][2][0], self.geometry[0][2][1]], [self.geometry[0][3][0], self.geometry[0][3][1]],
            [self.geometry[0][4][0], self.geometry[0][4][1]]]
        image_coordinates = Polygon([image_geo])
        return image_coordinates

    def image_extent(self):
        image_geo = [[
                [self.geometry[0][0][0], self.geometry[0][0][1]], [self.geometry[0][1][0], self.geometry[0][1][1]],
                [self.geometry[0][2][0], self.geometry[0][2][1]], [self.geometry[0][3][0], self.geometry[0][3][1]],
                [self.geometry[0][4][0], self.geometry[0][4][1]]]]
        image_extent = []
        for image in image_geo:
            min_x = min([i[0] for i in image])
            min_y = min([i[1] for i in image])
            max_x = max([i[0] for i in image])
            max_y = max([i[1] for i in image])
            image_extent.append([min_x, min_y, max_x, max_y])
        return image_extent

    def __str__(self):
        return self.image_id


class TbCalculate(models.Model):
    image_id = models.OneToOneField(TbCore, on_delete=models.CASCADE, primary_key=True, db_column='image_id')
    image_satellite = models.TextField(db_column='image_satellite')
    image_sensor = models.TextField(db_column='image_sensor')
    topleft_lat = models.FloatField(db_column='topleft_lat')
    topleft_lon = models.FloatField(db_column='topleft_lon')
    topright_lat = models.FloatField(db_column='topright_lat')
    topright_lon = models.FloatField(db_column='topright_lon')
    bottomright_lat = models.FloatField(db_column='bottomright_lat')
    bottomright_lon = models.FloatField(db_column='bottomright_lon')
    bottomleft_lat = models.FloatField(db_column='bottomleft_lat')
    bottomleft_lon = models.FloatField(db_column='bottomleft_lon')
    solar_z = models.FloatField(db_column='solar_z')
    solar_a = models.FloatField(db_column='solar_a')
    center_time = models.DateTimeField(db_column='center_time')
    
    class Meta:
        managed = False
        db_table = 'tb_calculate'
    
    def __str__(self):
        return self.image_id


class TbLog(models.Model):
    id = models.AutoField(db_column='id', primary_key=True)
    image_id = models.UUIDField(db_column='image_id')
    image_id_original = models.UUIDField(db_column='image_id_original')
    image_name = models.TextField(db_column='image_name')
    operation_name = models.TextField(db_column='operation_name')
    start_time = models.DateTimeField(db_column='start_time')
    end_time = models.DateTimeField(db_column='end_time')
    operation_user = models.TextField(db_column='operation_user')
    feedback = models.TextField(db_column='feedback')
    
    class Meta:
        managed = False
        db_table = 'tb_log'
    
    def __str__(self):
        return self.image_id


class TbOrder(models.Model):
    image_id = models.OneToOneField(TbCore, on_delete=models.CASCADE, primary_key=True, db_column='image_id')
    image_name = ArrayField(models.CharField(max_length=200), db_column='image_name', blank=True, null=True)
    
    class Meta:
        managed = False
        db_table = 'tb_order'
        
    def __str__(self):
        return self.image_id


class TbOrderPrivilege(models.Model):
    id = models.IntegerField(db_column='id', primary_key=True)
    image_id = models.ForeignKey(TbCore, on_delete=models.CASCADE, db_column='image_id')
    privilege_user = models.TextField(db_column='privilege_user')
    
    class Meta:
        managed = False
        db_table = 'tb_order_privilege'
    
    def __str__(self):
        return self.image_id


class TbTool(models.Model):
    id = models.IntegerField(db_column='id', primary_key=True)
    type = models.TextField(db_column='type')
    tool = models.TextField(db_column='tool')
    model = models.TextField(db_column='model')
    version = models.TextField(db_column='version')
    model_name = models.TextField(db_column='model_name')
    default = models.BooleanField(db_column='default')
    
    class Meta:
        managed = False
        db_table = 'tb_model'
    
    def __str__(self):
        return self.model


class TbProgress(models.Model):
    task_id = models.UUIDField(db_column='task_id', primary_key=True)
    image_id = models.UUIDField(db_column='image_id')
    name = models.TextField(db_column='name')
    model = models.TextField(db_column='model')
    version = models.TextField(db_column='version')
    user_name = models.TextField(db_column='user_name')
    progress = models.IntegerField(db_column='progress')
    state = models.TextField(db_column='state')
    geometry = models.PolygonField(srid=4326, db_column='geometry')
    time_create = models.DateTimeField(db_column='time_create')
    objects = GeoManager()
    
    
    class Meta:
        managed = False
        db_table = 'tb_progress'
    
    @property
    def image_extent(self):
        if self.geometry is None:
            image_extent = None
        else:
            image_geo = [[
                    [self.geometry[0][0][0], self.geometry[0][0][1]], [self.geometry[0][1][0], self.geometry[0][1][1]],
                    [self.geometry[0][2][0], self.geometry[0][2][1]], [self.geometry[0][3][0], self.geometry[0][3][1]],
                    [self.geometry[0][4][0], self.geometry[0][4][1]]]]
            image_extent = []
            for image in image_geo:
                min_x = min([i[0] for i in image])
                min_y = min([i[1] for i in image])
                max_x = max([i[0] for i in image])
                max_y = max([i[1] for i in image])
                image_extent.append([min_x, min_y, max_x, max_y])
        return image_extent
    
    def __str__(self):
        return self.task_id
        

class TbOrbit(models.Model):
    id = models.IntegerField(db_column='id', primary_key=True)
    name = models.TextField(db_column='name')
    time_zone = models.TextField(db_column='time_zone')
    time_utc = models.DateTimeField(db_column='time_utc')
    time_iso = models.TextField(db_column='time_iso')
    time_local = models.DateTimeField(db_column='time_local')
    time_zone = models.TextField(db_column='time_zone')
    lat = models.FloatField(db_column='lat')
    lon = models.FloatField(db_column='lon')
    height = models.FloatField(db_column='height')
    geometry = models.PolygonField(srid=4326, db_column='geometry')
    objects = GeoManager()
    
    
    class Meta:
        managed = False
        db_table = 'orbit_prediction_30days'

    def __str__(self):
        return self.id


class TbOrbit_P(models.Model):
    id = models.IntegerField(db_column='id', primary_key=True)
    name = models.TextField(db_column='name')
    time_zone = models.TextField(db_column='time_zone')
    time_utc = models.DateTimeField(db_column='time_utc')
    time_iso = models.TextField(db_column='time_iso')
    time_local = models.DateTimeField(db_column='time_local')
    time_zone = models.TextField(db_column='time_zone')
    lat = models.FloatField(db_column='lat')
    lon = models.FloatField(db_column='lon')
    height = models.FloatField(db_column='height')
    geometry = models.PolygonField(srid=4326, db_column='geometry')
    objects = GeoManager()
    
    
    class Meta:
        managed = False
        db_table = 'orbit_prediction_30days_8h_16h_1min'

    def __str__(self):
        return self.id
        

class TbOrbitInfo(models.Model):
    name = models.TextField(db_column='name', primary_key=True)
    chinese_name = models.TextField(db_column='chinese_name')
    info = models.TextField(db_column='info')
    width = models.IntegerField(db_column='width')
    color = models.TextField(db_column='color')
    
    class Meta:
        managed = False
        db_table = 'orbit_info'
    
    def __str__(self):
        return self.name
        

class TbModelzoo(models.Model):
    id = models.IntegerField(db_column='id', primary_key=True)
    model = models.TextField(db_column='model')
    modelcla = models.TextField(db_column='modelcla')
    modelcla_chi = models.TextField(db_column='modelcla_chi')
    data = models.TextField(db_column='data')
    gpu = models.TextField(db_column='gpu')
    tit = models.TextField(db_column='tit')
    titurl = models.TextField(db_column='titurl')
    giturl = models.TextField(db_column='giturl')
    
    class Meta:
        managed = False
        db_table = 'tb_modelzoo'
    
    def __str__(self):
        return self.id
        
        
class TbModelzoocla(models.Model):
    modelcla = models.TextField(db_column='modelcla', primary_key=True)
    modelcla_chi = models.TextField(db_column='modelcla_chi')
    intro = models.TextField(db_column='intro')
    
    class Meta:
        managed = False
        db_table = 'tb_modelzoocla'
        
    def __str__(self):
        return self.modelcla


class TbPara(models.Model):
    id = models.IntegerField(db_column='id', primary_key=True)
    sat = models.TextField(db_column='sat')
    sen = models.TextField(db_column='sen')
    res = models.FloatField(db_column='res')
    res_pan = models.FloatField(db_column='res_pan')
    band = models.TextField(db_column='band')
    res_real = models.FloatField(db_column='res_real')
    res_pan_real = models.FloatField(db_column='res_pan_real')
    sat_chi = models.TextField(db_column='sat_chi')
    sen_chi = models.TextField(db_column='sen_chi')
    res_chi = models.TextField(db_column='res_chi')
    
    class Meta:
        managed = False
        db_table = 'tb_para'
        
    def __str__(self):
        return self.id


class ShWgs84(models.Model):
    county = models.TextField(db_column='county',primary_key=True)
    code = models.FloatField(db_column='code')
    geometry = models.PolygonField(srid=4326, db_column='geometry')
    objects = GeoManager()

    class Meta:
        managed = False
        db_table = 'sh_wgs84'

    def __str__(self):
        return self.county
        

class TbCountys(models.Model):
    id = models.IntegerField(db_column='id', primary_key=True)
    province_name = models.TextField(db_column='province_name')
    district_name = models.TextField(db_column='district_name')
    district_adcode = models.FloatField(db_column='district_adcode')
    district_geometry = models.PolygonField(srid=4326, db_column='district_geometry')
    objects = GeoManager()


    class Meta:
        managed = False
        db_table = 'tb_countys'

    def __str__(self):
        return self.id
        
        
def generate_filename(instance, filename):
    upload_dir = getattr(instance, 'upload_dir', _settings.UPLOAD_PATH)
    # upload_dir = getattr(instance, 'upload_dir', '/temp/uploads')
    filename = os.path.join(upload_dir, str(instance.id) + _settings.INCOMPLETE_EXT)
    return time.strftime(filename)
        

# 分块post上传
class AbstractChunkedUpload(models.Model):
    '''Inherit from this model if you are implementing your own.'''
    UPLOADING = 1
    COMPLETE = 2
    STATUS_CHOICES = (
        (UPLOADING, 'Incomplete'),
        (COMPLETE, 'Complete'),
    )
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    file = models.FileField(
        max_length=255,
        upload_to=generate_filename,
        storage=_settings.STORAGE,
        null=True,
    )
    filename = models.CharField(max_length=255)
    offset = models.BigIntegerField(default=0)
    created_at = models.DateTimeField(
        auto_now_add=True,
        editable=False,
    )
    status = models.PositiveSmallIntegerField(
        choices=STATUS_CHOICES,
        default=UPLOADING,
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    @property
    def expires_at(self):
        return self.created_at + _settings.EXPIRATION_DELTA

    @property
    def expired(self):
        return self.status == self.UPLOADING and self.expires_at <= _timezone.now()

    @property
    def md5(self, rehash=False):
        # method for backwards compatibility
        return self.checksum(rehash)

    @property
    def checksum(self, rehash=False):
        if getattr(self, '_checksum', None) is None or rehash is True:
            h = hashlib.new(_settings.CHECKSUM_TYPE)
            self.file.close()
            self.file.open(mode='rb')
            for chunk in self.file.chunks():
                h.update(chunk)
                self._checksum = h.hexdigest()
            self.file.close()
        return self._checksum

    def delete_file(self):
        if self.file:
            storage, path = self.file.storage, self.file.path
            storage.delete(path)
        self.file = None

    @transaction.atomic
    def delete(self, delete_file=True, *args, **kwargs):
        super().delete(*args, **kwargs)
        if delete_file:
            self.delete_file()

    def __repr__(self):
        return '<{} - upload_id: {} - bytes: {} - status: {}>'.format(
            self.filename,
            self.id,
            self.offset,
            self.status,
        )

    def append_chunk(self, chunk, chunk_size=None, save=True):
        self.file.close()
        self.file.open(mode='ab')
        for subchunk in chunk.chunks():
            self.file.write(subchunk)
        if chunk_size is not None:
            self.offset += chunk_size
        elif hasattr(chunk, 'size'):
            self.offset += chunk.size
        else:
            self.offset = self.file.size
        # clear any cached checksum
        self._checksum = None
        if save:
            self.progress = int(100 * self.offset / self.size)
            self.save()
        self.file.close()

    def get_uploaded_file(self):
        self.file.close()
        self.file.open(mode='rb')
        return UploadedFile(file=self.file, name=self.filename,
                            size=self.file.size)

    @transaction.atomic
    def completed(self, completed_at=None, ext=_settings.COMPLETE_EXT):
        if completed_at is None:
            completed_at = _timezone.now()

        if ext != _settings.INCOMPLETE_EXT:
            original_path = self.file.path
            self.file.name = os.path.splitext(self.file.name)[0] + ext
        self.status = self.COMPLETE
        # self.completed_at = completed_at
        self.save()
        if ext != _settings.INCOMPLETE_EXT:
            os.rename(
                original_path,
                os.path.splitext(self.file.path)[0] + ext,
            )
        redis_mess = {'id': str(self.id), 'path': str(self.file), 'filename': str(self.filename), 'tool': 'insert'}
        redis_con_que.xadd('rsi-queue', redis_mess)

    class Meta:
        abstract = True


# 分块post上传
class ChunkedUpload(AbstractChunkedUpload):
    '''Concrete model if you are not implementing your own.'''
    user_name = models.TextField(db_column='user_name')
    progress = models.IntegerField(default=0, db_column='progress')
    size = models.BigIntegerField(default=0, db_column='size')

    class Meta:
        managed = True
        db_table = 'tb_chunkedup'
    def __str__(self):
        return self.id

