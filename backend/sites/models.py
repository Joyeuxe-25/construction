from django.conf import settings
from django.db import models
from companies.models import Company
from companies.models import CompanyMembership

class ConstructionSite(models.Model):
    class Status(models.TextChoices): PLANNED="PLANNED","Planned";ACTIVE="ACTIVE","Active";ON_HOLD="ON_HOLD","On hold";COMPLETED="COMPLETED","Completed";CANCELLED="CANCELLED","Cancelled"
    company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="sites");site_name=models.CharField(max_length=200);project_code=models.CharField(max_length=80,blank=True);description=models.TextField(blank=True);project_type=models.CharField(max_length=100,blank=True);province=models.CharField(max_length=100,blank=True);district=models.CharField(max_length=100,blank=True);sector=models.CharField(max_length=100,blank=True);cell=models.CharField(max_length=100,blank=True);village_or_area=models.CharField(max_length=150,blank=True);site_address=models.TextField(blank=True);latitude=models.DecimalField(max_digits=9,decimal_places=6,null=True,blank=True);longitude=models.DecimalField(max_digits=9,decimal_places=6,null=True,blank=True);start_date=models.DateField(null=True,blank=True);expected_completion_date=models.DateField(null=True,blank=True);actual_completion_date=models.DateField(null=True,blank=True);budget=models.DecimalField(max_digits=16,decimal_places=2,null=True,blank=True);status=models.CharField(max_length=12,choices=Status.choices,default=Status.PLANNED);created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="sites_created");created_at=models.DateTimeField(auto_now_add=True);updated_at=models.DateTimeField(auto_now=True)
    class Meta:constraints=[models.UniqueConstraint(fields=("company","project_code"),condition=~models.Q(project_code=""),name="unique_company_project_code")];indexes=[models.Index(fields=("company","status"))]
    def __str__(self):return self.site_name

class SiteAssignment(models.Model):
    class Status(models.TextChoices): ACTIVE="ACTIVE","Active";INACTIVE="INACTIVE","Inactive"
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="site_assignments");company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="site_assignments");construction_site=models.ForeignKey(ConstructionSite,on_delete=models.PROTECT,related_name="assignments");site_role=models.CharField(max_length=20,choices=CompanyMembership.Role.choices);status=models.CharField(max_length=10,choices=Status.choices,default=Status.ACTIVE);assigned_at=models.DateTimeField(auto_now_add=True)
    class Meta:constraints=[models.UniqueConstraint(fields=("user","construction_site"),name="unique_user_site_assignment")];indexes=[models.Index(fields=("user","status")),models.Index(fields=("company","construction_site","status"))]
    def clean(self):
        from django.core.exceptions import ValidationError
        if self.construction_site_id and self.company_id!=self.construction_site.company_id:raise ValidationError("Assignment company must match site owner.")
        if self.company_id and not CompanyMembership.objects.filter(user_id=self.user_id,company_id=self.company_id,status="ACTIVE").exists():raise ValidationError("User must have active company membership.")
