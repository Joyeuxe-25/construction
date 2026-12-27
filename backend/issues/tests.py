from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APITestCase
from companies.models import CompanyMembership
from companies.models import Company
from sites.models import ConstructionSite
from .models import Issue
User=get_user_model()
class IssueModelTests(TestCase):
    def test_issue_starts_open_and_keeps_reporter(self):
        u=User.objects.create_user(email="issue@example.com",password="Password-897!a");c=Company.objects.create(company_name="Company",created_by=u);s=ConstructionSite.objects.create(company=c,site_name="Site",created_by=u);issue=Issue.objects.create(company=c,construction_site=s,title="Review formwork",description="Site issue details",category="QUALITY",reported_by=u)
        self.assertEqual(issue.status,Issue.Status.OPEN);self.assertEqual(issue.reported_by,u)

class IssueHistoryApiTests(APITestCase):
    def setUp(self):
        self.user=User.objects.create_user(email="issue-admin@example.com",password="Password-897!a");self.company=Company.objects.create(company_name="Company",created_by=self.user);CompanyMembership.objects.create(user=self.user,company=self.company,role="COMPANY_ADMIN");self.site=ConstructionSite.objects.create(company=self.company,site_name="Issue Site",created_by=self.user);self.issue=Issue.objects.create(company=self.company,construction_site=self.site,title="Issue",description="Description",category="QUALITY",reported_by=self.user);self.client.force_authenticate(self.user)
    def test_status_change_creates_history_with_previous_next_user(self):
        res=self.client.patch(f"/api/v1/issues/{self.issue.pk}/",{"status":"IN_PROGRESS","status_change_comments":"Crew assigned"},format="json");self.assertEqual(res.status_code,200);history=self.issue.status_history.get();self.assertEqual((history.previous_status,history.new_status,history.changed_by,history.comments),("OPEN","IN_PROGRESS",self.user,"Crew assigned"))
    def test_unrelated_update_does_not_create_history(self):
        self.client.patch(f"/api/v1/issues/{self.issue.pk}/",{"title":"Updated title"},format="json");self.assertEqual(self.issue.status_history.count(),0)
    def test_authorized_history_endpoint_returns_read_only_entries(self):
        self.client.patch(f"/api/v1/issues/{self.issue.pk}/",{"status":"IN_PROGRESS"},format="json");res=self.client.get(f"/api/v1/issues/{self.issue.pk}/history/");self.assertEqual(res.status_code,200);self.assertEqual(res.data[0]["new_status"],"IN_PROGRESS")
    def test_unauthorized_user_cannot_read_history_and_entries_are_read_only(self):
        self.client.patch(f"/api/v1/issues/{self.issue.pk}/",{"status":"IN_PROGRESS"},format="json");history=self.issue.status_history.get();other=User.objects.create_user(email="no-access@example.com",password="Password-897!a");self.client.force_authenticate(other);self.assertEqual(self.client.get(f"/api/v1/issues/{self.issue.pk}/history/").status_code,404);self.assertEqual(self.client.patch(f"/api/v1/issue-status-history/{history.pk}/",{"comments":"overwrite"},format="json").status_code,405)

    def test_issue_cannot_be_assigned_to_a_user_outside_its_company(self):
        outsider=User.objects.create_user(email="issue-outsider@example.com",password="Password-897!a")
        response=self.client.patch(f"/api/v1/issues/{self.issue.pk}/",{"assigned_to":outsider.pk},format="json")
        self.assertEqual(response.status_code,400)
