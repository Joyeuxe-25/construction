from rest_framework import serializers
from .models import Worker
class WorkerSerializer(serializers.ModelSerializer):
    class Meta:model=Worker;fields="__all__";read_only_fields=("id","created_at","updated_at")
    def validate(self,data):
        company=data.get("company",getattr(self.instance,"company",None));site=data.get("assigned_site",getattr(self.instance,"assigned_site",None))
        if site and site.company_id!=company.id:raise serializers.ValidationError({"assigned_site":"Site belongs to another company."})
        return data
    def to_representation(self,instance):
        data=super().to_representation(instance);user=self.context["request"].user
        if not user.is_superuser and not user.company_memberships.filter(company=instance.company,role="COMPANY_ADMIN",status="ACTIVE").exists():data.pop("national_id_reference",None)
        return data
