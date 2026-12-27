from rest_framework.routers import DefaultRouter
from .views import InspectionViewSet,InspectionHistoryViewSet
router=DefaultRouter();router.register("inspections",InspectionViewSet,basename="inspection");router.register("inspection-status-history",InspectionHistoryViewSet,basename="inspection-status-history");urlpatterns=router.urls
