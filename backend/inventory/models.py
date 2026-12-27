from django.conf import settings
from django.db import models
from django.db.models import Q
from companies.models import Company
from sites.models import ConstructionSite
class Material(models.Model):
    name=models.CharField(max_length=160);category=models.CharField(max_length=100,blank=True);unit_of_measurement=models.CharField(max_length=40);description=models.TextField(blank=True)
    class Meta:constraints=[models.UniqueConstraint(fields=("name","unit_of_measurement"),name="unique_material_name_unit")]
    def __str__(self):return self.name
class Inventory(models.Model):
    material=models.ForeignKey(Material,on_delete=models.PROTECT,related_name="inventory_rows");company=models.ForeignKey(Company,on_delete=models.PROTECT,related_name="inventory");site=models.ForeignKey(ConstructionSite,on_delete=models.PROTECT,related_name="inventory");current_quantity=models.DecimalField(max_digits=14,decimal_places=3,default=0);minimum_stock_level=models.DecimalField(max_digits=14,decimal_places=3,default=0);updated_at=models.DateTimeField(auto_now=True)
    class Meta:constraints=[models.UniqueConstraint(fields=("material","site"),name="unique_material_per_site"),models.CheckConstraint(condition=Q(current_quantity__gte=0),name="inventory_quantity_nonnegative"),models.CheckConstraint(condition=Q(minimum_stock_level__gte=0),name="inventory_minimum_nonnegative")]
class InventoryTransaction(models.Model):
    class Type(models.TextChoices): STOCK_IN="STOCK_IN","Stock in";STOCK_OUT="STOCK_OUT","Stock out";ADJUSTMENT="ADJUSTMENT","Adjustment"
    inventory=models.ForeignKey(Inventory,on_delete=models.PROTECT,related_name="transactions");transaction_type=models.CharField(max_length=12,choices=Type.choices);quantity=models.DecimalField(max_digits=14,decimal_places=3);transaction_date=models.DateTimeField();recorded_by=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="inventory_transactions");notes=models.TextField(blank=True);created_at=models.DateTimeField(auto_now_add=True)
    class Meta:constraints=[models.CheckConstraint(condition=Q(quantity__gt=0),name="inventory_transaction_positive_quantity")];ordering=("-transaction_date","-id")
