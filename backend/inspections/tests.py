from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APITestCase
from companies.models import Company
from companies.models import CompanyMembership
from sites.models import ConstructionSite
from sites.models import SiteAssignment
from notifications.models import Notification
from .models import Inspection
User=get_user_model()
class InspectionModelTests(TestCase):
    def test_inspection_request_has_requested_status(self):
        u=User.objects.create_user(email="inspection@example.com",password="Password-897!a");c=Company.objects.create(company_name="Company",created_by=u);s=ConstructionSite.objects.create(company=c,site_name="Site",created_by=u);obj=Inspection.objects.create(company=c,construction_site=s,inspection_type="Structural",requested_by=u,requested_date="2026-12-27")
        self.assertEqual(obj.inspection_status,Inspection.Status.REQUESTED)

class InspectionHistoryApiTests(APITestCase):
    def setUp(self):
        self.admin=User.objects.create_user(email="inspection-admin@example.com",password="Password-897!a");self.inspector=User.objects.create_user(email="inspector@example.com",password="Password-897!a");self.other=User.objects.create_user(email="unassigned@example.com",password="Password-897!a");self.company=Company.objects.create(company_name="Inspect Co",created_by=self.admin);CompanyMembership.objects.create(user=self.admin,company=self.company,role="COMPANY_ADMIN");CompanyMembership.objects.create(user=self.inspector,company=self.company,role="INSPECTOR");self.site=ConstructionSite.objects.create(company=self.company,site_name="Inspect Site",created_by=self.admin);SiteAssignment.objects.create(user=self.inspector,company=self.company,construction_site=self.site,site_role="INSPECTOR");self.inspection=Inspection.objects.create(company=self.company,construction_site=self.site,inspection_type="Structural",requested_by=self.admin,inspector=self.inspector,requested_date="2026-12-27");self.client.force_authenticate(self.inspector)
    def test_inspection_decision_saves_history_findings_and_comments(self):
        res=self.client.patch(f"/api/v1/inspections/{self.inspection.pk}/",{"inspection_status":"CHANGES_REQUIRED","findings":"Beam reinforcement needs review","comments":"Corrective work required"},format="json");self.assertEqual(res.status_code,200);entry=self.inspection.status_history.get();self.assertEqual(entry.previous_status,"REQUESTED");self.assertEqual(entry.new_status,"CHANGES_REQUIRED");self.assertEqual(entry.changed_by,self.inspector);self.assertEqual(entry.findings,"Beam reinforcement needs review");self.assertEqual(entry.comments,"Corrective work required");self.assertEqual(Notification.objects.filter(recipient=self.admin,notification_type="INSPECTION").count(),1)
    def test_inspection_history_is_protected_and_read_only(self):
        self.client.patch(f"/api/v1/inspections/{self.inspection.pk}/",{"inspection_status":"APPROVED"},format="json");entry=self.inspection.status_history.get();self.client.force_authenticate(self.other);self.assertEqual(self.client.get(f"/api/v1/inspections/{self.inspection.pk}/history/").status_code,404);self.assertEqual(self.client.patch(f"/api/v1/inspection-status-history/{entry.pk}/",{"comments":"change"},format="json").status_code,405)
    def test_inspector_cannot_change_fields_outside_decision(self):
        res=self.client.patch(f"/api/v1/inspections/{self.inspection.pk}/",{"company":self.company.pk,"inspection_status":"APPROVED"},format="json");self.assertEqual(res.status_code,400)
    def test_authorized_history_endpoint_returns_entry(self):
        self.client.patch(f"/api/v1/inspections/{self.inspection.pk}/",{"inspection_status":"APPROVED","findings":"Passed"},format="json");res=self.client.get(f"/api/v1/inspections/{self.inspection.pk}/history/");self.assertEqual(res.status_code,200);self.assertEqual(res.data[0]["findings"],"Passed")
