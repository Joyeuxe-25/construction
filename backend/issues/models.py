from django.conf import settings
from django.db import models
from companies.models import Company
from sites.models import ConstructionSite
class Issue(models.Model):
    class Priority(models.TextChoices): LOW="LOW","Low";MEDIUM="MEDIUM","Medium";HIGH="HIGH","High";CRITICAL="CRITICAL","Critical"
    class Status(models.TextChoices): OPEN="OPEN","Open";IN_PROGRESS="IN_PROGRESS","In progress";RESOLVED="RESOLVED","Resolved";CLOSED="CLOSED","Closed"
    company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="issues");construction_site=models.ForeignKey(ConstructionSite,on_delete=models.PROTECT,related_name="issues");title=models.CharField(max_length=200);description=models.TextField();category=models.CharField(max_length=80);priority=models.CharField(max_length=10,choices=Priority.choices,default=Priority.MEDIUM);status=models.CharField(max_length=12,choices=Status.choices,default=Status.OPEN);reported_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="issues_reported");assigned_to=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="issues_assigned",null=True,blank=True);reported_at=models.DateTimeField(auto_now_add=True);resolved_at=models.DateTimeField(null=True,blank=True);resolution_notes=models.TextField(blank=True)
    class Meta:indexes=[models.Index(fields=("company","construction_site","status","priority"))]

class IssueStatusHistory(models.Model):
    issue=models.ForeignKey(Issue,on_delete=models.PROTECT,related_name="status_history");previous_status=models.CharField(max_length=12,choices=Issue.Status.choices,blank=True);new_status=models.CharField(max_length=12,choices=Issue.Status.choices);changed_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="issue_status_changes");changed_at=models.DateTimeField(auto_now_add=True);comments=models.TextField(blank=True)
    class Meta:ordering=("changed_at","id");indexes=[models.Index(fields=("issue","changed_at"))]
