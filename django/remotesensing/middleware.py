from django.utils.deprecation import MiddlewareMixin
from django.http import JsonResponse
from django.contrib.sessions.models import Session
from django.conf import settings
import datetime
from keycloak import KeycloakOpenID
from keycloak.exceptions import KeycloakError

# Keycloak配置
keycloak_config = settings.KEYCLOAK_CONFIG
keycloak_openid = KeycloakOpenID(
    server_url=keycloak_config['SERVER_URL'],
    client_id=keycloak_config['CLIENT_ID'],
    realm_name=keycloak_config['REALM_NAME'],
    client_secret_key=keycloak_config['CLIENT_SECRET_KEY']
)

# 用于验证keycloak token是否有效，无效不予访问受保护的api
class KeycloakTokenVerificationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        # 无需验证的公开URL
        self.excluded_paths = settings.KEYCLOAK_EXCLUDED_URLS
        # 需要管理员权限的URL
        self.admin_paths = settings.KEYCLOAK_ADMIN_URLS

    def __call__(self, request):
        if any(request.path.startswith(path) for path in self.excluded_paths):
            return self.get_response(request)

        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        try:
            # 验证Token
            token_info = keycloak_openid.introspect(token)
            # print('token_info:', token_info)
            if token_info['active']:
                # 如果Token有效，将用户信息添加到request中
                request.user_info = keycloak_openid.userinfo(token)
                # print('Middleware user_info:', request.user_info)

                # 检查用户角色
                if any(request.path.startswith(path) for path in self.admin_paths):
                    if 'admin_protection' not in token_info \
                            .get('resource_access', {}) \
                            .get('vue-client', {}) \
                            .get('roles', []):
                        return JsonResponse({'Middleware message': 'Permission denied'}, status=403)
            else:
                return JsonResponse({'Middleware message': 'Token is invalid'}, status=401)
        except KeycloakError as e:
            return JsonResponse({'Middleware message': str(e)}, status=401)

        response = self.get_response(request)
        return response