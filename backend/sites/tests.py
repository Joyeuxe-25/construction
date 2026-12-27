from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from companies.models import Company,CompanyMembership
from sites.models import ConstructionSite,SiteAssignment
from notifications.models import Notification
User=get_user_model()
class SiteIsolationTests(APITestCase):
    def setUp(self):
        self.admin=User.objects.create_user(email="a@test.rw",password="Password-897!a");self.engineer=User.objects.create_user(email="e@test.rw",password="Password-897!a");self.other=User.objects.create_user(email="b@test.rw",password="Password-897!a")
        self.ca=Company.objects.create(company_name="A",created_by=self.admin);self.cb=Company.objects.create(company_name="B",created_by=self.other)
        CompanyMembership.objects.create(user=self.admin,company=self.ca,role="COMPANY_ADMIN");CompanyMembership.objects.create(user=self.engineer,company=self.ca,role="CIVIL_ENGINEER");CompanyMembership.objects.create(user=self.engineer,company=self.cb,role="SITE_ENGINEER");CompanyMembership.objects.create(user=self.other,company=self.cb,role="COMPANY_ADMIN")
        self.sa=ConstructionSite.objects.create(company=self.ca,site_name="A site",created_by=self.admin);self.sb=ConstructionSite.objects.create(company=self.cb,site_name="B site",created_by=self.other)
        SiteAssignment.objects.create(user=self.engineer,company=self.ca,construction_site=self.sa,site_role="CIVIL_ENGINEER");SiteAssignment.objects.create(user=self.engineer,company=self.cb,construction_site=self.sb,site_role="CIVIL_ENGINEER")
    def test_engineer_sees_assigned_sites_across_companies(self):
        self.client.force_authenticate(self.engineer);res=self.client.get("/api/v1/sites/");self.assertEqual(res.status_code,200);self.assertEqual({x["id"] for x in res.data["results"]},{self.sa.id,self.sb.id})
    def test_company_admin_cannot_read_other_company_site_by_id(self):
        self.client.force_authenticate(self.admin);res=self.client.get(f"/api/v1/sites/{self.sb.id}/");self.assertEqual(res.status_code,404)
    def test_company_admin_only_lists_own_company(self):
        self.client.force_authenticate(self.admin);res=self.client.get("/api/v1/companies/");self.assertEqual([x["id"] for x in res.data["results"]],[self.ca.id])
    def test_supervisor_only_sees_assigned_site(self):
        supervisor=User.objects.create_user(email="supervisor@test.rw",password="Password-897!a");CompanyMembership.objects.create(user=supervisor,company=self.ca,role="SITE_SUPERVISOR");SiteAssignment.objects.create(user=supervisor,company=self.ca,construction_site=self.sa,site_role="SITE_SUPERVISOR")
        self.client.force_authenticate(supervisor);res=self.client.get("/api/v1/sites/");self.assertEqual([x["id"] for x in res.data["results"]],[self.sa.id])
    def test_new_site_assignment_notifies_assignee(self):
        target=User.objects.create_user(email="assigned@test.rw",password="Password-897!a");CompanyMembership.objects.create(user=target,company=self.ca,role="SITE_ENGINEER");self.client.force_authenticate(self.admin);res=self.client.post("/api/v1/site-assignments/",{"user":target.pk,"company":self.ca.pk,"construction_site":self.sa.pk,"site_role":"SITE_ENGINEER","status":"ACTIVE"},format="json");self.assertEqual(res.status_code,201);self.assertEqual(Notification.objects.filter(recipient=target,notification_type="SITE_ASSIGNMENT").count(),1)

    def test_site_assignment_mine_is_limited_to_current_user(self):
        self.client.force_authenticate(self.engineer)
        response=self.client.get("/api/v1/site-assignments/mine/")
        self.assertEqual(response.status_code,200)
        self.assertEqual({row["construction_site"] for row in response.data},{self.sa.pk,self.sb.pk})
        self.assertTrue(all(row["user"]==self.engineer.pk for row in response.data))

    def test_admin_can_create_site_without_optional_project_code(self):
        self.client.force_authenticate(self.admin)
        response=self.client.post("/api/v1/sites/",{"company":self.ca.pk,"site_name":"No project code"},format="json")
        self.assertEqual(response.status_code,201,response.data)
        self.assertEqual(response.data["project_code"],"")
