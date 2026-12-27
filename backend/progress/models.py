from django.conf import settings
from django.db import models
from django.db.models import Q
from sites.models import ConstructionSite
class ConstructionProgress(models.Model):
    class Stage(models.TextChoices): SITE_PREPARATION="SITE_PREPARATION","Site preparation";FOUNDATION="FOUNDATION","Foundation";STRUCTURE="STRUCTURE","Structure";ROOFING="ROOFING","Roofing";ELECTRICAL="ELECTRICAL","Electrical";PLUMBING="PLUMBING","Plumbing";FINISHING="FINISHING","Finishing"
    construction_site=models.ForeignKey(ConstructionSite,on_delete=models.PROTECT,related_name="progress_updates");stage=models.CharField(max_length=24,choices=Stage.choices);description=models.TextField(blank=True);completion_percentage=models.DecimalField(max_digits=5,decimal_places=2);update_date=models.DateField();updated_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="progress_updates");notes=models.TextField(blank=True);created_at=models.DateTimeField(auto_now_add=True)
    class Meta:constraints=[models.CheckConstraint(condition=Q(completion_percentage__gte=0,completion_percentage__lte=100),name="progress_percent_between_0_100")];ordering=("-update_date","-id")
