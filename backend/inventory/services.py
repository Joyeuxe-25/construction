from decimal import Decimal
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from .models import Inventory,InventoryTransaction
from notifications.services import notify

@transaction.atomic
def post_transaction(*,inventory_id,transaction_type,quantity,recorded_by,notes="",transaction_date=None):
    quantity=Decimal(quantity)
    if quantity<=0:raise ValidationError({"quantity":"Must be greater than zero."})
    previous_quantity=None
    if transaction_type==InventoryTransaction.Type.STOCK_IN:
        Inventory.objects.filter(pk=inventory_id).update(current_quantity=F("current_quantity")+quantity)
    elif transaction_type==InventoryTransaction.Type.STOCK_OUT:
        # A conditional UPDATE is serialized by SQLite's write lock and checks
        # the latest committed balance. Unlike select_for_update(), this works
        # on SQLite and prevents concurrent requests from overspending stock.
        changed=Inventory.objects.filter(pk=inventory_id,current_quantity__gte=quantity).update(current_quantity=F("current_quantity")-quantity)
        if not changed:raise ValidationError({"quantity":"Stock-out exceeds available quantity."})
    elif transaction_type==InventoryTransaction.Type.ADJUSTMENT:pass
    else:raise ValidationError({"transaction_type":"Unsupported inventory transaction type."})
    if transaction_type==InventoryTransaction.Type.ADJUSTMENT:
        Inventory.objects.filter(pk=inventory_id).update(current_quantity=quantity)
    row=Inventory.objects.select_related("site","company","material").get(pk=inventory_id)
    tx=InventoryTransaction.objects.create(inventory=row,transaction_type=transaction_type,quantity=quantity,recorded_by=recorded_by,notes=notes,transaction_date=transaction_date or timezone.now())
    if transaction_type==InventoryTransaction.Type.STOCK_IN:previous_quantity=row.current_quantity-quantity
    elif transaction_type==InventoryTransaction.Type.STOCK_OUT:previous_quantity=row.current_quantity+quantity
    if previous_quantity is not None and previous_quantity>=row.minimum_stock_level and row.current_quantity<row.minimum_stock_level:
        recipients=set(row.site.assignments.filter(status="ACTIVE",site_role="STOREKEEPER").values_list("user_id",flat=True))
        recipients.update(row.company.memberships.filter(status="ACTIVE",role="COMPANY_ADMIN").values_list("user_id",flat=True))
        from django.contrib.auth import get_user_model
        for recipient in get_user_model().objects.filter(id__in=recipients):
            notify(recipient=recipient,title="Low inventory",message=f"{row.material.name} is below the minimum level at {row.site.site_name}.",notification_type="LOW_STOCK",related_object=row)
    return tx
