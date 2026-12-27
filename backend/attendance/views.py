from django.db.models import Q
from rest_framework import viewsets,permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from access import scoped_sites,can_manage_site
from .models import Attendance
from .serializers import AttendanceSerializer
class AttendanceViewSet(viewsets.ModelViewSet):
    serializer_class=AttendanceSerializer;permission_classes=[permissions.IsAuthenticated];filterset_fields={"company":["exact"],"construction_site":["exact"],"worker":["exact"],"attendance_date":["exact","gte","lte"],"status":["exact"]};search_fields=["worker__first_name","worker__last_name"];ordering_fields=["attendance_date","check_in_time"];http_method_names=["get","post","patch","put","head","options"]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return Attendance.objects.none()
        qs=Attendance.objects.select_related("worker","company","construction_site").filter(construction_site__in=scoped_sites(self.request.user)).order_by("-attendance_date","-id")
        if self.request.user.is_superuser:return qs
        admins=self.request.user.company_memberships.filter(role="COMPANY_ADMIN",status="ACTIVE").values("company_id")
        attendance_sites=self.request.user.site_assignments.filter(status="ACTIVE",site_role__in=["CIVIL_ENGINEER","SITE_ENGINEER","SITE_SUPERVISOR"]).values("construction_site_id")
        worker_companies=self.request.user.company_memberships.filter(role="WORKER",status="ACTIVE").values("company_id")
        return qs.filter(Q(company_id__in=admins)|Q(construction_site_id__in=attendance_sites)|Q(worker__account=self.request.user,company_id__in=worker_companies)).distinct()
    def perform_create(self,serializer):
        site=serializer.validated_data["construction_site"]
        if not self.request.user.is_superuser and not can_manage_site(self.request.user,site,["COMPANY_ADMIN","SITE_ENGINEER","SITE_SUPERVISOR"]):self.permission_denied(self.request)
        serializer.save(recorded_by=self.request.user)
    def perform_update(self,serializer):
        if not self.request.user.is_superuser and not can_manage_site(self.request.user,serializer.instance.construction_site,["COMPANY_ADMIN","SITE_ENGINEER","SITE_SUPERVISOR"]):self.permission_denied(self.request)
        serializer.save()
    @action(detail=False,methods=["get"])
    def summary(self,request):
        qs=self.filter_queryset(self.get_queryset());total=qs.count();present=qs.filter(status__in=["PRESENT","LATE"]).count();return Response({"total_records":total,"present_or_late":present,"attendance_percentage":round(present*100/total,2) if total else 0})
