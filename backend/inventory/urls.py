from rest_framework.routers import DefaultRouter
from .views import MaterialViewSet,InventoryViewSet,InventoryTransactionViewSet
router=DefaultRouter();router.register("materials",MaterialViewSet,basename="material");router.register("inventory",InventoryViewSet,basename="inventory");router.register("inventory/transactions",InventoryTransactionViewSet,basename="inventory-transaction");urlpatterns=router.urls
