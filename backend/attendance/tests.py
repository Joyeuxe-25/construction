from datetime import date
from django.contrib.auth import get_user_model
from django.db import IntegrityError,transaction
from django.test import TestCase
from companies.models import Company
from sites.models import ConstructionSite
from workers.models import Worker
from .models import Attendance
from rest_framework.test import APITestCase
from companies.models import CompanyMembership
from sites.models import SiteAssignment
User=get_user_model()
class AttendanceModelTests(TestCase):
    def test_duplicate_daily_attendance_is_rejected(self):
        u=User.objects.create_user(email="attendance@example.com",password="Password-897!a");c=Company.objects.create(company_name="Company",created_by=u);s=ConstructionSite.objects.create(company=c,site_name="Site",created_by=u);w=Worker.objects.create(company=c,assigned_site=s,first_name="W",last_name="One",job_title="Mason");Attendance.objects.create(worker=w,company=c,construction_site=s,attendance_date=date.today(),recorded_by=u)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():Attendance.objects.create(worker=w,company=c,construction_site=s,attendance_date=date.today(),recorded_by=u)

class AttendanceApiFilterTests(APITestCase):
    def test_date_range_filters_match_frontend_query_contract(self):
        user=User.objects.create_user(email="attendance-filter@example.com",password="Password-897!a")
        company=Company.objects.create(company_name="Attendance Filter",created_by=user)
        CompanyMembership.objects.create(user=user,company=company,role="COMPANY_ADMIN")
        site=ConstructionSite.objects.create(company=company,site_name="Filter Site",created_by=user)
        worker=Worker.objects.create(company=company,assigned_site=site,first_name="Filter",last_name="Worker",job_title="Mason")
        Attendance.objects.create(worker=worker,company=company,construction_site=site,attendance_date=date(2026,12,10),recorded_by=user)
        Attendance.objects.create(worker=worker,company=company,construction_site=site,attendance_date=date(2026,12,20),recorded_by=user)
        self.client.force_authenticate(user)
        response=self.client.get("/api/v1/attendance/?attendance_date__gte=2026-12-15&attendance_date__lte=2026-12-25")
        self.assertEqual(response.status_code,200)
        rows=response.data["results"] if isinstance(response.data,dict) else response.data
        self.assertEqual([row["attendance_date"] for row in rows],["2026-12-20"])

    def test_worker_membership_does_not_hide_engineer_company_attendance(self):
        user=User.objects.create_user(email="mixed-role@example.com",password="Password-897!a")
        owner=User.objects.create_user(email="mixed-owner@example.com",password="Password-897!a")
        engineer_company=Company.objects.create(company_name="Engineer company",created_by=owner)
        worker_company=Company.objects.create(company_name="Worker company",created_by=owner)
        engineer_site=ConstructionSite.objects.create(company=engineer_company,site_name="Engineer site",created_by=owner)
        worker_site=ConstructionSite.objects.create(company=worker_company,site_name="Worker site",created_by=owner)
        CompanyMembership.objects.create(user=user,company=engineer_company,role="CIVIL_ENGINEER")
        CompanyMembership.objects.create(user=user,company=worker_company,role="WORKER")
        SiteAssignment.objects.create(user=user,company=engineer_company,construction_site=engineer_site,site_role="CIVIL_ENGINEER")
        SiteAssignment.objects.create(user=user,company=worker_company,construction_site=worker_site,site_role="WORKER")
        engineer_worker=Worker.objects.create(company=engineer_company,assigned_site=engineer_site,first_name="Site",last_name="Worker",job_title="Mason")
        own_worker=Worker.objects.create(company=worker_company,assigned_site=worker_site,account=user,first_name="Personal",last_name="Worker",job_title="Mason")
        Attendance.objects.create(worker=engineer_worker,company=engineer_company,construction_site=engineer_site,attendance_date=date(2026,12,10),recorded_by=owner)
        Attendance.objects.create(worker=own_worker,company=worker_company,construction_site=worker_site,attendance_date=date(2026,12,11),recorded_by=owner)
        self.client.force_authenticate(user)
        response=self.client.get("/api/v1/attendance/")
        self.assertEqual(response.status_code,200)
        rows=response.data["results"] if isinstance(response.data,dict) else response.data
        self.assertEqual({row["id"] for row in rows},{own_worker.attendance_records.first().pk,engineer_worker.attendance_records.first().pk})
