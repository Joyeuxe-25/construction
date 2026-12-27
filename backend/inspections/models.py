from django.conf import settings
from django.db import models
from companies.models import Company
from sites.models import ConstructionSite
class Inspection(models.Model):
    class Status(models.TextChoices): REQUESTED="REQUESTED","Requested";SCHEDULED="SCHEDULED","Scheduled";IN_PROGRESS="IN_PROGRESS","In progress";APPROVED="APPROVED","Approved";REJECTED="REJECTED","Rejected";CHANGES_REQUIRED="CHANGES_REQUIRED","Changes required"
    company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="inspections");construction_site=models.ForeignKey(ConstructionSite,on_delete=models.PROTECT,related_name="inspections");inspection_type=models.CharField(max_length=120);requested_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="inspections_requested");inspector=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="inspections_assigned",null=True,blank=True);requested_date=models.DateField();scheduled_date=models.DateField(null=True,blank=True);inspection_status=models.CharField(max_length=20,choices=Status.choices,default=Status.REQUESTED);findings=models.TextField(blank=True);comments=models.TextField(blank=True);decision_date=models.DateField(null=True,blank=True);created_at=models.DateTimeField(auto_now_add=True);updated_at=models.DateTimeField(auto_now=True)
    class Meta:indexes=[models.Index(fields=("company","construction_site","inspection_status"))]

class InspectionStatusHistory(models.Model):
    inspection=models.ForeignKey(Inspection,on_delete=models.PROTECT,related_name="status_history");previous_status=models.CharField(max_length=20,choices=Inspection.Status.choices,blank=True);new_status=models.CharField(max_length=20,choices=Inspection.Status.choices);changed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="inspection_status_changes");changed_at=models.DateTimeField(auto_now_add=True);findings=models.TextField(blank=True);comments=models.TextField(blank=True)
    class Meta:ordering=("changed_at","id");indexes=[models.Index(fields=("inspection","changed_at"))]
