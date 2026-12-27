from django.contrib.auth import get_user_model
from django.test import TestCase
from companies.models import Company
from companies.models import CompanyMembership
from sites.models import ConstructionSite
from sites.models import SiteAssignment
from rest_framework.test import APITestCase
from .models import Worker
User=get_user_model()
class WorkerModelTests(TestCase):
    def test_worker_can_be_created_without_platform_login(self):
        u=User.objects.create_user(email="owner@example.com",password="Password-897!a");c=Company.objects.create(company_name="Company",created_by=u);s=ConstructionSite.objects.create(company=c,site_name="Site",created_by=u);w=Worker.objects.create(company=c,assigned_site=s,first_name="Worker",last_name="Record",job_title="Mason")
        self.assertIsNone(w.account);self.assertEqual(w.assigned_site,s)

class WorkerApiScopeTests(APITestCase):
    def test_worker_role_only_returns_own_linked_worker_record(self):
        user=User.objects.create_user(email="worker-scope@example.com",password="Password-897!a")
        owner=User.objects.create_user(email="worker-owner@example.com",password="Password-897!a")
        company=Company.objects.create(company_name="Worker scope",created_by=owner)
        site=ConstructionSite.objects.create(company=company,site_name="Worker site",created_by=owner)
        CompanyMembership.objects.create(user=user,company=company,role="WORKER")
        SiteAssignment.objects.create(user=user,company=company,construction_site=site,site_role="WORKER")
        own=Worker.objects.create(company=company,assigned_site=site,account=user,first_name="My",last_name="Record",job_title="Mason")
        Worker.objects.create(company=company,assigned_site=site,first_name="Other",last_name="Worker",job_title="Mason")
        self.client.force_authenticate(user)
        response=self.client.get("/api/v1/workers/")
        self.assertEqual(response.status_code,200)
        rows=response.data["results"] if isinstance(response.data,dict) else response.data
        self.assertEqual([row["id"] for row in rows],[own.pk])
