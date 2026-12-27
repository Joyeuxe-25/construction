from rest_framework import viewsets,permissions
from access import scoped_sites_for_roles,can_manage_site
from .models import ConstructionProgress
from .serializers import ConstructionProgressSerializer
from notifications.services import notify
class ProgressViewSet(viewsets.ModelViewSet):
    serializer_class=ConstructionProgressSerializer;permission_classes=[permissions.IsAuthenticated];filterset_fields=["construction_site","stage","update_date"];ordering_fields=["update_date","completion_percentage"];http_method_names=["get","post","patch","put","head","options"]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return ConstructionProgress.objects.none()
        return ConstructionProgress.objects.select_related("construction_site").filter(construction_site__in=scoped_sites_for_roles(self.request.user,["CIVIL_ENGINEER","SITE_ENGINEER","SITE_SUPERVISOR"]))
    def _may_write(self,site):return self.request.user.is_superuser or can_manage_site(self.request.user,site,["COMPANY_ADMIN","SITE_ENGINEER","SITE_SUPERVISOR"])
    def perform_create(self,serializer):
        site=serializer.validated_data["construction_site"]
        if not self._may_write(site):self.permission_denied(self.request)
        update=serializer.save(updated_by=self.request.user)
        if update.completion_percentage>=100:self._notify_completion(update)
    def perform_update(self,serializer):
        if not self._may_write(serializer.instance.construction_site):self.permission_denied(self.request)
        previous=serializer.instance.completion_percentage;update=serializer.save(updated_by=self.request.user)
        if update.completion_percentage>=100 and previous<100:self._notify_completion(update)
    def _notify_completion(self,update):
        site=update.construction_site;ids=set(site.company.memberships.filter(status="ACTIVE",role__in=["COMPANY_ADMIN","CIVIL_ENGINEER","SITE_ENGINEER"]).values_list("user_id",flat=True));ids.update(site.assignments.filter(status="ACTIVE",site_role__in=["CIVIL_ENGINEER","SITE_ENGINEER"]).values_list("user_id",flat=True));ids.discard(self.request.user.pk)
        from django.contrib.auth import get_user_model
        for user in get_user_model().objects.filter(pk__in=ids):notify(recipient=user,title="Construction stage completed",message=f"{update.get_stage_display()} reached 100% at {site.site_name}.",notification_type="PROGRESS",related_object=update)
