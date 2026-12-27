from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from rest_framework import viewsets,permissions
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from access import scoped_sites_for_roles,active_memberships,can_manage_site
from .models import Inspection,InspectionStatusHistory
from .serializers import InspectionSerializer,InspectionStatusHistorySerializer
from notifications.services import notify
class InspectionViewSet(viewsets.ModelViewSet):
    serializer_class=InspectionSerializer;permission_classes=[permissions.IsAuthenticated];filterset_fields=["company","construction_site","inspection_status","inspector","requested_date"];search_fields=["inspection_type","findings"];ordering_fields=["requested_date","scheduled_date","created_at"];http_method_names=["get","post","patch","put","head","options"]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return Inspection.objects.none()
        user=self.request.user
        engineer_sites=scoped_sites_for_roles(user,["CIVIL_ENGINEER","SITE_ENGINEER"])
        inspector_companies=active_memberships(user).filter(role="INSPECTOR").values("company_id")
        return Inspection.objects.select_related("company","construction_site","requested_by","inspector").filter(Q(construction_site__in=engineer_sites)|Q(inspector=user,company_id__in=inspector_companies)).distinct()
    def perform_create(self,serializer):
        site=serializer.validated_data["construction_site"]
        if not self.request.user.is_superuser and not can_manage_site(self.request.user,site,["COMPANY_ADMIN","CIVIL_ENGINEER","SITE_ENGINEER"]):self.permission_denied(self.request)
        inspection=serializer.save(requested_by=self.request.user)
        if inspection.inspector:notify(recipient=inspection.inspector,title="Inspection assigned",message=f"{inspection.inspection_type} inspection requested at {inspection.construction_site.site_name}.",notification_type="INSPECTION",related_object=inspection)
    @transaction.atomic
    def perform_update(self,serializer):
        obj=serializer.instance;role_ok=self.request.user.is_superuser or can_manage_site(self.request.user,obj.construction_site,["COMPANY_ADMIN","INSPECTOR"])
        if not role_ok:self.permission_denied(self.request)
        data=dict(serializer.validated_data)
        old_status=obj.inspection_status
        is_admin=self.request.user.is_superuser or self.request.user.company_memberships.filter(company=obj.company,role="COMPANY_ADMIN",status="ACTIVE").exists()
        if not is_admin:
            if obj.inspector_id!=self.request.user.id:self.permission_denied(self.request)
            if set(data)-{"inspection_status","findings","comments"}:raise ValidationError({"detail":"Inspectors may update only findings, comments, and inspection decision status."})
        if data.get("inspection_status") in [Inspection.Status.APPROVED,Inspection.Status.REJECTED,Inspection.Status.CHANGES_REQUIRED]:data["decision_date"]=timezone.localdate()
        inspection=serializer.save(**data)
        if inspection.inspection_status!=old_status:
            InspectionStatusHistory.objects.create(inspection=inspection,previous_status=old_status,new_status=inspection.inspection_status,changed_by=self.request.user,findings=inspection.findings,comments=inspection.comments)
            notify(recipient=inspection.requested_by,title="Inspection status updated",message=f"Inspection {inspection.inspection_type}: {inspection.inspection_status}.",notification_type="INSPECTION",related_object=inspection)
    @action(detail=True,methods=["get"],url_path="history")
    def history(self,request,pk=None):
        inspection=self.get_object();rows=inspection.status_history.select_related("changed_by");return Response(InspectionStatusHistorySerializer(rows,many=True).data)

class InspectionHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=InspectionStatusHistorySerializer;permission_classes=[permissions.IsAuthenticated]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return InspectionStatusHistory.objects.none()
        user=self.request.user
        engineer_sites=scoped_sites_for_roles(user,["CIVIL_ENGINEER","SITE_ENGINEER"])
        inspector_companies=active_memberships(user).filter(role="INSPECTOR").values("company_id")
        return InspectionStatusHistory.objects.select_related("inspection","changed_by").filter(Q(inspection__construction_site__in=engineer_sites)|Q(inspection__inspector=user,inspection__company_id__in=inspector_companies)).distinct()
