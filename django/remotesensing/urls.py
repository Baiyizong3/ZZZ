from django.urls import include, path
# from django.conf.urls import include
from django.urls import re_path as url
from rest_framework import routers
from remotesensing import views
from . import routing
from django.contrib.staticfiles.views import serve
from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
#from views.captcha import CaptchaAPIView


#def return_static(request, path, insecure=True, **kwargs):
#    return serve(request, path, insecure, **kwargs)

UUID = r"[a-fA-F0-9]{{8}}-" + \
       r"[a-fA-F0-9]{{4}}-" + \
       r"[a-fA-F0-9]{{4}}-" + \
       r"[a-fA-F0-9]{{4}}-" + \
       r"[a-fA-F0-9]{{12}}"
ID_QUERY = r"(?P<{id}>{uuid})".format(uuid=UUID, id="{id}")
PK_QUERY = ID_QUERY.format(id="pk")

router = routers.DefaultRouter()
router.register('select_res', views.SelectResViewSet, 'select_res-list')
router.register('admin_res', views.CoreResViewSet, 'admin_res-list')
router.register('log_res', views.TbLogResViewSet, 'log_res-list')
router.register('callog_res', views.TbCalLogResViewSet, 'callog_res-list')
router.register('order_res', views.OrderPrivilegeViewSet, 'order_res-list')
router.register('progress_res', views.ProgressViewSet, 'progress_res-list')
router.register('statistics_res', views.StatisticsViewSet, 'statistics_res-list')
router.register('toollist_res', views.ToolViewSet, 'toollist_res-list')
router.register('orbitlist_res', views.OrbitListViewSet, 'orbitlist_res-list')
router.register('orbit_res', views.OrbitViewSet, 'orbit_res-list')
router.register('modelzoo_res', views.ModelzooViewSet, 'modelzoo_res-list')
router.register('user', views.ApiUser, basename='user-list')
router.register('uploadprogress_res', views.UploadProgressViewSet, 'uploadprogress_res-list')

urlpatterns = [
    url(r'^', include(router.urls)),
    path('admin/', admin.site.urls),
    path('captcha/', views.CaptchaAPIView.as_view(), name='captcha_api'),
    #url(r'^static/(?P<path>.*)$', return_static, name='static'),
    path('baseintro_res/<str:para>', views.BaseIntroView.as_view(), name='baseintro_res'),
    #path('orbit_res/<str:para>', views.OrbitViewSet.as_view({'get': 'list'}), name='orbit_res'),
    url(r'^upload_res/$', views.UploadView.as_view(), name='upload_res'),
    url(r'^addorder_res/$', views.AddOrderPrivilegeView.as_view(), name='addorder_res'),
    url(r'^emailconfirm/$', views.EmailConfirmView.as_view(), name='emailconfirm'),
    url(r'^calculate_res/$', views.CalculateView.as_view(), name='calculate_res'),
    #url(r'^statistics_res/$', views.StatisticsView.as_view(), name='statistics_res'),
    path('region_res/<str:para>', views.RegionView.as_view(), name='region_res'),
    path('ifexist_res/<str:para>', views.IfExistView.as_view(), name='ifexist_res'),
    #path('upload_res/<str:para>', views.UploadView.as_view(), name='upload_res'),
    url(r"^chunked_upload/$", views.ChunkedUploadView.as_view(), name="chunkedupload-list", ),
    url(r"^chunked_upload/{}/$".format(PK_QUERY), views.ChunkedUploadView.as_view(), name="chunkedupload-detail", ),
    url('', include(routing.websocket_urlpatterns)),
    path('dowanload_satelliteimg/', views.ProductDownloadView.as_view(), name='web_dowanload_img'),
    path('web_download_processed/', views.ProcessedDataDownloadView.as_view(), name='web_download_processed'),
]
# + static(settings.STATIC_URL,document_root = settings.STATIC_ROOT)
