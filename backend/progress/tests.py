from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APITestCase
from companies.models import Company
from companies.models import CompanyMembership
from sites.models import ConstructionSite,SiteAssignment
from notifications.models import Notification
from .models import ConstructionProgress
User=get_user_model()
class ProgressModelTests(TestCase):
    def test_progress_record_keeps_stage_and_percentage(self):
        u=User.objects.create_user(email="progress@example.com",password="Password-897!a");c=Company.objects.create(company_name="Company",created_by=u);s=ConstructionSite.objects.create(company=c,site_name="Site",created_by=u);p=ConstructionProgress.objects.create(construction_site=s,stage="FOUNDATION",completion_percentage=Decimal("35.00"),update_date="2026-12-27",updated_by=u)
        self.assertEqual(p.completion_percentage,Decimal("35.00"))

class ProgressNotificationTests(APITestCase):
    def test_completed_stage_notifies_company_admin(self):
        admin=User.objects.create_user(email="progress-admin@example.com",password="Password-897!a");engineer=User.objects.create_user(email="progress-engineer@example.com",password="Password-897!a");company=Company.objects.create(company_name="Company",created_by=admin);CompanyMembership.objects.create(user=admin,company=company,role="COMPANY_ADMIN");CompanyMembership.objects.create(user=engineer,company=company,role="SITE_ENGINEER");site=ConstructionSite.objects.create(company=company,site_name="Site",created_by=admin);SiteAssignment.objects.create(user=engineer,company=company,construction_site=site,site_role="SITE_ENGINEER");self.client.force_authenticate(engineer);response=self.client.post("/api/v1/progress/",{"construction_site":site.pk,"stage":"FOUNDATION","completion_percentage":"100","update_date":"2026-12-27"},format="json");self.assertEqual(response.status_code,201);self.assertEqual(Notification.objects.filter(recipient=admin,notification_type="PROGRESS").count(),1)
