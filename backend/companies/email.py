from django.conf import settings
from django.core.mail import send_mail
def send_company_invitation(*,invitation,token):
    endpoint=getattr(settings,"INVITATION_ACCEPT_URL","") or "Use the token with POST /api/v1/invitations/accept/."
    message=(f"You have been invited to join {invitation.company.company_name}.\n"
             f"Role: {invitation.get_role_display()}\n"
             f"Invitation token: {token}\n"
             f"Expires: {invitation.expires_at.isoformat()}\n\n{endpoint}")
    # Django's configured backend controls delivery. Console backend only logs
    # the message; this function does not claim external delivery.
    return send_mail("Smart Construction company invitation",message,settings.DEFAULT_FROM_EMAIL,[invitation.email],fail_silently=False)
