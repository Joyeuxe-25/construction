from rest_framework import serializers
from .models import Company,CompanyMembership
class CompanySerializer(serializers.ModelSerializer):
    class Meta:model=Company;fields="__all__";read_only_fields=("id","created_by","created_at","updated_at")
class MembershipSerializer(serializers.ModelSerializer):
    user_email=serializers.EmailField(source="user.email",read_only=True)
    user_name=serializers.SerializerMethodField()
    class Meta:model=CompanyMembership;fields=("id","user","user_email","user_name","company","role","status","date_joined");read_only_fields=("id","user_email","user_name","date_joined")
    def get_user_name(self,obj):return " ".join(x for x in (obj.user.first_name,obj.user.last_name) if x).strip()
    def validate_company(self,value):
        u=self.context["request"].user
        if not CompanyMembership.objects.filter(user=u,company=value,role=CompanyMembership.Role.COMPANY_ADMIN,status="ACTIVE").exists():raise serializers.ValidationError("You must administer this company.")
        return value
