"""Functional and OOP checks for UFood. Run: python -m unittest discover -s tests -v"""
import ast
import contextlib
import io
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ufood.models import (CardPayment, Customer, FoodItem, Order, OrderError, Payment,
                          QRPayment, Reward, RewardError, Student, UFoodError, ValidationError)
from ufood.service import UFoodService
from ufood.stalls import (AlfrescoCornerStall, FoodStall, NoodleStall, PakAbuWesternStall,
                          WesternStall, YattsKitchenStall)
from ufood.tour import run_oop_tour
from ufood.web import UFoodWeb

CARD = "1234 5678 9012 3456"


class ModelTests(unittest.TestCase):
    """Validation, discounts, rewards and the payment classes."""

    def setUp(self):
        self.customer = Customer("Ali", "C1")
        self.food = FoodItem("Laksa", 10.00, "Noodles")

    def order_with_item(self, customer=None, quantity=1):
        order = Order(customer or self.customer)
        order.add_item(self.food, quantity)
        return order

    def test_validation_errors(self):
        with self.assertRaises(ValidationError):
            self.food.price = -5
        with self.assertRaises(ValidationError):
            self.customer.loyalty_points = -1
        with self.assertRaises(ValidationError):
            Order(self.customer).add_item(self.food, 0)
        with self.assertRaises(ValidationError):
            self.customer.name = " "
        with self.assertRaises(OrderError):
            Order(self.customer).status = "Lost"

    def test_student_discount_and_totals(self):
        order = self.order_with_item(Student("Siti", "S1"), 2)
        self.assertEqual(order.subtotal, 20.00)
        self.assertEqual(order.discount, 2.00)
        self.assertEqual(order.taxable_amount, 18.00)
        self.assertEqual(order.total, 20.88)  # 18.00 + 10% service + 6% SST

    def test_reward_needs_points(self):
        order = self.order_with_item()
        with self.assertRaises(RewardError):
            order.redeem(Reward("RM3 off", 30, 3.00))
        self.customer.add_points(30)
        order.redeem(Reward("RM3 off", 30, 3.00))
        self.assertEqual(order.reward_discount, 3.00)

    def test_payment_is_abstract(self):
        with self.assertRaises(TypeError):
            Payment(self.order_with_item())
        self.assertEqual({c.__name__ for c in Payment.__subclasses__()}, {"CardPayment", "QRPayment"})

    def test_card_rules(self):
        order = self.order_with_item()
        with self.assertRaises(ValidationError):
            CardPayment(order, "1234", "Maybank")
        with self.assertRaises(ValidationError):
            CardPayment(order, CARD, "FakeBank")
        payment = CardPayment(order, CARD, "cimb")
        self.assertEqual(payment.bank, "CIMB")
        self.assertTrue(payment.describe().startswith("CIMB card **** **** **** 3456"))

    def test_qr_payment(self):
        payment = QRPayment(self.order_with_item())
        self.assertTrue(payment.generate_qr().startswith("QR|DuitNow QR|"))

    def test_confirm_needs_payment_and_awards_points(self):
        order = self.order_with_item()
        with self.assertRaises(OrderError):
            order.confirm()
        order.set_payment(CardPayment(order, CARD, "Maybank"))
        order.confirm()
        self.assertEqual(order.status, "Confirmed")
        self.assertEqual(order.payment.status, "Paid")
        self.assertEqual(self.customer.loyalty_points, int(order.total // 1))
        with self.assertRaises(OrderError):
            order.cancel()

    def test_same_dish_merges_and_remove_one(self):
        order = self.order_with_item(quantity=2)
        order.add_item(self.food, 1)
        self.assertEqual(order.items, [(self.food, 3)])
        order.remove_one(self.food)
        self.assertEqual(order.items, [(self.food, 2)])
        order.remove_one(self.food)
        order.remove_one(self.food)
        self.assertEqual(order.items, [])
        with self.assertRaises(OrderError):
            order.remove_one(self.food)

    def test_changing_cart_drops_payment(self):
        order = self.order_with_item()
        order.set_payment(QRPayment(order))
        order.add_item(self.food, 1)
        self.assertIsNone(order.payment)

    def test_payment_factory(self):
        order = self.order_with_item()
        self.assertIsInstance(Payment.create("QR", order), QRPayment)
        self.assertIsInstance(Payment.create("card", order, {"card_number": CARD, "bank": "RHB"}), CardPayment)
        with self.assertRaises(ValidationError):
            Payment.create("cash", order)


class StallTests(unittest.TestCase):
    def test_hierarchy(self):
        with self.assertRaises(TypeError):
            FoodStall("x", "y", "z")
        self.assertTrue(issubclass(YattsKitchenStall, NoodleStall))
        self.assertTrue(issubclass(NoodleStall, FoodStall))
        self.assertTrue(issubclass(PakAbuWesternStall, WesternStall))
        self.assertTrue(issubclass(AlfrescoCornerStall, WesternStall))
        names = {c.__name__ for c in FoodStall.leaf_classes()}
        self.assertEqual(names, {"YattsKitchenStall", "PakAbuWesternStall", "AlfrescoCornerStall"})

    def test_menus_match_the_menu_boards(self):
        prices = {s.name: {f.name: f.price for f in s.menu} for s in UFoodService().stalls}
        self.assertEqual(prices["Pak Abu Western"]["Nasi Ayam Penyet"], 10.0)
        self.assertEqual(prices["Pak Abu Western"]["Nasi Ayam Penyet Bajet"], 7.0)
        self.assertEqual(prices["Yatt's Kitchen"]["Laksa Sarawak"], 8.0)
        self.assertEqual(prices["Yatt's Kitchen"]["Mee Jawa (Special)"], 10.0)
        self.assertEqual(prices["Alfresco Corner @ UNIMAS"]["Lamb Chop"], 33.0)
        self.assertEqual(prices["Alfresco Corner @ UNIMAS"]["Supreme Breakfast"], 12.0)

    def test_factory_and_polymorphism(self):
        self.assertEqual(FoodStall.create_sample_stall("yatts").specialty(), "Laksa & Nasi Ayam")
        with self.assertRaises(ValidationError):
            FoodStall.create_sample_stall("sushi")
        order = Order(Customer("A", "1"))
        stalls = (PakAbuWesternStall(), YattsKitchenStall(), AlfrescoCornerStall())
        self.assertEqual(len({s.prepare_order(order) for s in stalls}), 3)


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = UFoodService()

    def test_register_and_returning_customer(self):
        customer, is_new = self.service.register("Ali", "C1")
        self.assertTrue(is_new)
        again, is_new = self.service.register("Ali", "C1")
        self.assertIs(customer, again)
        self.assertFalse(is_new)
        with self.assertRaises(ValidationError):
            self.service.register("", "C2")

    def test_order_flow_and_buyers(self):
        with self.assertRaises(OrderError):
            self.service.start_order()
        self.service.register("Siti", "S1", "Student")
        order = self.service.start_order()
        order.add_item(self.service.find_food(0, 0), 2)
        payment = self.service.create_payment(order, "QR")
        lines = self.service.place_order(order, payment)
        self.assertEqual(len(lines), 1)
        self.assertEqual(len(self.service.orders_for(self.service.customer)), 1)
        (customer, orders, spent), = self.service.buyer_summary()
        self.assertEqual(spent, order.total)


class TopSellerTests(unittest.TestCase):
    def test_best_menu_before_sales_then_real_top_seller(self):
        service = UFoodService()
        first = service.top_sellers(5)
        self.assertTrue(all(t["sold"] == 0 for t in first))
        self.assertEqual([t["food_index"] for t in first[:3]], [0, 0, 0])  # one signature dish per stall
        service.register("Ali", "C1")
        order = service.start_order()
        order.add_item(service.stalls[1].menu[1], 3)
        service.place_order(order, service.create_payment(order, "QR"))
        best = service.top_sellers(5)[0]
        self.assertEqual((best["stall_index"], best["food_index"], best["sold"]), (1, 1, 3))


class WebApiTests(unittest.TestCase):
    def setUp(self):
        self.web = UFoodWeb()

    def call(self, path, data=None):
        return self.web.dispatch("GET" if data is None else "POST", path, data)

    def test_full_card_and_qr_checkout(self):
        self.assertTrue(self.call("/api/register", {"name": "A", "id": "1", "type": "Student"})["ok"])
        self.assertTrue(self.call("/api/add", {"stall": "0", "food": "0", "qty": "2"})["ok"])
        self.assertFalse(self.call("/api/confirm", {})["ok"])
        self.assertFalse(self.call("/api/confirm", {"method": "Card", "card_number": "12", "bank": "CIMB"})["ok"])
        reply = self.call("/api/confirm", {"method": "Card", "card_number": CARD, "bank": "Bank Islam"})
        self.assertTrue(reply["ok"], reply)
        self.assertIn("Bank Islam card", reply["message"])
        self.call("/api/add", {"stall": "1", "food": "0", "qty": "1"})
        reply = self.call("/api/confirm", {"method": "QR"})
        self.assertIn("QR|DuitNow QR|", reply["message"])
        self.assertEqual(len(self.call("/api/state")["orders"]), 2)

    def test_plus_and_minus_buttons(self):
        self.call("/api/register", {"name": "A", "id": "1"})
        self.call("/api/add", {"stall": 0, "food": 0, "qty": 1})
        self.call("/api/add", {"stall": 0, "food": 0, "qty": 1})
        self.assertEqual(self.call("/api/state")["cart"]["items"][0]["qty"], 2)
        self.assertTrue(self.call("/api/remove_one", {"stall": 0, "food": 0})["ok"])
        self.assertTrue(self.call("/api/remove_one", {"stall": 0, "food": 0})["ok"])
        self.assertFalse(self.call("/api/remove_one", {"stall": 0, "food": 0})["ok"])

    def test_state_has_photos_and_stats(self):
        state = self.call("/api/state")
        self.assertEqual(state["stats"]["stalls"], 3)
        self.assertEqual(state["stats"]["dishes"], sum(len(s["menu"]) for s in state["stalls"]))
        for stall in state["stalls"]:
            self.assertTrue((Path(__file__).resolve().parent.parent / "assets" / "photos" / stall["photo"]).is_file())
            for food in stall["menu"]:
                self.assertTrue(food["photo"].endswith(".jpg"))

    def test_state_has_slider_data(self):
        top = self.call("/api/state")["top"]
        self.assertEqual(len(top), 5)
        self.assertEqual(top[0]["badge"], "Best menu")

    def test_page_and_unknown_route(self):
        self.assertIn(b"UFood", self.web.page())
        self.assertIsNone(self.call("/api/nothing"))


class RulesTests(unittest.TestCase):
    """Checks the KMK2213 group project rules R1-R10 against the real source files."""

    PACKAGE = Path(__file__).resolve().parent.parent / "ufood"

    def classes(self):
        for path in sorted(self.PACKAGE.glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.ClassDef):
                    yield path.name, node

    def test_r1_at_least_8_classes(self):
        self.assertGreaterEqual(len(list(self.classes())), 8)

    def test_r2_r10_every_class_has_init_and_docstring(self):
        for filename, node in self.classes():
            self.assertTrue(ast.get_docstring(node), f"{filename}: {node.name} needs a docstring")
            self.assertTrue(any(isinstance(b, ast.FunctionDef) and b.name == "__init__" for b in node.body),
                            f"{filename}: {node.name} needs __init__")

    def test_r3_at_least_3_private_attributes_with_property_setters(self):
        setters = [f"{node.name}.{b.name}" for _, node in self.classes() for b in node.body
                   if isinstance(b, ast.FunctionDef) and any(
                       isinstance(d, ast.Attribute) and d.attr == "setter" for d in b.decorator_list)]
        self.assertGreaterEqual(len(setters), 3)

    def test_r4_abstract_classes_have_two_abstract_methods(self):
        for abstract in (FoodStall, Payment):
            self.assertGreaterEqual(len(abstract.__abstractmethods__), 2)

    def test_r5_parent_child_grandchild(self):
        self.assertEqual([c.__name__ for c in YattsKitchenStall.__mro__[:3]],
                         ["YattsKitchenStall", "NoodleStall", "FoodStall"])
        self.assertGreaterEqual(len(FoodStall.leaf_classes()), 3)

    def test_r6_one_loop_different_results_without_type_checks(self):
        order = Order(Customer("A", "1"))
        stalls = UFoodService().stalls
        self.assertEqual(len({stall.prepare_order(order) for stall in stalls}), len(stalls))
        for filename in ("console.py", "web.py"):
            self.assertNotIn("isinstance(payment", (self.PACKAGE / filename).read_text())

    def test_r8_one_base_and_at_least_two_children(self):
        self.assertGreaterEqual(len(UFoodError.__subclasses__()), 2)

    def test_r1_to_r10_tag_comments_exist(self):
        source = "".join(p.read_text() for p in self.PACKAGE.glob("*.py")) + (self.PACKAGE.parent / "main.py").read_text()
        for number in range(1, 11):
            self.assertRegex(source, rf"#[^\n]*\[R{number}\]", f"missing a # [R{number}] tag comment")

    def test_r10_main_py_exists(self):
        self.assertTrue((self.PACKAGE.parent / "main.py").is_file())


class TourTests(unittest.TestCase):
    def test_tour_runs(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            run_oop_tour(UFoodService().stalls)
        text = buffer.getvalue()
        for tag in ("[R1]", "[R5]", "[R8]", "[R10]", "OOP Tour complete."):
            self.assertIn(tag, text)


if __name__ == "__main__":
    unittest.main()
