from django.utils import timezone
from django.db import transaction
from rest_framework import viewsets,permissions
from rest_framework.response import Response
from rest_framework.decorators import action
from access import scoped_sites_for_roles,can_manage_site
from .models import Issue,IssueStatusHistory
from .serializers import IssueSerializer,IssueStatusHistorySerializer
from notifications.services import notify
class IssueViewSet(viewsets.ModelViewSet):
    serializer_class=IssueSerializer;permission_classes=[permissions.IsAuthenticated];filterset_fields=["company","construction_site","status","priority","category"];search_fields=["title","description"];ordering_fields=["reported_at","priority","status"];http_method_names=["get","post","patch","put","head","options"]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return Issue.objects.none()
        return Issue.objects.select_related("company","construction_site","reported_by","assigned_to").filter(construction_site__in=scoped_sites_for_roles(self.request.user,["CIVIL_ENGINEER","SITE_ENGINEER","SITE_SUPERVISOR"]))
    def perform_create(self,serializer):
        site=serializer.validated_data["construction_site"]
        if not self.request.user.is_superuser and not can_manage_site(self.request.user,site,["COMPANY_ADMIN","SITE_ENGINEER","SITE_SUPERVISOR"]):self.permission_denied(self.request)
        issue=serializer.save(reported_by=self.request.user)
        if issue.assigned_to:notify(recipient=issue.assigned_to,title="Issue assigned",message=issue.title,notification_type="ISSUE_ASSIGNMENT",related_object=issue)
    @transaction.atomic
    def perform_update(self,serializer):
        site=serializer.instance.construction_site
        if not self.request.user.is_superuser and not can_manage_site(self.request.user,site,["COMPANY_ADMIN","SITE_ENGINEER","SITE_SUPERVISOR"]):self.permission_denied(self.request)
        data=dict(serializer.validated_data)
        comments=data.pop("status_change_comments","");old_status=serializer.instance.status;old_assignee_id=serializer.instance.assigned_to_id
        if data.get("status")==Issue.Status.RESOLVED:data["resolved_at"]=timezone.now()
        issue=serializer.save(**data)
        if issue.status!=old_status:IssueStatusHistory.objects.create(issue=issue,previous_status=old_status,new_status=issue.status,changed_by=self.request.user,comments=comments)
        if issue.assigned_to and issue.assigned_to_id!=old_assignee_id:notify(recipient=issue.assigned_to,title="Issue assigned",message=issue.title,notification_type="ISSUE_ASSIGNMENT",related_object=issue)
    @action(detail=True,methods=["get"],url_path="history")
    def history(self,request,pk=None):
        issue=self.get_object();rows=issue.status_history.select_related("changed_by");return Response(IssueStatusHistorySerializer(rows,many=True).data)

class IssueHistoryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=IssueStatusHistorySerializer;permission_classes=[permissions.IsAuthenticated]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return IssueStatusHistory.objects.none()
        return IssueStatusHistory.objects.select_related("issue","changed_by").filter(issue__construction_site__in=scoped_sites(self.request.user))
