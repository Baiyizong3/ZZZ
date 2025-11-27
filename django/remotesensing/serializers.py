from remotesensing.models import TbCore, TbSelect, TbLog, TbOrder, TbOrderPrivilege, TbTool, TbProgress, TbOrbit, TbOrbit_P, TbModelzoo, TbModelzoocla, TbPara, TbOrbitInfo, TbCountys, ChunkedUpload
from rest_framework import serializers
from rest_framework.reverse import reverse


class TbCoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbCore
        fields = ['image_id', 'jpg_url', 'webp_url', 'source_image_name']
        

class TbCoreSerializer_order(serializers.ModelSerializer):
    class Meta:
        model = TbCore
        fields = ['image_id', 'source_image_name', 'operation_list', 'image_coordinates', 'image_extent', 'jpg_url', 'webp_url']
        
        
class TbSelectSerializer(serializers.ModelSerializer):
    image_id = TbCoreSerializer()
    class Meta:
        model = TbSelect
        fields = [
            'image_id', 'image_satellite', 'image_sensor', 'image_cloud_percent', 'image_date', 'image_coordinates',
            'image_extent'
        ]


class AdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbCore
        fields = ['image_id', 'source_image_name', 'operation_image_name', 'operation_list', 'start_time', 'end_time', 'operation_user', 'webp_url']
        

class TbLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbLog
        fields = ['image_id', 'image_id_original', 'image_name', 'operation_name', 'start_time', 'end_time', 'operation_user', 'feedback']


class TbCalLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbLog
        fields = ['image_id', 'image_id_original', 'image_name', 'operation_name', 'start_time', 'end_time', 'operation_user', 'feedback']


class TbOrderPrivilegeSerializer(serializers.ModelSerializer):
    image_id = TbCoreSerializer_order()
    class Meta:
        model = TbOrderPrivilege
        fields = [
            'image_id'
        ]

class ProcessedDataDownloadSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbCore
        fields = ['image_url']

class TbToolSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbTool
        fields = [
            'type', 'tool', 'model', 'version', 'model_name', 'default'
        ]
        

class TbProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbProgress
        fields = [
            'task_id', 'image_id', 'name', 'model', 'version', 'user_name', 'progress', 'state', 'image_extent', 'time_create'
        ]


class TbOrbitSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbOrbit
        fields = [
            'name', 'time_iso', 'lat', 'lon', 'height', 'time_zone'
        ]

class TbOrbitPSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbOrbit_P
        fields = [
            'name', 'time_iso', 'lat', 'lon', 'height', 'time_zone'
        ]
  
        
class TbOrbitInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbOrbitInfo
        fields = [
            'name', 'width', 'chinese_name', 'info', 'color'
        ]
        

class TbModelzooSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbModelzoo
        fields = [
            'model', 'modelcla_chi', 'data', 'gpu', 'tit', 'titurl', 'giturl'
        ]
        

class TbModelzooclaSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbModelzoocla
        fields = [
            'modelcla', 'modelcla_chi', 'intro'
        ]


class TbParaSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbPara
        fields = [
            'sat_chi', 'sen_chi', 'res_chi'
        ]
        

class TbCountysSerializer(serializers.ModelSerializer):
    class Meta:
        model = TbCountys
        fields = [
            'province_name', 'district_name'
        ]
        

class ChunkedUploadSerializer(serializers.ModelSerializer):
    viewname = 'chunkedupload-detail'
    url = serializers.SerializerMethodField()

    def get_url(self, obj):
        return reverse(self.viewname,
                       kwargs={'pk': obj.id},
                       request=self.context['request']).replace('http://', 'https://')

    class Meta:
        model = ChunkedUpload
        fields = '__all__'
        read_only_fields = ('status', 'completed_at')
        
        

class ChunkedUploadSerializer2(serializers.ModelSerializer):
    class Meta:
        model = ChunkedUpload
        fields = ['id', 'filename', 'created_at', 'status', 'completed_at', 'progress', 'user_name']


class ProductDownloadSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = TbCore
        fields = ['image_url']
        
    def modify_url_and_add_suffix(self, obj):
        original_url = obj.image_url
        modified_url = original_url.replace('rsimg', 'rsimgzip')

        last_part = modified_url.split('/')[-1]

        if last_part.startswith('GF5_AHSI'):
            suffix = '.tar'
        elif last_part.startswith('JL1'):
            suffix = '.zip'
        elif last_part.startswith('SV'):
            suffix = '.rar'
        elif last_part.startswith('GF5A'):
            suffix = '.tar.xz'
        else:
            suffix = '.tar.gz'

        modified_url_with_suffix = modified_url + suffix

        return modified_url_with_suffix

    def get_image_url(self, obj):
        return self.modify_url_and_add_suffix(obj)    
        
        