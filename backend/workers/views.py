from django.db.models import Q
from rest_framework import viewsets,permissions
from rest_framework.response import Response
from access import company_ids,is_company_admin,can_manage_site
from .models import Worker
from .serializers import WorkerSerializer
class WorkerViewSet(viewsets.ModelViewSet):
    serializer_class=WorkerSerializer;permission_classes=[permissions.IsAuthenticated];filterset_fields=["company","assigned_site","employment_status","job_title"];search_fields=["first_name","last_name","job_title"]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return Worker.objects.none()
        qs=Worker.objects.select_related("company","assigned_site","account").filter(company_id__in=company_ids(self.request.user)).order_by("last_name","first_name","id")
        if self.request.user.is_superuser:return qs
        admins=self.request.user.company_memberships.filter(role="COMPANY_ADMIN",status="ACTIVE").values("company_id")
        managed_sites=self.request.user.site_assignments.filter(status="ACTIVE",site_role__in=["CIVIL_ENGINEER","SITE_ENGINEER","SITE_SUPERVISOR"]).values("construction_site_id")
        worker_companies=self.request.user.company_memberships.filter(role="WORKER",status="ACTIVE").values("company_id")
        return qs.filter(Q(company_id__in=admins)|Q(assigned_site_id__in=managed_sites)|Q(account=self.request.user,company_id__in=worker_companies)).distinct()
    def perform_create(self,serializer):
        company=serializer.validated_data["company"];site=serializer.validated_data.get("assigned_site")
        allowed=is_company_admin(self.request.user,company.id) or (site and can_manage_site(self.request.user,site,["SITE_ENGINEER","SITE_SUPERVISOR"]))
        if not (self.request.user.is_superuser or allowed):self.permission_denied(self.request)
        serializer.save()
    def perform_update(self,serializer):
        site=serializer.validated_data.get("assigned_site",serializer.instance.assigned_site)
        allowed=is_company_admin(self.request.user,serializer.instance.company_id) or (site and can_manage_site(self.request.user,site,["SITE_ENGINEER","SITE_SUPERVISOR"]))
        if not (self.request.user.is_superuser or allowed):self.permission_denied(self.request)
        serializer.save()
    def destroy(self,request,*args,**kwargs):
        worker=self.get_object()
        if not request.user.is_superuser and not is_company_admin(request.user,worker.company_id):self.permission_denied(request)
        worker.employment_status=Worker.Status.INACTIVE;worker.save(update_fields=["employment_status","updated_at"]);return Response(status=204)
