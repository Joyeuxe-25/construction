from .models import Notification
def notify(*,recipient,title,message,notification_type,related_object=None):
    return Notification.objects.create(recipient=recipient,title=title,message=message,notification_type=notification_type,related_object_type=related_object._meta.label_lower if related_object else "",related_object_id=related_object.pk if related_object else None)
