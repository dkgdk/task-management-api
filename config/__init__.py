# ye isliye taaki `celery -A config ...` chalate hi app mil jaye
from .celery import app as celery_app

__all__ = ('celery_app',)
