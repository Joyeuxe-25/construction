from rest_framework import serializers
from .models import ConstructionProgress
class ConstructionProgressSerializer(serializers.ModelSerializer):
    class Meta:model=ConstructionProgress;fields="__all__";read_only_fields=("id","updated_by","created_at")
    def validate_completion_percentage(self,value):
        if value<0 or value>100:raise serializers.ValidationError("Completion must be between 0 and 100.")
        return value
