from django.conf import settings
from django.db import models
from companies.models import Company
from sites.models import ConstructionSite
class Worker(models.Model):
    class Status(models.TextChoices): ACTIVE="ACTIVE","Active";INACTIVE="INACTIVE","Inactive";ON_LEAVE="ON_LEAVE","On leave"
    company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="workers");assigned_site=models.ForeignKey(ConstructionSite,on_delete=models.PROTECT,related_name="workers",null=True,blank=True);account=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.SET_NULL,related_name="worker_profiles",null=True,blank=True);first_name=models.CharField(max_length=100);last_name=models.CharField(max_length=100);phone_number=models.CharField(max_length=32,blank=True);national_id_reference=models.CharField(max_length=120,blank=True);job_title=models.CharField(max_length=120);employment_type=models.CharField(max_length=40,blank=True);daily_rate=models.DecimalField(max_digits=12,decimal_places=2,null=True,blank=True);employment_status=models.CharField(max_length=10,choices=Status.choices,default=Status.ACTIVE);date_joined=models.DateField(null=True,blank=True);created_at=models.DateTimeField(auto_now_add=True);updated_at=models.DateTimeField(auto_now=True)
    class Meta:indexes=[models.Index(fields=("company","assigned_site","employment_status"))]
