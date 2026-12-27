from django.contrib.auth import get_user_model
from django.test import TestCase
from .services import notify
User=get_user_model()
class NotificationServiceTests(TestCase):
    def test_notification_is_created_for_only_requested_recipient(self):
        user=User.objects.create_user(email="notice@example.com",password="Password-897!a");obj=notify(recipient=user,title="Update",message="A status changed",notification_type="ISSUE")
        self.assertEqual(user.notifications.get(pk=obj.pk).recipient,user);self.assertFalse(obj.is_read)
