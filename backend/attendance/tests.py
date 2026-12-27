from datetime import date
from django.contrib.auth import get_user_model
from django.db import IntegrityError,transaction
from django.test import TestCase
from companies.models import Company
from sites.models import ConstructionSite
from workers.models import Worker
from .models import Attendance
User=get_user_model()
class AttendanceModelTests(TestCase):
    def test_duplicate_daily_attendance_is_rejected(self):
        u=User.objects.create_user(email="attendance@example.com",password="Password-897!a");c=Company.objects.create(company_name="Company",created_by=u);s=ConstructionSite.objects.create(company=c,site_name="Site",created_by=u);w=Worker.objects.create(company=c,assigned_site=s,first_name="W",last_name="One",job_title="Mason");Attendance.objects.create(worker=w,company=c,construction_site=s,attendance_date=date.today(),recorded_by=u)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():Attendance.objects.create(worker=w,company=c,construction_site=s,attendance_date=date.today(),recorded_by=u)
