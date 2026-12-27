from rest_framework.routers import DefaultRouter
from .views import CompanyViewSet,MembershipViewSet
from .invitation_views import CompanyInvitationViewSet
router=DefaultRouter();router.register("companies",CompanyViewSet,basename="company");router.register("memberships",MembershipViewSet,basename="membership");router.register("invitations",CompanyInvitationViewSet,basename="company-invitation")
urlpatterns=router.urls
