from rest_framework.routers import DefaultRouter
from .views import IssueViewSet,IssueHistoryViewSet
router=DefaultRouter();router.register("issues",IssueViewSet,basename="issue");router.register("issue-status-history",IssueHistoryViewSet,basename="issue-status-history");urlpatterns=router.urls
