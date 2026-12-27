import hashlib
import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError,transaction
from django.utils import timezone
from rest_framework import permissions,status,viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema,OpenApiTypes,OpenApiParameter
from access import is_company_admin
from notifications.services import notify
from sites.models import SiteAssignment
from .email import send_company_invitation
from .invitation_serializers import CompanyInvitationSerializer,InvitationAcceptSerializer
from .models import CompanyInvitation,CompanyMembership

def token_digest(token):return hashlib.sha256(token.encode("utf-8")).hexdigest()
def token_for(invitation):
    token=secrets.token_urlsafe(32);invitation.token_hash=token_digest(token);return token

class CompanyInvitationViewSet(viewsets.ModelViewSet):
    serializer_class=CompanyInvitationSerializer;permission_classes=[permissions.IsAuthenticated];filterset_fields=["company","status","role"];ordering_fields=["created_at","expires_at"];http_method_names=["get","post","head","options"]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return CompanyInvitation.objects.none()
        return CompanyInvitation.objects.select_related("company","invited_by").prefetch_related("assigned_sites").filter(company_id__in=self.request.user.company_memberships.filter(role="COMPANY_ADMIN",status="ACTIVE").values("company_id")).order_by("-created_at")
    def create(self,request,*args,**kwargs):
        company_id=request.data.get("company")
        if not is_company_admin(request.user,company_id):self.permission_denied(request)
        serializer=CompanyInvitationSerializer(data=request.data,context={"request":request});serializer.is_valid(raise_exception=True)
        data=serializer.validated_data;token=secrets.token_urlsafe(32)
        try:
            with transaction.atomic():
                CompanyInvitation.objects.filter(company=data["company"],email__iexact=data["email"],status="PENDING",expires_at__lte=timezone.now()).update(status="EXPIRED")
                invitation=CompanyInvitation.objects.create(company=data["company"],email=data["email"],invited_by=request.user,role=data["role"],expires_at=timezone.now()+timedelta(days=getattr(settings,"COMPANY_INVITATION_EXPIRY_DAYS",7)),token_hash=token_digest(token))
                invitation.assigned_sites.set(data.get("assigned_sites",[]))
        except IntegrityError:raise ValidationError({"email":"An active invitation already exists for this company and email."})
        send_company_invitation(invitation=invitation,token=token)
        existing=get_user_model().objects.filter(email__iexact=invitation.email,is_active=True).first()
        if existing:notify(recipient=existing,title="Company invitation",message=f"You were invited to join {invitation.company.company_name}.",notification_type="COMPANY_INVITATION",related_object=invitation.company)
        return Response(self.get_serializer(invitation).data,status=status.HTTP_201_CREATED)
    @action(detail=True,methods=["post"])
    def resend(self,request,pk=None):
        invitation=self.get_object()
        if invitation.status!=CompanyInvitation.Status.PENDING or invitation.expires_at<=timezone.now():raise ValidationError("Only a pending, unexpired invitation can be resent.")
        token=token_for(invitation);invitation.expires_at=timezone.now()+timedelta(days=getattr(settings,"COMPANY_INVITATION_EXPIRY_DAYS",7));invitation.save(update_fields=["token_hash","expires_at"]);send_company_invitation(invitation=invitation,token=token)
        return Response(self.get_serializer(invitation).data)
    @action(detail=True,methods=["post"])
    def cancel(self,request,pk=None):
        invitation=self.get_object()
        if invitation.status!=CompanyInvitation.Status.PENDING:raise ValidationError("Only pending invitations can be cancelled.")
        invitation.status=CompanyInvitation.Status.CANCELLED;invitation.save(update_fields=["status"]);return Response(self.get_serializer(invitation).data)
    @action(detail=False,methods=["get"],permission_classes=[permissions.AllowAny])
    @extend_schema(auth=[],parameters=[OpenApiParameter("token",OpenApiTypes.STR,OpenApiParameter.QUERY,required=True)],responses={200:OpenApiTypes.OBJECT,404:OpenApiTypes.OBJECT},description="Publicly check a single-use invitation token. The token digest is never returned.")
    def check(self,request):
        raw=request.query_params.get("token","");invitation=CompanyInvitation.objects.select_related("company").filter(token_hash=token_digest(raw)).first() if raw else None
        if not invitation:return Response({"valid":False},status=404)
        if invitation.status==CompanyInvitation.Status.PENDING and invitation.expires_at<=timezone.now():invitation.status=CompanyInvitation.Status.EXPIRED;invitation.save(update_fields=["status"])
        valid=invitation.status==CompanyInvitation.Status.PENDING
        return Response({"valid":valid,"email":invitation.email if valid else None,"company":invitation.company.company_name if valid else None,"role":invitation.role if valid else None,"expires_at":invitation.expires_at if valid else None})
    @action(detail=False,methods=["post"],permission_classes=[permissions.AllowAny])
    @extend_schema(auth=[],request=InvitationAcceptSerializer,responses={200:OpenApiTypes.OBJECT,400:OpenApiTypes.OBJECT},description="Accept an invitation. Existing users must be authenticated as the invited email; new users provide a password.")
    def accept(self,request):
        payload=InvitationAcceptSerializer(data=request.data);payload.is_valid(raise_exception=True);raw=payload.validated_data["token"]
        expired=CompanyInvitation.objects.filter(token_hash=token_digest(raw),status=CompanyInvitation.Status.PENDING,expires_at__lte=timezone.now()).first()
        if expired:
            expired.status=CompanyInvitation.Status.EXPIRED;expired.save(update_fields=["status"]);raise ValidationError({"token":"This invitation has expired."})
        try:
            with transaction.atomic():
                invitation=CompanyInvitation.objects.select_related("company").get(token_hash=token_digest(raw))
                if invitation.status!=CompanyInvitation.Status.PENDING:raise ValidationError({"token":"This invitation is no longer active."})
                if invitation.expires_at<=timezone.now():raise ValidationError({"token":"This invitation has expired."})
                User=get_user_model();user=User.objects.filter(email__iexact=invitation.email).first()
                if user:
                    if not request.user.is_authenticated:raise ValidationError({"detail":"Sign in to the invited account before accepting."})
                    if request.user.pk!=user.pk:raise ValidationError({"detail":"This invitation was sent to a different account email."})
                else:
                    if request.user.is_authenticated:raise ValidationError({"detail":"The signed-in account does not match the invitation email."})
                    if not payload.validated_data.get("password"):raise ValidationError({"password":"Required to create an account for this invitation."})
                now=timezone.now()
                claimed=CompanyInvitation.objects.filter(pk=invitation.pk,status=CompanyInvitation.Status.PENDING,expires_at__gt=now).update(status=CompanyInvitation.Status.ACCEPTED,accepted_at=now)
                if not claimed:raise ValidationError({"token":"This invitation has already been used or expired."})
                if not user:
                    user=User.objects.create_user(email=invitation.email,password=payload.validated_data["password"],first_name=payload.validated_data.get("first_name",""),last_name=payload.validated_data.get("last_name",""))
                membership,created=CompanyMembership.objects.get_or_create(user=user,company=invitation.company,defaults={"role":invitation.role,"status":CompanyMembership.Status.ACTIVE})
                if not created:membership.role=invitation.role;membership.status=CompanyMembership.Status.ACTIVE;membership.save(update_fields=["role","status"])
                for site in invitation.assigned_sites.all():SiteAssignment.objects.update_or_create(user=user,construction_site=site,defaults={"company":invitation.company,"site_role":invitation.role,"status":SiteAssignment.Status.ACTIVE})
                notify(recipient=user,title="Company invitation accepted",message=f"You joined {invitation.company.company_name}.",notification_type="COMPANY_MEMBERSHIP",related_object=invitation.company)
        except CompanyInvitation.DoesNotExist:raise ValidationError({"token":"Invalid invitation token."})
        return Response({"accepted":True,"user_id":user.pk,"company_id":invitation.company_id,"role":invitation.role},status=status.HTTP_200_OK)
