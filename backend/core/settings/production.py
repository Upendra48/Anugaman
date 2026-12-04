from .base import *

DEBUG = False

ALLOWED_HOSTS = ['*']  # later change to specific host in production

SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True