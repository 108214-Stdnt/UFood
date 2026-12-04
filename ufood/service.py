"""Business rules shared by the text menu and the website.

UFoodService owns the stalls, rewards, customers and confirmed orders. The two
interfaces only ask it to do things and then show the result.
"""
from .catalog import default_rewards, default_stalls
from .models import Customer, OrderError, Order, Payment, RewardError, Student, ValidationError


# [R1] UFoodService makes the 21 classes work together (customers, orders, payments, stalls).
class UFoodService:
    """Registers customers, builds orders, takes payments and keeps the order history."""

    CUSTOMER_TYPES = ("Customer", "Student")

    def __init__(self):
        self.stalls = default_stalls()
        self.rewards = default_rewards()
        self.customer = None
        self.customers = []
        self.orders = []

    def register(self, name, user_id, customer_type="Customer"):
        name = str(name).strip()
        user_id = str(user_id).strip()
        kind = str(customer_type).strip().title()
        if not name or not user_id:
            raise ValidationError("Name and customer ID cannot be empty.")
        if kind not in self.CUSTOMER_TYPES:
            raise ValidationError("Customer type must be Customer or Student.")
        existing = next((c for c in self.customers if c.user_id == user_id), None)
        if existing:
            self.customer = existing
            return existing, False
        customer = Student(name, user_id) if kind == "Student" else Customer(name, user_id)
        self.customers.append(customer)
        self.customer = customer
        return customer, True

    def log_out(self):
        self.customer = None

    def start_order(self):
        if self.customer is None:
            raise OrderError("Please register a customer first.")
        return Order(self.customer)

    def find_food(self, stall_index, food_index):
        if not isinstance(stall_index, int) or not 0 <= stall_index < len(self.stalls):
            raise ValidationError("Please select a valid stall.")
        stall = self.stalls[stall_index]
        if not isinstance(food_index, int) or not 0 <= food_index < len(stall.menu):
            raise ValidationError("Please select a valid food.")
        return stall.menu[food_index]

    def find_reward(self, index):
        if not isinstance(index, int) or not 0 <= index < len(self.rewards):
            raise RewardError("Reward not found.")
        return self.rewards[index]

    def orders_for(self, customer):
        return [order for order in self.orders if order.customer is customer]

    def stalls_for(self, order):
        return [stall for stall in self.stalls if stall.handles(order)]

    def create_payment(self, order, method, form=None):
        """Build a CardPayment or QRPayment for this order (see Payment.create)."""
        return Payment.create(method, order, form)

    def place_order(self, order, payment):
        """Attach the payment, confirm the order and return the stall preparation messages."""
        order.set_payment(payment)
        order.confirm()
        self.orders.append(order)
        return [stall.prepare_order(order) for stall in self.stalls_for(order)]

    def buyer_summary(self):
        grouped = {}
        for order in self.orders:
            grouped.setdefault(order.customer.user_id, []).append(order)
        return [
            (orders[0].customer, orders, sum(order.total for order in orders))
            for orders in grouped.values()
        ]

    def top_sellers(self, limit=5):
        """Rank dishes by portions sold in confirmed orders.

        Before anything is sold, each stall's signature (first) dish leads, so the
        slider shows a "best menu" instead of staying empty.
        """
        sold = {}
        for order in self.orders:
            for food, quantity in order.items:
                sold[id(food)] = sold.get(id(food), 0) + quantity
        ranked = []
        for stall_index, stall in enumerate(self.stalls):
            for food_index, food in enumerate(stall.menu):
                ranked.append({"stall_index": stall_index, "food_index": food_index,
                               "food": food, "stall": stall, "sold": sold.get(id(food), 0)})
        ranked.sort(key=lambda t: (-t["sold"], t["food_index"] != 0, t["stall_index"], t["food_index"]))
        return ranked[:limit]
