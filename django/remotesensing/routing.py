from django.urls import path
from . import consumers


websocket_urlpatterns = [
    path('remotesensing/upload_res', consumers.UploadConsumer.as_asgi()),
    path('remotesensing/calculate_res', consumers.CalculateConsumer.as_asgi()),
    path('remotesensing/test_res', consumers.TestConsumer.as_asgi())
]