from django.contrib.auth import get_user_model
from django.db import IntegrityError,transaction
from django.test import TestCase
from django.test import override_settings
from django.core import mail
from notifications.models import Notification
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APITestCase
from .models import CompanyInvitation
from .models import Company,CompanyMembership
User=get_user_model()
class MembershipModelTests(TestCase):
    def test_one_account_has_memberships_in_multiple_companies(self):
        u=User.objects.create_user(email="multi@example.com",password="Password-897!a");a=Company.objects.create(company_name="A",created_by=u);b=Company.objects.create(company_name="B",created_by=u)
        CompanyMembership.objects.create(user=u,company=a,role="CIVIL_ENGINEER");CompanyMembership.objects.create(user=u,company=b,role="SITE_ENGINEER")
        self.assertEqual(u.company_memberships.count(),2)
    def test_duplicate_company_membership_is_rejected(self):
        u=User.objects.create_user(email="dup@example.com",password="Password-897!a");c=Company.objects.create(company_name="A",created_by=u);CompanyMembership.objects.create(user=u,company=c,role="COMPANY_ADMIN")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():CompanyMembership.objects.create(user=u,company=c,role="CIVIL_ENGINEER")

@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class InvitationApiTests(APITestCase):
    def setUp(self):
        mail.outbox=[];self.admin=User.objects.create_user(email="inviter@example.com",password="Password-897!a");self.company=Company.objects.create(company_name="Invite Co",created_by=self.admin);CompanyMembership.objects.create(user=self.admin,company=self.company,role="COMPANY_ADMIN");self.client.force_authenticate(self.admin)
    def create_invite(self,email="new@example.com"):
        response=self.client.post("/api/v1/invitations/",{"company":self.company.pk,"email":email,"role":"CIVIL_ENGINEER"},format="json")
        return response
    def token_from_email(self,index=-1):return mail.outbox[index].body.split("Invitation token: ")[1].splitlines()[0]
    def test_admin_can_create_invitation_and_token_is_not_in_api_response(self):
        response=self.create_invite();self.assertEqual(response.status_code,201);self.assertNotIn("token",response.data);self.assertEqual(len(mail.outbox),1);self.assertIn("Invitation token:",mail.outbox[0].body)
    def test_non_admin_cannot_create_invitation(self):
        user=User.objects.create_user(email="member@example.com",password="Password-897!a");CompanyMembership.objects.create(user=user,company=self.company,role="CIVIL_ENGINEER");self.client.force_authenticate(user);self.assertEqual(self.create_invite().status_code,403)
    def test_duplicate_pending_invitation_rejected(self):
        self.assertEqual(self.create_invite().status_code,201);self.assertEqual(self.create_invite().status_code,400)
    def test_existing_user_accepts_and_gets_company_membership(self):
        target=User.objects.create_user(email="existing@example.com",password="Password-897!a");self.create_invite(target.email);self.assertEqual(Notification.objects.filter(recipient=target,notification_type="COMPANY_INVITATION").count(),1);token=self.token_from_email();self.client.force_authenticate(target);res=self.client.post("/api/v1/invitations/accept/",{"token":token},format="json");self.assertEqual(res.status_code,200);self.assertTrue(target.company_memberships.filter(company=self.company,role="CIVIL_ENGINEER",status="ACTIVE").exists())
    def test_new_user_can_create_account_through_invitation(self):
        self.create_invite();token=self.token_from_email();self.client.force_authenticate(None);res=self.client.post("/api/v1/invitations/accept/",{"token":token,"first_name":"New","last_name":"Person","password":"Secure-new-Pass-927!"},format="json");self.assertEqual(res.status_code,200);self.assertTrue(User.objects.filter(email="new@example.com",company_memberships__company=self.company).exists())
    def test_expired_invitation_cannot_be_accepted(self):
        self.create_invite();token=self.token_from_email();inv=CompanyInvitation.objects.get(email="new@example.com");inv.expires_at=timezone.now()-timedelta(days=1);inv.save(update_fields=["expires_at"]);self.client.force_authenticate(None);self.assertEqual(self.client.post("/api/v1/invitations/accept/",{"token":token},format="json").status_code,400);inv.refresh_from_db();self.assertEqual(inv.status,"EXPIRED")
    def test_cancelled_invitation_cannot_be_accepted(self):
        self.create_invite();token=self.token_from_email();inv=CompanyInvitation.objects.get(email="new@example.com");self.client.post(f"/api/v1/invitations/{inv.pk}/cancel/");self.client.force_authenticate(None);self.assertEqual(self.client.post("/api/v1/invitations/accept/",{"token":token},format="json").status_code,400)
    def test_invitation_token_is_single_use(self):
        target=User.objects.create_user(email="oneuse@example.com",password="Password-897!a");self.create_invite(target.email);token=self.token_from_email();self.client.force_authenticate(target);self.assertEqual(self.client.post("/api/v1/invitations/accept/",{"token":token},format="json").status_code,200);self.assertEqual(self.client.post("/api/v1/invitations/accept/",{"token":token},format="json").status_code,400)
    def test_user_cannot_accept_invitation_for_another_email(self):
        self.create_invite();token=self.token_from_email();wrong=User.objects.create_user(email="wrong@example.com",password="Password-897!a");self.client.force_authenticate(wrong);self.assertEqual(self.client.post("/api/v1/invitations/accept/",{"token":token},format="json").status_code,400)
    def test_resend_rotates_token_and_check_reports_validity(self):
        self.create_invite();inv=CompanyInvitation.objects.get(email="new@example.com");old=self.token_from_email();self.client.post(f"/api/v1/invitations/{inv.pk}/resend/");new=self.token_from_email();self.assertNotEqual(old,new);self.client.force_authenticate(None);self.assertEqual(self.client.get("/api/v1/invitations/check/",{"token":old}).data["valid"],False);self.assertEqual(self.client.get("/api/v1/invitations/check/",{"token":new}).data["valid"],True)

class MembershipSelfServiceApiTests(APITestCase):
    def test_mine_returns_only_authenticated_users_memberships_across_companies(self):
        user=User.objects.create_user(email="multi-member@example.com",password="Password-897!a")
        other=User.objects.create_user(email="other-member@example.com",password="Password-897!a")
        company_a=Company.objects.create(company_name="A",created_by=user)
        company_b=Company.objects.create(company_name="B",created_by=other)
        CompanyMembership.objects.create(user=user,company=company_a,role="CIVIL_ENGINEER")
        CompanyMembership.objects.create(user=user,company=company_b,role="SITE_ENGINEER")
        CompanyMembership.objects.create(user=other,company=company_a,role="COMPANY_ADMIN")
        self.client.force_authenticate(user)
        response=self.client.get("/api/v1/memberships/mine/")
        self.assertEqual(response.status_code,200)
        self.assertEqual({row["company"] for row in response.data},{company_a.pk,company_b.pk})
        self.assertTrue(all(row["user"]==user.pk for row in response.data))
