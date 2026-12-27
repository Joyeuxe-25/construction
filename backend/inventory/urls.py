from rest_framework.routers import DefaultRouter
from .views import MaterialViewSet,InventoryViewSet,InventoryTransactionViewSet
router=DefaultRouter();router.register("materials",MaterialViewSet,basename="material");router.register("inventory/transactions",InventoryTransactionViewSet,basename="inventory-transaction");router.register("inventory",InventoryViewSet,basename="inventory");urlpatterns=router.urls
