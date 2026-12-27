from django.db import transaction
from rest_framework import viewsets,permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from access import company_ids,is_company_admin
from .models import Company,CompanyMembership
from .serializers import CompanySerializer,MembershipSerializer

class CompanyViewSet(viewsets.ModelViewSet):
    serializer_class=CompanySerializer;permission_classes=[permissions.IsAuthenticated]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return Company.objects.none()
        qs=Company.objects.filter(id__in=company_ids(self.request.user)).distinct().order_by("pk")
        return qs if self.request.user.is_superuser else qs
    def perform_create(self,serializer):
        with transaction.atomic():
            company=serializer.save(created_by=self.request.user)
            CompanyMembership.objects.create(user=self.request.user,company=company,role=CompanyMembership.Role.COMPANY_ADMIN)
    def get_object(self):
        obj=super().get_object()
        if not (self.request.user.is_superuser or is_company_admin(self.request.user,obj.pk)) and self.action in ("update","partial_update","destroy","deactivate"):self.permission_denied(self.request)
        return obj
    @action(detail=True,methods=["post"])
    def deactivate(self,request,pk=None):
        company=self.get_object();company.status=Company.Status.INACTIVE;company.save(update_fields=["status","updated_at"]);return Response(self.get_serializer(company).data)

class MembershipViewSet(viewsets.ModelViewSet):
    serializer_class=MembershipSerializer;permission_classes=[permissions.IsAuthenticated];http_method_names=["get","post","patch","put","head","options"]
    @action(detail=False,methods=["get"],url_path="mine")
    def mine(self,request):
        """Return only the authenticated user's memberships across companies."""
        qs=CompanyMembership.objects.select_related("user","company").filter(user=request.user).order_by("company__company_name","id")
        return Response(self.get_serializer(qs,many=True).data)
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return CompanyMembership.objects.none()
        qs=CompanyMembership.objects.select_related("user","company").filter(company_id__in=company_ids(self.request.user))
        if self.request.user.is_superuser:return qs
        return qs.filter(company__memberships__user=self.request.user,company__memberships__role="COMPANY_ADMIN",company__memberships__status="ACTIVE").distinct()
    def perform_create(self,serializer):
        company=serializer.validated_data["company"]
        if not is_company_admin(self.request.user,company.pk):self.permission_denied(self.request)
        serializer.save()
