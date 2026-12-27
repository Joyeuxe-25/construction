from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from companies.models import Company
from sites.models import ConstructionSite
from inventory.models import Material,Inventory,InventoryTransaction
from inventory.services import post_transaction
from notifications.models import Notification
from companies.models import CompanyMembership
from rest_framework.test import APITestCase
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

class InventoryApiFilterTests(APITestCase):
    def test_company_filter_contract_for_inventory_and_transactions(self):
        user=User.objects.create_user(email="inventory-filter@example.com",password="Password-897!a")
        company=Company.objects.create(company_name="Inventory Filter",created_by=user)
        CompanyMembership.objects.create(user=user,company=company,role="COMPANY_ADMIN")
        site=ConstructionSite.objects.create(company=company,site_name="Inventory Site",created_by=user)
        material=Material.objects.create(name="Filter Cement",unit_of_measurement="BAG")
        stock=Inventory.objects.create(material=material,company=company,site=site,current_quantity=Decimal("5.000"))
        post_transaction(inventory_id=stock.pk,transaction_type="STOCK_IN",quantity="2",recorded_by=user)
        self.client.force_authenticate(user)
        inventory=self.client.get(f"/api/v1/inventory/?company={company.pk}")
        transactions=self.client.get(f"/api/v1/inventory/transactions/?inventory__company={company.pk}")
        self.assertEqual(inventory.status_code,200)
        self.assertEqual(transactions.status_code,200)
        inv_rows=inventory.data["results"] if isinstance(inventory.data,dict) else inventory.data
        tx_rows=transactions.data["results"] if isinstance(transactions.data,dict) else transactions.data
        self.assertEqual([row["id"] for row in inv_rows],[stock.pk])
        self.assertEqual(len(tx_rows),1)
