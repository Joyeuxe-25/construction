from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from datetime import date
from io import BytesIO
from openpyxl import load_workbook
from companies.models import Company,CompanyMembership
from sites.models import ConstructionSite,SiteAssignment
from workers.models import Worker
from attendance.models import Attendance
from inventory.models import Material,Inventory
from issues.models import Issue
User=get_user_model()
class DashboardApiTests(APITestCase):
    def test_dashboard_calculates_empty_and_real_site_counts(self):
        u=User.objects.create_user(email="dashboard@example.com",password="Password-897!a");c=Company.objects.create(company_name="Company",created_by=u);CompanyMembership.objects.create(user=u,company=c,role="CIVIL_ENGINEER");s=ConstructionSite.objects.create(company=c,site_name="Site",status="ACTIVE",created_by=u);SiteAssignment.objects.create(user=u,company=c,construction_site=s,site_role="CIVIL_ENGINEER");Worker.objects.create(company=c,assigned_site=s,first_name="One",last_name="Worker",job_title="Mason")
        self.client.force_authenticate(u);res=self.client.get("/api/v1/dashboard/");self.assertEqual(res.status_code,200);self.assertEqual(res.data["accessible_sites"],1);self.assertEqual(res.data["workers"],1);self.assertEqual(res.data["attendance"]["percentage"],0)
        filtered=self.client.get(f"/api/v1/dashboard/?company={c.pk}&site={s.pk}")
        self.assertEqual(filtered.status_code,200);self.assertEqual(filtered.data["accessible_sites"],1)

    def test_worker_dashboard_does_not_expose_site_wide_operational_summaries(self):
        owner=User.objects.create_user(email="dashboard-owner@example.com",password="Password-897!a")
        worker_user=User.objects.create_user(email="dashboard-worker@example.com",password="Password-897!a")
        company=Company.objects.create(company_name="Worker dashboard",created_by=owner)
        CompanyMembership.objects.create(user=worker_user,company=company,role="WORKER")
        site=ConstructionSite.objects.create(company=company,site_name="Worker dashboard site",created_by=owner)
        SiteAssignment.objects.create(user=worker_user,company=company,construction_site=site,site_role="WORKER")
        own=Worker.objects.create(company=company,assigned_site=site,account=worker_user,first_name="Personal",last_name="Worker",job_title="Mason")
        Worker.objects.create(company=company,assigned_site=site,first_name="Other",last_name="Worker",job_title="Mason")
        Attendance.objects.create(worker=own,company=company,construction_site=site,attendance_date=date(2026,12,20),recorded_by=owner)
        material=Material.objects.create(name="Dashboard cement",unit_of_measurement="BAG")
        Inventory.objects.create(material=material,company=company,site=site,current_quantity=0,minimum_stock_level=5)
        Issue.objects.create(company=company,construction_site=site,title="Private site issue",description="Private details",category="QUALITY",reported_by=owner)
        self.client.force_authenticate(worker_user)
        response=self.client.get("/api/v1/dashboard/")
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.data["workers"],1)
        self.assertEqual(response.data["attendance"]["records"],1)
        self.assertEqual(response.data["low_stock_materials"],[])
        self.assertEqual(response.data["open_issues"],0)

class ReportExportApiTests(APITestCase):
    def setUp(self):
        self.user=User.objects.create_user(email="reports-admin@example.com",password="Password-897!a");self.company=Company.objects.create(company_name="Reports Co",created_by=self.user);CompanyMembership.objects.create(user=self.user,company=self.company,role="COMPANY_ADMIN");self.site=ConstructionSite.objects.create(company=self.company,site_name="Reports Site",created_by=self.user);self.worker=Worker.objects.create(company=self.company,assigned_site=self.site,first_name="Report",last_name="Worker",job_title="Mason");SiteAssignment.objects.create(user=self.user,company=self.company,construction_site=self.site,site_role="COMPANY_ADMIN");Attendance.objects.create(worker=self.worker,company=self.company,construction_site=self.site,attendance_date=date(2026,12,10),status="PRESENT",recorded_by=self.user);self.client.force_authenticate(self.user)
    @staticmethod
    def body(response):return b"".join(response.streaming_content) if response.streaming else response.content
    def test_csv_export_applies_status_and_date_filters(self):
        response=self.client.get("/api/v1/reports/attendance/export/?format=csv&status=PRESENT&start_date=2026-12-01&end_date=2026-12-31");self.assertEqual(response.status_code,200);body=self.body(response);self.assertIn(b"Report Worker",body);self.assertIn(b"Reports Co",body)
    def test_excel_export_is_valid_xlsx(self):
        response=self.client.get("/api/v1/reports/attendance/export/?format=xlsx");self.assertEqual(response.status_code,200);self.assertEqual(response["Content-Type"],"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet");book=load_workbook(BytesIO(self.body(response)),read_only=True);self.assertEqual(book.active.cell(6,1).value,"Worker")
    def test_pdf_export_is_valid_pdf(self):
        response=self.client.get("/api/v1/reports/attendance/export/?format=pdf");self.assertEqual(response.status_code,200);self.assertTrue(self.body(response).startswith(b"%PDF-"))
    def test_empty_report_is_exportable(self):
        response=self.client.get("/api/v1/reports/issues/export/?format=csv");self.assertEqual(response.status_code,200);self.assertIn(b"Title",self.body(response))
    def test_other_company_site_filter_cannot_leak_records(self):
        outsider=User.objects.create_user(email="outsider@example.com",password="Password-897!a");other=Company.objects.create(company_name="Private Co",created_by=outsider);CompanyMembership.objects.create(user=outsider,company=other,role="COMPANY_ADMIN");secret_site=ConstructionSite.objects.create(company=other,site_name="Private Site",created_by=outsider);self.client.force_authenticate(outsider);self.assertEqual(self.client.get(f"/api/v1/reports/sites/export/?format=csv&site={self.site.pk}").status_code,200);self.assertNotIn(b"Reports Site",self.body(self.client.get(f"/api/v1/reports/sites/export/?format=csv&site={self.site.pk}")))
