from rest_framework import viewsets,permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from access import scoped_sites,is_company_admin
from .models import ConstructionSite,SiteAssignment
from .serializers import ConstructionSiteSerializer,SiteAssignmentSerializer
from notifications.services import notify
class ConstructionSiteViewSet(viewsets.ModelViewSet):
    serializer_class=ConstructionSiteSerializer;permission_classes=[permissions.IsAuthenticated];filterset_fields=["company","status","district","province"];search_fields=["site_name","project_code","district","sector"];ordering_fields=["site_name","start_date","expected_completion_date","created_at"]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return ConstructionSite.objects.none()
        return scoped_sites(self.request.user).order_by("pk")
    def perform_update(self,serializer):
        if not self.request.user.is_superuser and not is_company_admin(self.request.user,serializer.instance.company_id):self.permission_denied(self.request)
        serializer.save()
    def perform_destroy(self,instance):
        if not self.request.user.is_superuser and not is_company_admin(self.request.user,instance.company_id):self.permission_denied(self.request)
        instance.status=ConstructionSite.Status.CANCELLED;instance.save(update_fields=["status","updated_at"])
    def perform_create(self,serializer):serializer.save(created_by=self.request.user)
class SiteAssignmentViewSet(viewsets.ModelViewSet):
    serializer_class=SiteAssignmentSerializer;permission_classes=[permissions.IsAuthenticated];filterset_fields=["company","construction_site","site_role","status"];http_method_names=["get","post","patch","put","head","options"]
    @action(detail=False,methods=["get"],url_path="mine")
    def mine(self,request):
        """Return only the authenticated user's site assignments."""
        qs=SiteAssignment.objects.select_related("user","company","construction_site").filter(user=request.user).order_by("company__company_name","construction_site__site_name","id")
        return Response(self.get_serializer(qs,many=True).data)
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return SiteAssignment.objects.none()
        qs=SiteAssignment.objects.select_related("user","company","construction_site")
        if self.request.user.is_superuser:return qs
        return qs.filter(company_id__in=self.request.user.company_memberships.filter(status="ACTIVE",role="COMPANY_ADMIN").values("company_id"))
    def perform_create(self,serializer):
        assignment=serializer.save()
        notify(recipient=assignment.user,title="New site assignment",message=f"You were assigned to {assignment.construction_site.site_name}.",notification_type="SITE_ASSIGNMENT",related_object=assignment.construction_site)
