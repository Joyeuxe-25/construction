from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from django.utils import timezone
from .models import CompanyInvitation
from sites.models import ConstructionSite
class CompanyInvitationSerializer(serializers.ModelSerializer):
    class Meta:model=CompanyInvitation;fields=("id","company","email","invited_by","role","assigned_sites","status","expires_at","created_at","accepted_at");read_only_fields=("id","invited_by","status","expires_at","created_at","accepted_at")
    def validate(self,data):
        request=self.context["request"];company=data["company"]
        if not company.memberships.filter(user=request.user,role="COMPANY_ADMIN",status="ACTIVE").exists():raise serializers.ValidationError({"company":"Only an administrator of this company may invite users."})
        sites=data.get("assigned_sites",[])
        if any(site.company_id!=company.id for site in sites):raise serializers.ValidationError({"assigned_sites":"Every site must belong to the invited company."})
        email=data["email"].strip().lower()
        if CompanyInvitation.objects.filter(company=company,email__iexact=email,status=CompanyInvitation.Status.PENDING,expires_at__gt=timezone.now()).exists():raise serializers.ValidationError({"email":"An active invitation already exists for this company and email."})
        data["email"]=email
        return data
class InvitationAcceptSerializer(serializers.Serializer):
    token=serializers.CharField(write_only=True)
    first_name=serializers.CharField(required=False,allow_blank=True)
    last_name=serializers.CharField(required=False,allow_blank=True)
    password=serializers.CharField(write_only=True,required=False,validators=[validate_password])
