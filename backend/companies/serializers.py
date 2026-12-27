from rest_framework import serializers
from .models import Company,CompanyMembership
class CompanySerializer(serializers.ModelSerializer):
    class Meta:model=Company;fields="__all__";read_only_fields=("id","created_by","created_at","updated_at")
class MembershipSerializer(serializers.ModelSerializer):
    class Meta:model=CompanyMembership;fields=("id","user","company","role","status","date_joined");read_only_fields=("id","date_joined")
    def validate_company(self,value):
        u=self.context["request"].user
        if not CompanyMembership.objects.filter(user=u,company=value,role=CompanyMembership.Role.COMPANY_ADMIN,status="ACTIVE").exists():raise serializers.ValidationError("You must administer this company.")
        return value
