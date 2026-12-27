from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from companies.models import Company
from sites.models import ConstructionSite
from inventory.models import Material,Inventory,InventoryTransaction
from inventory.services import post_transaction
from notifications.models import Notification
from companies.models import CompanyMembership
from rest_framework.exceptions import ValidationError
User=get_user_model()
class StockServiceTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(email="stock@test.rw",password="Password-897!a");self.company=Company.objects.create(company_name="Company",created_by=self.user);self.site=ConstructionSite.objects.create(company=self.company,site_name="Site",created_by=self.user);self.material=Material.objects.create(name="Aggregate",unit_of_measurement="m3");self.stock=Inventory.objects.create(material=self.material,company=self.company,site=self.site,current_quantity=Decimal("12.000"))
    def test_stock_in_and_out_are_atomic(self):
        post_transaction(inventory_id=self.stock.id,transaction_type="STOCK_IN",quantity="5",recorded_by=self.user);post_transaction(inventory_id=self.stock.id,transaction_type="STOCK_OUT",quantity="4",recorded_by=self.user);self.stock.refresh_from_db();self.assertEqual(self.stock.current_quantity,Decimal("13.000"));self.assertEqual(self.stock.transactions.count(),2)
    def test_negative_stock_is_rejected_without_transaction(self):
        with self.assertRaises(ValidationError):post_transaction(inventory_id=self.stock.id,transaction_type="STOCK_OUT",quantity="15",recorded_by=self.user)
        self.stock.refresh_from_db();self.assertEqual(self.stock.current_quantity,Decimal("12.000"));self.assertEqual(self.stock.transactions.count(),0)
    def test_low_stock_notifies_once_when_crossing_threshold(self):
        self.stock.minimum_stock_level=Decimal("10.000");self.stock.save(update_fields=["minimum_stock_level"]);CompanyMembership.objects.create(user=self.user,company=self.company,role="COMPANY_ADMIN");post_transaction(inventory_id=self.stock.id,transaction_type="STOCK_OUT",quantity="3",recorded_by=self.user);post_transaction(inventory_id=self.stock.id,transaction_type="STOCK_OUT",quantity="1",recorded_by=self.user);self.assertEqual(Notification.objects.filter(recipient=self.user,notification_type="LOW_STOCK").count(),1)
