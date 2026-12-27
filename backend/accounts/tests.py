from django.contrib.auth import get_user_model
from django.test import TestCase,override_settings
from django.urls import reverse
from rest_framework.test import APITestCase
User=get_user_model()
class AccountApiTests(APITestCase):
    def test_public_registration_does_not_grant_privileged_role(self):
        response=self.client.post("/api/v1/accounts/register/",{"email":"user@example.com","first_name":"A","last_name":"User","password":"Safe-password-948!"},format="json")
        self.assertEqual(response.status_code,201);user=User.objects.get(email="user@example.com");self.assertFalse(user.is_staff);self.assertFalse(user.is_superuser);self.assertEqual(user.company_memberships.count(),0)
    def test_login_uses_email(self):
        User.objects.create_user(email="login@example.com",password="Safe-password-948!")
        response=self.client.post("/api/v1/accounts/login/",{"email":"login@example.com","password":"Safe-password-948!"},format="json")
        self.assertEqual(response.status_code,200);self.assertIn("access",response.data);self.assertEqual(response.data["user"]["email"],"login@example.com")

@override_settings(CORS_ALLOWED_ORIGINS=["https://joyeuxe-25.github.io"])
class GitHubPagesCorsTests(TestCase):
    def test_preflight_allows_the_deployed_frontend_origin(self):
        response=self.client.options("/api/v1/accounts/me/",HTTP_ORIGIN="https://joyeuxe-25.github.io",HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization")
        self.assertEqual(response["Access-Control-Allow-Origin"],"https://joyeuxe-25.github.io")
