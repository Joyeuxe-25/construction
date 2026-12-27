from django.contrib import admin
from .models import Material,Inventory,InventoryTransaction
admin.site.register(Material);admin.site.register(Inventory);admin.site.register(InventoryTransaction)
