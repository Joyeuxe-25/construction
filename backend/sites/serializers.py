from rest_framework import serializers
from .models import ConstructionSite,SiteAssignment
from access import is_company_admin
class ConstructionSiteSerializer(serializers.ModelSerializer):
    project_code=serializers.CharField(required=False,allow_blank=True)
    class Meta:model=ConstructionSite;fields="__all__";read_only_fields=("id","created_by","created_at","updated_at");extra_kwargs={"project_code":{"required":False,"allow_blank":True}};validators=[]
    def validate(self,attrs):
        company=attrs.get("company",getattr(self.instance,"company",None));project_code=attrs.get("project_code",getattr(self.instance,"project_code",""))
        if company and project_code:
            queryset=ConstructionSite.objects.filter(company=company,project_code=project_code)
            if self.instance:queryset=queryset.exclude(pk=self.instance.pk)
            if queryset.exists():raise serializers.ValidationError({"project_code":"This project code is already used by this company."})
        return attrs
    def validate_company(self,company):
        if not is_company_admin(self.context["request"].user,company.pk):raise serializers.ValidationError("You must administer this company to manage its sites.")
        return company
class SiteAssignmentSerializer(serializers.ModelSerializer):
    class Meta:model=SiteAssignment;fields=("id","user","company","construction_site","site_role","status","assigned_at");read_only_fields=("id","assigned_at")
    def validate(self,attrs):
        company=attrs.get("company",getattr(self.instance,"company",None));site=attrs.get("construction_site",getattr(self.instance,"construction_site",None));user=attrs.get("user",getattr(self.instance,"user",None))
        if not is_company_admin(self.context["request"].user,company.pk):raise serializers.ValidationError("You must administer this company.")
        if site.company_id!=company.pk:raise serializers.ValidationError({"construction_site":"Site must belong to the selected company."})
        if not company.memberships.filter(user=user,status="ACTIVE").exists():raise serializers.ValidationError({"user":"User needs active membership in this company."})
        return attrs
