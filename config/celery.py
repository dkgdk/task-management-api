import os
from celery import Celery

# Django settings batado pehle (worker ko bhi Django ki duniya chahiye — models tak pahunchna hai)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('taskmanagemntapi')

# settings.py me jo CELERY_* naam ke variables hain, sab yahan load ho jayenge
app.config_from_object('django.conf:settings', namespace='CELERY')

# har app ke tasks.py khud dhundho (hamare tasks app ka tasks/tasks.py)
app.autodiscover_tasks()
