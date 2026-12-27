from django.contrib.auth import get_user_model
from django.test import TestCase
from companies.models import Company
from sites.models import ConstructionSite
from .models import Worker
User=get_user_model()
class WorkerModelTests(TestCase):
    def test_worker_can_be_created_without_platform_login(self):
        u=User.objects.create_user(email="owner@example.com",password="Password-897!a");c=Company.objects.create(company_name="Company",created_by=u);s=ConstructionSite.objects.create(company=c,site_name="Site",created_by=u);w=Worker.objects.create(company=c,assigned_site=s,first_name="Worker",last_name="Record",job_title="Mason")
        self.assertIsNone(w.account);self.assertEqual(w.assigned_site,s)
