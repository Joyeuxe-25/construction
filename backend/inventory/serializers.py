from rest_framework import serializers
from .models import Material,Inventory,InventoryTransaction
class MaterialSerializer(serializers.ModelSerializer):
    class Meta:model=Material;fields="__all__"
class InventorySerializer(serializers.ModelSerializer):
    material_name=serializers.CharField(source="material.name",read_only=True)
    class Meta:model=Inventory;fields="__all__";read_only_fields=("id","current_quantity","updated_at")
    def validate(self,data):
        site=data.get("site",getattr(self.instance,"site",None));company=data.get("company",getattr(self.instance,"company",None))
        if site and company and site.company_id!=company.id:raise serializers.ValidationError({"company":"Must match site owner."})
        return data
class InventoryTransactionSerializer(serializers.ModelSerializer):
    class Meta:model=InventoryTransaction;fields="__all__";read_only_fields=("id","recorded_by","created_at")
