from django.utils import timezone
from rest_framework import serializers
from .models import Issue,IssueStatusHistory
class IssueSerializer(serializers.ModelSerializer):
    status_change_comments=serializers.CharField(write_only=True,required=False,allow_blank=True)
    class Meta:model=Issue;fields="__all__";read_only_fields=("id","reported_by","reported_at","resolved_at")
    def validate(self,data):
        site=data.get("construction_site",getattr(self.instance,"construction_site",None));company=data.get("company",getattr(self.instance,"company",None))
        if site.company_id!=company.id:raise serializers.ValidationError({"company":"Must match the construction site's company."})
        assigned_to=data.get("assigned_to",getattr(self.instance,"assigned_to",None))
        if assigned_to and not (assigned_to.company_memberships.filter(company=company,status="ACTIVE").exists() or assigned_to.site_assignments.filter(company=company,construction_site=site,status="ACTIVE").exists()):raise serializers.ValidationError({"assigned_to":"The assignee must have an active membership or site assignment in this company."})
        if data.get("status")==Issue.Status.RESOLVED and not data.get("resolution_notes",getattr(self.instance,"resolution_notes","")):raise serializers.ValidationError({"resolution_notes":"Required when resolving an issue."})
        return data
class IssueStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:model=IssueStatusHistory;fields=("id","issue","previous_status","new_status","changed_by","changed_at","comments");read_only_fields=fields
