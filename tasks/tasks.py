import time
from datetime import datetime
from celery import shared_task
from django.core.cache import cache
from .models import Task

# @shared_task is function ko "queue-able" banata hai
# .delay() se bulaya to worker background me chalata hai, request nahi rokta
@shared_task
def generate_task_report(task_id):
    time.sleep(5)   # heavy kaam ka natak — asli me yahan report/email/file ka kaam hota
    task = Task.objects.get(id=task_id)
    task.description = f'REPORT READY — worker ne {datetime.now():%H:%M:%S} pe banayi'
    task.save()
    # worker ne DB badla → list cache purani ho gayi → phenko (Step 21 wala hi rule,
    # par yahan perform_update se nahi guzra, isliye KHUD invalidate karna padta hai!)
    cache.delete_pattern('task_list_*')
