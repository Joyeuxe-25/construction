from django.db.models import F
from rest_framework import viewsets,permissions,status
from rest_framework.decorators import action
from rest_framework.response import Response
from access import scoped_sites_for_roles,can_manage_site
from .models import Material,Inventory,InventoryTransaction
from .serializers import MaterialSerializer,InventorySerializer,InventoryTransactionSerializer
from .services import post_transaction
class MaterialViewSet(viewsets.ModelViewSet):
    queryset=Material.objects.all().order_by("name","pk");serializer_class=MaterialSerializer;permission_classes=[permissions.IsAuthenticated];search_fields=["name","category"]
    def perform_create(self,serializer):
        if not self.request.user.is_superuser and not self.request.user.company_memberships.filter(role="COMPANY_ADMIN",status="ACTIVE").exists():self.permission_denied(self.request)
        serializer.save()
    def perform_update(self,serializer):
        if not self.request.user.is_superuser and not self.request.user.company_memberships.filter(role="COMPANY_ADMIN",status="ACTIVE").exists():self.permission_denied(self.request)
        serializer.save()
    def perform_destroy(self,instance):
        if not self.request.user.is_superuser and not self.request.user.company_memberships.filter(role="COMPANY_ADMIN",status="ACTIVE").exists():self.permission_denied(self.request)
        from rest_framework.exceptions import ValidationError
        if instance.inventory_rows.exists():raise ValidationError("Materials with inventory history cannot be deleted.")
        instance.delete()
class InventoryViewSet(viewsets.ModelViewSet):
    serializer_class=InventorySerializer;permission_classes=[permissions.IsAuthenticated];filterset_fields=["company","site","material"];http_method_names=["get","post","patch","put","head","options"]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return Inventory.objects.none()
        return Inventory.objects.select_related("material","site","company").filter(site__in=scoped_sites_for_roles(self.request.user,["CIVIL_ENGINEER","SITE_ENGINEER","SITE_SUPERVISOR","STOREKEEPER"])).order_by("site__site_name","material__name","id")
    def perform_create(self,serializer):
        site=serializer.validated_data["site"]
        if not self.request.user.is_superuser and not can_manage_site(self.request.user,site,["COMPANY_ADMIN","STOREKEEPER"]):self.permission_denied(self.request)
        serializer.save(current_quantity=0)
    def perform_update(self,serializer):
        site=serializer.validated_data.get("site",serializer.instance.site)
        if not self.request.user.is_superuser and not can_manage_site(self.request.user,site,["COMPANY_ADMIN","STOREKEEPER"]):self.permission_denied(self.request)
        serializer.save()
    @action(detail=False,methods=["get"])
    def low_stock(self,request):return Response(self.get_serializer(self.get_queryset().filter(current_quantity__lt=F("minimum_stock_level")),many=True).data)
class InventoryTransactionViewSet(viewsets.ModelViewSet):
    serializer_class=InventoryTransactionSerializer;permission_classes=[permissions.IsAuthenticated];http_method_names=["get","post","head","options"];filterset_fields=["inventory__company","inventory__site","inventory__material","transaction_type"];ordering_fields=["transaction_date","quantity"]
    def get_queryset(self):
        if getattr(self,"swagger_fake_view",False):return InventoryTransaction.objects.none()
        return InventoryTransaction.objects.select_related("inventory__site","inventory__material").filter(inventory__site__in=scoped_sites_for_roles(self.request.user,["CIVIL_ENGINEER","SITE_ENGINEER","SITE_SUPERVISOR","STOREKEEPER"]))
    def create(self,request,*args,**kwargs):
        ser=self.get_serializer(data=request.data);ser.is_valid(raise_exception=True);inv=ser.validated_data["inventory"]
        if not request.user.is_superuser and not can_manage_site(request.user,inv.site,["COMPANY_ADMIN","STOREKEEPER","SITE_SUPERVISOR"]):self.permission_denied(request)
        tx=post_transaction(inventory_id=inv.id,transaction_type=ser.validated_data["transaction_type"],quantity=ser.validated_data["quantity"],recorded_by=request.user,notes=ser.validated_data.get("notes", ""),transaction_date=ser.validated_data.get("transaction_date"));return Response(self.get_serializer(tx).data,status=status.HTTP_201_CREATED)
