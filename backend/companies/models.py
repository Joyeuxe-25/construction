from django.conf import settings
from django.db import models
from django.utils import timezone
from datetime import timedelta
import secrets
import hashlib
class Company(models.Model):
    class Status(models.TextChoices): ACTIVE="ACTIVE","Active";INACTIVE="INACTIVE","Inactive"
    company_name=models.CharField(max_length=200);registration_number=models.CharField(max_length=100,blank=True);email=models.EmailField(blank=True);phone_number=models.CharField(max_length=32,blank=True);address=models.TextField(blank=True);district=models.CharField(max_length=100,blank=True);province=models.CharField(max_length=100,blank=True);logo=models.ImageField(upload_to="companies/%Y/%m/",blank=True,null=True);description=models.TextField(blank=True);status=models.CharField(max_length=10,choices=Status.choices,default=Status.ACTIVE);created_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="companies_created");created_at=models.DateTimeField(auto_now_add=True);updated_at=models.DateTimeField(auto_now=True)
    def __str__(self):return self.company_name
class CompanyMembership(models.Model):
    class Role(models.TextChoices): COMPANY_ADMIN="COMPANY_ADMIN","Company administrator";CIVIL_ENGINEER="CIVIL_ENGINEER","Civil engineer";SITE_ENGINEER="SITE_ENGINEER","Site engineer";SITE_SUPERVISOR="SITE_SUPERVISOR","Site supervisor";STOREKEEPER="STOREKEEPER","Storekeeper";WORKER="WORKER","Worker";INSPECTOR="INSPECTOR","Inspector"
    class Status(models.TextChoices): ACTIVE="ACTIVE","Active";INACTIVE="INACTIVE","Inactive";INVITED="INVITED","Invited"
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="company_memberships");company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="memberships");role=models.CharField(max_length=20,choices=Role.choices);status=models.CharField(max_length=10,choices=Status.choices,default=Status.ACTIVE);date_joined=models.DateTimeField(auto_now_add=True)
    class Meta: constraints=[models.UniqueConstraint(fields=("user","company"),name="unique_user_company_membership")];indexes=[models.Index(fields=("company","status","role"))]

def invitation_expiry():return timezone.now()+timedelta(days=7)
def invitation_token_hash():return hashlib.sha256(secrets.token_bytes(32)).hexdigest()
class CompanyInvitation(models.Model):
    class Status(models.TextChoices): PENDING="PENDING","Pending";ACCEPTED="ACCEPTED","Accepted";EXPIRED="EXPIRED","Expired";CANCELLED="CANCELLED","Cancelled"
    company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="invitations");email=models.EmailField();invited_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="company_invitations_sent");role=models.CharField(max_length=20,choices=CompanyMembership.Role.choices);assigned_sites=models.ManyToManyField("sites.ConstructionSite",blank=True,related_name="invitations");token_hash=models.CharField(max_length=64,unique=True,default=invitation_token_hash,editable=False);status=models.CharField(max_length=10,choices=Status.choices,default=Status.PENDING);expires_at=models.DateTimeField(default=invitation_expiry);created_at=models.DateTimeField(auto_now_add=True);accepted_at=models.DateTimeField(null=True,blank=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=("company","email"),condition=models.Q(status="PENDING"),name="one_pending_invitation_company_email")]
        indexes=[models.Index(fields=("company","status","expires_at"))]
    def __str__(self):return f"{self.email} → {self.company} ({self.status})"
