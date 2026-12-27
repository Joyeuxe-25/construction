from django.conf import settings
from django.db import models
from django.db.models import Q
from companies.models import Company
from sites.models import ConstructionSite
from workers.models import Worker
class Attendance(models.Model):
    class Status(models.TextChoices): PRESENT="PRESENT","Present";ABSENT="ABSENT","Absent";LATE="LATE","Late";HALF_DAY="HALF_DAY","Half day";ON_LEAVE="ON_LEAVE","On leave"
    worker=models.ForeignKey(Worker,on_delete=models.PROTECT,related_name="attendance_records");company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="attendance_records");construction_site=models.ForeignKey(ConstructionSite,on_delete=models.PROTECT,related_name="attendance_records");attendance_date=models.DateField();check_in_time=models.TimeField(null=True,blank=True);check_out_time=models.TimeField(null=True,blank=True);status=models.CharField(max_length=10,choices=Status.choices,default=Status.PRESENT);recorded_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="attendance_recorded");notes=models.TextField(blank=True);created_at=models.DateTimeField(auto_now_add=True);updated_at=models.DateTimeField(auto_now=True)
    class Meta:constraints=[models.UniqueConstraint(fields=("worker","construction_site","attendance_date"),name="unique_worker_site_attendance_date"),models.CheckConstraint(condition=Q(check_out_time__isnull=True)|Q(check_in_time__isnull=True)|Q(check_out_time__gte=models.F("check_in_time")),name="attendance_checkout_after_checkin")];indexes=[models.Index(fields=("company","construction_site","attendance_date"))]
