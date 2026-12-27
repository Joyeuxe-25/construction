from rest_framework.routers import DefaultRouter
from .views import ConstructionSiteViewSet,SiteAssignmentViewSet
router=DefaultRouter();router.register("sites",ConstructionSiteViewSet,basename="site");router.register("site-assignments",SiteAssignmentViewSet,basename="site-assignment")
urlpatterns=router.urls
