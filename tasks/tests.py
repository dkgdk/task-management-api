from rest_framework.test import APITestCase
from django.contrib.auth.models import User
from django.core.cache import cache
from .models import Task
import logging
_logger = logging.getLogger(__name__)


class TaskAPITests(APITestCase):
    def setUp(self):                        # HAR test se pehle fresh world banta hai
        self.user = User.objects.create_user(username='tester', password='test123')
        task = Task.objects.create(title='sample task', owner=self.user)
        cache.clear()                       # Step 21: cache test-DB ka hissa NAHI — warna pichle test ki list mil jati!
        _logger.info(f"====task======{task.title, task}=========")

    # Rule: test_ se shuru hona zaroori hai; naam wo batao jo ye test check karta hai
    def test_anonymous_gets_locked_out(self):
        response = self.client.get('/api/tasks/')
        self.assertEqual(response.status_code, 403)      # bina login → kya milega?

    def test_logged_in_sees_tasks(self):
        self.client.login(username='tester', password='test123')                                    # login karo pehle
        response = self.client.get('/api/tasks/')
        self.assertEqual(response.status_code, 200)
        _logger.info(f"====response======{response.data['results'], response}=========")
        self.assertEqual(len(response.data['results']), 1)    # pagination ka shape yaad hai na?

    # ---- Testing level 2: har feature ka apna test ----

    def test_short_title_rejected(self):                 # Step 14 validation ka test
        self.client.login(username='tester', password='test123')
        response = self.client.post('/api/tasks/', {'title': 'ab'})
        self.assertEqual(response.status_code, 400)      # validation fail → 400 Bad Request

    def test_create_auto_fills_owner(self):              # Step 10 owner auto-fill ka test
        self.client.login(username='tester', password='test123')
        response = self.client.post('/api/tasks/', {'title': 'naya task'})
        self.assertEqual(response.status_code, 201)      # naya object bana → 201 Created
        task = Task.objects.get(title='naya task')
        self.assertEqual(task.owner, self.user)          # POST me owner nahi bheja — perform_create ne khud bhara

    def test_other_user_cannot_delete(self):             # Step 10 permission ka test
        other = User.objects.create_user(username='other', password='pass123')
        self.client.login(username='other', password='pass123')
        task = Task.objects.first()                      # ye 'tester' ka task hai (setUp wala)
        response = self.client.delete(f'/api/tasks/{task.id}/')
        self.assertEqual(response.status_code, 403)      # login hai par task tester ka → pehchaan hai, haq nahi

    # ---- Step 22: Celery background task ka test ----

    def test_report_endpoint_enqueues_and_returns_202(self):
        from unittest.mock import patch
        self.client.login(username='tester', password='test123')
        task = Task.objects.first()
        with patch('tasks.views.generate_task_report.delay') as mock_delay:   # asli queue nahi — nakli delay
            response = self.client.post(f'/api/tasks/{task.id}/report/')
        self.assertEqual(response.status_code, 202)                          # turant "ho jayega"
        mock_delay.assert_called_once_with(task.id)                          # chitthi SAHI task id se gayi

    def test_generate_task_report_updates_description(self):
        from unittest.mock import patch
        from .tasks import generate_task_report
        task = Task.objects.first()
        with patch('tasks.tasks.time.sleep'):          # 5 sec ka wait test me nahi chahiye
            generate_task_report.apply(args=[task.id]).get()   # apply = abhi turant (sync), delay = queue me
        task.refresh_from_db()                        # memory wali copy purani hai — DB se phir padho!
        self.assertTrue(task.description.startswith('REPORT READY'))