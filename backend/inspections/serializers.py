from rest_framework import serializers
from .models import Inspection,InspectionStatusHistory
class InspectionSerializer(serializers.ModelSerializer):
    class Meta:model=Inspection;fields="__all__";read_only_fields=("id","requested_by","created_at","updated_at")
    def validate(self,data):
        site=data.get("construction_site",getattr(self.instance,"construction_site",None));company=data.get("company",getattr(self.instance,"company",None));inspector=data.get("inspector",getattr(self.instance,"inspector",None))
        if site.company_id!=company.id:raise serializers.ValidationError({"company":"Must match site owner."})
        if inspector and not inspector.company_memberships.filter(company=company,role="INSPECTOR",status="ACTIVE").exists():raise serializers.ValidationError({"inspector":"Inspector needs an active inspector membership in this company."})
        return data
class InspectionStatusHistorySerializer(serializers.ModelSerializer):
    class Meta:model=InspectionStatusHistory;fields=("id","inspection","previous_status","new_status","changed_by","changed_at","findings","comments");read_only_fields=fields
