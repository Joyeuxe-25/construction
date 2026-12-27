from django.utils import timezone
from rest_framework import serializers
from .models import Issue,IssueStatusHistory
class IssueSerializer(serializers.ModelSerializer):
    status_change_comments=serializers.CharField(write_only=True,required=False,allow_blank=True)
    class Meta:model=Issue;fields="__all__";read_only_fields=("id","reported_by","reported_at","resolved_at")
    def validate(self,data):
        site=data.get("construction_site",getattr(self.instance,"construction_site",None));company=data.get("company",getattr(self.instance,"company",None))
        if site.company_id!=company.id:raise serializers.ValidationError({"company":"Must match the construction site's company."})
        if data.get("status")==Issue.Status.RESOLVED and not data.get("resolution_notes",getattr(self.instance,"resolution_notes","")):raise serializers.ValidationError({"resolution_notes":"Required when resolving an issue."})
        return data
class IssueStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:model=IssueStatusHistory;fields=("id","issue","previous_status","new_status","changed_by","changed_at","comments");read_only_fields=fields
