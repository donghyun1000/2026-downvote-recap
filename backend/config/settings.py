"""Steam 리뷰 분석 백엔드 설정

읽기 전용 API라서 로그인, 관리자 화면, 세션을 쓰지 않는다.
DB에는 리뷰 원문이 들어가므로 저장소에 올라가지 않는 data/ 폴더에 둔다.
"""
import os
from pathlib import Path

from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR.parent / 'data'

# 로그인이 없어서 서버를 켤 때마다 바뀌어도 된다. 배포할 때는 환경 변수로 고정한다.
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY') or get_random_secret_key()
DEBUG = os.environ.get('DJANGO_DEBUG', '1') == '1'  # 배포할 때는 DJANGO_DEBUG=0
ALLOWED_HOSTS = ['localhost', '127.0.0.1']  # 내 컴퓨터에서만 접속

# 리뷰 원문을 API로 내보낼지. 기본은 끔. 내 컴퓨터에서 확인할 때만 SHOW_REVIEW_TEXT=1
SHOW_REVIEW_TEXT = os.environ.get('SHOW_REVIEW_TEXT') == '1'

INSTALLED_APPS = ['rest_framework', 'reviews']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware', 'django.middleware.common.CommonMiddleware']
ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': DATA_DIR / 'steam.sqlite3'}}
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LANGUAGE_CODE = 'ko-kr'
TIME_ZONE = 'Asia/Seoul'  # 날짜는 모두 한국 시간 기준
USE_TZ = True

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [],
    'DEFAULT_PERMISSION_CLASSES': [],
    'UNAUTHENTICATED_USER': None,
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}
