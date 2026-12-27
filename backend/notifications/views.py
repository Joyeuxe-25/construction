from rest_framework import viewsets,permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Notification
from .serializers import NotificationSerializer
class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class=NotificationSerializer;permission_classes=[permissions.IsAuthenticated];filterset_fields=["is_read","notification_type"];ordering_fields=["created_at"]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return Notification.objects.none()
        return Notification.objects.filter(recipient=self.request.user)
    @action(detail=False,methods=["get"])
    def unread_count(self,request):return Response({"unread_count":self.get_queryset().filter(is_read=False).count()})
    @action(detail=True,methods=["post"])
    def mark_read(self,request,pk=None):
        obj=self.get_object();obj.is_read=True;obj.save(update_fields=["is_read"]);return Response(self.get_serializer(obj).data)
    @action(detail=False,methods=["post"])
    def mark_all_read(self,request):return Response({"updated":self.get_queryset().filter(is_read=False).update(is_read=True)})
