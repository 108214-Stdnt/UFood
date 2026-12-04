"""Domain classes for UFood: errors, customers, food, orders, rewards and payments.

These classes never print or read input. The text menu and the website reach them
through UFoodService. See docs/REQUIREMENTS_TABLE.md for the R1-R10 table.
"""
from abc import ABC, abstractmethod


# [R8] Own exceptions: one base class (UFoodError) and three children.
class UFoodError(Exception):
    """Base class for every UFood error."""
    error_count = 0  # [R2] class attribute: how many UFood errors were raised

    def __init__(self, message="UFood error."):
        super().__init__(message)
        UFoodError.error_count += 1


class ValidationError(UFoodError):
    """Raised when a value (name, price, points, quantity, card number, stall type) breaks a rule."""

    def __init__(self, message="Invalid value."):
        super().__init__(message)


class OrderError(UFoodError):
    """Raised when an order or payment is in the wrong state for an action."""

    def __init__(self, message="Order problem."):
        super().__init__(message)


class RewardError(UFoodError):
    """Raised when a reward cannot be redeemed (not enough points, not applicable)."""

    def __init__(self, message="Reward problem."):
        super().__init__(message)


# [R1] Customer, Order, FoodItem, Reward and Payment work together through UFoodService.
class Customer:
    """A food court customer who earns loyalty points and can redeem rewards."""
    total_customers = 0  # [R2] class attribute (counter)
    customer_type = "Customer"

    def __init__(self, name, user_id):
        self._name = ""
        self._user_id = ""
        self._loyalty_points = 0
        self.name = name
        self.user_id = user_id
        Customer.total_customers += 1

    @property
    def name(self):
        return self._name

    # [R3] Rule: the customer name must be non-empty text.
    @name.setter
    def name(self, value):
        value = value.strip() if isinstance(value, str) else ""
        if not value:
            raise ValidationError("Name cannot be empty.")
        self._name = value

    @property
    def user_id(self):
        return self._user_id

    # [R3] Rule: the customer ID must be non-empty text.
    @user_id.setter
    def user_id(self, value):
        value = value.strip() if isinstance(value, str) else ""
        if not value:
            raise ValidationError("Customer ID cannot be empty.")
        self._user_id = value

    @property
    def loyalty_points(self):
        return self._loyalty_points

    # [R3] Rule: loyalty points must be a whole number of 0 or more.
    @loyalty_points.setter
    def loyalty_points(self, value):
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValidationError("Loyalty points must be a whole number of 0 or more.")
        self._loyalty_points = value

    def add_points(self, points):
        if isinstance(points, bool) or not isinstance(points, int) or points < 0:
            raise ValidationError("Points to add must be a whole number of 0 or more.")
        self.loyalty_points += points

    def spend_points(self, points):
        if isinstance(points, bool) or not isinstance(points, int) or points <= 0:
            raise ValidationError("Points to spend must be a whole number above 0.")
        if points > self.loyalty_points:
            raise RewardError(f"Not enough loyalty points. You have {self.loyalty_points}, "
                              f"but this reward costs {points}.")
        self.loyalty_points -= points

    def discount_rate(self):
        # [R6] polymorphism: a normal customer gets no discount; Student overrides this.
        return 0.0

    def __str__(self):
        return f"{self.name} ({self.user_id}) - {self.customer_type}"


# [R5] Inheritance: Customer -> Student (uses super().__init__).
class Student(Customer):
    """A student customer: gets a 10% discount on every order."""
    customer_type = "Student"
    DISCOUNT_RATE = 0.10
    total_students = 0

    def __init__(self, name, user_id):
        super().__init__(name, user_id)
        Student.total_students += 1

    def discount_rate(self):
        return self.DISCOUNT_RATE


# 3. FoodItem stores menu item details and validates prices.
class FoodItem:
    """One dish on a stall's menu, with a validated price and a photo file."""
    item_count = 0

    def __init__(self, name, price, category, photo=""):
        self._name = ""
        self._price = 0
        self.name = name
        self.category = category
        self.photo = photo  # file name inside assets/photos
        self.price = price
        FoodItem.item_count += 1

    @property
    def name(self):
        return self._name

    # [R3] Rule: the food name must be non-empty text.
    @name.setter
    def name(self, value):
        value = str(value).strip() if value is not None else ""
        if not value:
            raise ValidationError("Food name cannot be empty.")
        self._name = value

    # [R7] static method: used by the price setter below.
    @staticmethod
    def validate_price(value):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ValidationError("Price must be greater than RM0.00.")
        return round(float(value), 2)

    @property
    def price(self):
        return self._price

    # [R3] Rule: the price must be a number greater than RM0.00.
    @price.setter
    def price(self, value):
        self._price = self.validate_price(value)

    def __str__(self):
        return f"{self.name} - RM{self.price:.2f}"


# 4. Order stores (food, quantity) pairs instead of using an OrderItem class.
class Order:
    """A basket of dishes for one customer, with discount, charges, a reward and a payment."""
    next_id = 1  # [R2] class attribute (counter)
    SERVICE_RATE = 0.10
    SST_RATE = 0.06
    STATUSES = ("Pending", "Confirmed", "Cancelled")
    MAX_QUANTITY = 99

    def __init__(self, customer):
        self.order_id = Order.next_id
        Order.next_id += 1
        self.customer = customer
        self.items = []
        self.reward = None
        self.payment = None  # 0..1 Payment: chosen just before the order is confirmed
        self._status = "Pending"

    @property
    def status(self):
        return self._status

    # [R3] Rule: the status must be Pending, Confirmed or Cancelled.
    @status.setter
    def status(self, value):
        if value not in Order.STATUSES:
            raise OrderError("Invalid order status.")
        self._status = value

    def _drop_payment(self):
        # Any change to the cart changes the total, so an old payment is no longer valid.
        self.payment = None

    def add_item(self, food, quantity):
        if self.status != "Pending":
            raise OrderError("Only pending orders can be changed.")
        if isinstance(quantity, bool) or not isinstance(quantity, int) or not 1 <= quantity <= self.MAX_QUANTITY:
            raise ValidationError("Quantity must be a whole number from 1 to 99.")
        # Adding the same dish again increases its quantity instead of making a second line.
        for index, (item, existing) in enumerate(self.items):
            if item is food:
                if existing + quantity > self.MAX_QUANTITY:
                    raise ValidationError("Quantity must be a whole number from 1 to 99.")
                self.items[index] = (item, existing + quantity)
                break
        else:
            self.items.append((food, quantity))
        self._drop_payment()

    def remove_last_item(self):
        if self.status != "Pending":
            raise OrderError("Only pending orders can be changed.")
        if not self.items:
            raise OrderError("There are no items to remove.")
        item = self.items.pop()
        self._drop_payment()
        return item

    def remove_one(self, food):
        """Take one portion of a dish out of the basket (used by the minus button)."""
        if self.status != "Pending":
            raise OrderError("Only pending orders can be changed.")
        for index, (item, quantity) in enumerate(self.items):
            if item is food:
                if quantity > 1:
                    self.items[index] = (item, quantity - 1)
                else:
                    self.items.pop(index)
                self._drop_payment()
                return
        raise OrderError("That dish is not in the basket.")

    def redeem(self, reward):
        if self.status != "Pending":
            raise OrderError("Only pending orders can be changed.")
        if not self.items:
            raise OrderError("Add items to the cart before redeeming a reward.")
        if self.customer.loyalty_points < reward.points_cost:
            raise RewardError(f"Not enough loyalty points. You have {self.customer.loyalty_points}, "
                              f"but this reward costs {reward.points_cost}.")
        if reward.value(self) <= 0:
            raise RewardError("This reward does not apply to the items in your cart.")
        self.reward = reward
        self._drop_payment()

    def remove_reward(self):
        if self.status != "Pending":
            raise OrderError("Only pending orders can be changed.")
        self.reward = None
        self._drop_payment()

    def set_payment(self, payment):
        if self.status != "Pending":
            raise OrderError("Only pending orders can be changed.")
        if not isinstance(payment, Payment) or payment.order is not self:
            raise OrderError("This payment does not belong to this order.")
        if payment.amount != self.total:
            raise OrderError("Payment amount does not match the order total.")
        self.payment = payment

    @property
    def subtotal(self):
        return round(sum(food.price * qty for food, qty in self.items), 2)

    @property
    def discount(self):
        # Polymorphism: each customer type decides its own discount rate.
        return round(self.subtotal * self.customer.discount_rate(), 2)

    @property
    def reward_discount(self):
        # The reward works out its own value for this order.
        if self.reward is None:
            return 0.0
        room = self.subtotal - self.discount
        return round(max(0.0, min(self.reward.value(self), room)), 2)

    @property
    def taxable_amount(self):
        return round(self.subtotal - self.discount - self.reward_discount, 2)

    @property
    def service_charge(self):
        return round(self.taxable_amount * self.SERVICE_RATE, 2)

    @property
    def sst(self):
        return round(self.taxable_amount * self.SST_RATE, 2)

    @property
    def total(self):
        return round(self.taxable_amount + self.service_charge + self.sst, 2)

    def confirm(self):
        if self.status != "Pending":
            raise OrderError("This order cannot be confirmed in its current state.")
        if not self.items:
            raise OrderError("Cannot confirm an empty order.")
        if self.payment is None:
            raise OrderError("Choose a payment method before confirming the order.")
        if self.payment.amount != self.total:
            raise OrderError("Payment amount does not match the order total. Please pay again.")
        if self.reward is not None:
            if self.reward.value(self) <= 0:
                raise RewardError("This reward does not apply to the items in your cart.")
            if self.customer.loyalty_points < self.reward.points_cost:
                raise RewardError(f"Not enough loyalty points. You have {self.customer.loyalty_points}, "
                                  f"but this reward costs {self.reward.points_cost}.")
        # Take the money first. If the payment fails nothing else has changed yet.
        self.payment.pay()
        if self.reward is not None:
            self.customer.spend_points(self.reward.points_cost)
        self.status = "Confirmed"
        self.customer.add_points(int(self.total // 1))

    def cancel(self):
        if self.status == "Confirmed":
            raise OrderError("A confirmed order cannot be cancelled.")
        self.status = "Cancelled"

    def __str__(self):
        return f"Order #{self.order_id} - {self.customer.name} - {self.status}"


# 4b. Reward: loyalty points can be redeemed for a fixed amount off the order.
class Reward:
    """A loyalty reward: spend points to take a fixed amount off an order."""
    total_rewards = 0

    def __init__(self, name, points_cost, amount):
        self._name = ""
        self._points_cost = 0
        self.name = name
        self.points_cost = points_cost
        if isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount <= 0:
            raise ValidationError("Discount amount must be greater than RM0.00.")
        self.amount = round(float(amount), 2)
        Reward.total_rewards += 1

    @property
    def name(self):
        return self._name

    # [R3] Rule: the reward name must be non-empty text.
    @name.setter
    def name(self, value):
        value = value.strip() if isinstance(value, str) else ""
        if not value:
            raise ValidationError("Reward name cannot be empty.")
        self._name = value

    @property
    def points_cost(self):
        return self._points_cost

    # [R3] Rule: a reward must cost a whole number of points above 0.
    @points_cost.setter
    def points_cost(self, value):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValidationError("Reward cost must be a whole number of points above 0.")
        self._points_cost = value

    def value(self, order):
        return self.amount

    def describe(self):
        return f"RM{self.amount:.2f} off your order"

    def __str__(self):
        return f"{self.name} ({self.points_cost} pts)"


# [R4] Abstract class (abc): Payment has two @abstractmethod, pay() and describe().
class Payment(ABC):
    """Abstract parent of every payment method. An order is paid once, before it is confirmed."""
    next_id = 1  # [R2] class attribute (counter)
    STATUSES = ("Unpaid", "Paid")
    method_name = "Payment"

    def __init__(self, order):
        if order.status != "Pending":
            raise OrderError("Only pending orders can be paid.")
        if not order.items:
            raise OrderError("Cannot pay for an empty order.")
        self.payment_id = Payment.next_id
        Payment.next_id += 1
        self._order = order
        self._amount = order.total
        self._status = "Unpaid"

    @property
    def order(self):
        return self._order

    @property
    def amount(self):
        return self._amount

    @property
    def status(self):
        return self._status

    # [R3] Rule: the payment status must be Unpaid or Paid.
    @status.setter
    def status(self, value):
        if value not in Payment.STATUSES:
            raise ValidationError("Invalid payment status.")
        self._status = value

    def _mark_paid(self):
        if self.status == "Paid":
            raise OrderError("This payment has already been made.")
        self.status = "Paid"

    @abstractmethod
    def pay(self):
        raise NotImplementedError

    @abstractmethod
    def describe(self):
        raise NotImplementedError

    # [R7] class method: builds the right Payment subclass from a method name (Card or QR)
    # [R7] class method: builds the right Payment subclass from a method name (Card or QR).
    @classmethod
    def create(cls, method, order, form=None):
        registered = {"card": CardPayment, "qr": QRPayment}
        payment_class = registered.get(str(method).strip().lower())
        if payment_class is None:
            raise ValidationError("Please choose Card or QR code payment.")
        return payment_class.from_form(order, form or {})

    @classmethod
    def from_form(cls, order, form):
        """Build this payment from form fields. Each subclass picks the fields it needs."""
        return cls(order)

    def notice(self):
        """A message to show the customer after choosing this payment (none by default)."""
        return ""

    def __str__(self):
        return f"Payment #{self.payment_id} - {self.method_name} - {self.status}"


# [R5] Inheritance: Payment -> CardPayment (super().__init__). [R6] pay() and describe() differ per payment.
class CardPayment(Payment):
    """Pay with a 16 digit card from a supported Malaysian bank."""
    method_name = "Card"
    BANKS = ("Bank Rakyat", "CIMB", "Bank Islam", "RHB", "Maybank", "Public Bank")

    def __init__(self, order, card_number, bank="Maybank"):
        super().__init__(order)
        self._card_number = ""
        self._bank = ""
        self.card_number = card_number
        self.bank = bank

    @property
    def card_number(self):
        return self._card_number

    # [R3] Rule: the card number must be exactly 16 digits (spaces and dashes are ignored).
    @card_number.setter
    def card_number(self, value):
        digits = str(value).replace(" ", "").replace("-", "") if value is not None else ""
        if not digits.isdigit() or len(digits) != 16:
            raise ValidationError("Card number must be exactly 16 digits.")
        self._card_number = digits

    @property
    def bank(self):
        return self._bank

    # [R3] Rule: the bank must be one of the supported Malaysian banks (any capital letters are fine).
    @bank.setter
    def bank(self, value):
        value = str(value).strip().lower() if value is not None else ""
        match = next((name for name in self.BANKS if name.lower() == value), None)
        if match is None:
            raise ValidationError("Bank must be one of: " + ", ".join(self.BANKS) + ".")
        self._bank = match

    @classmethod
    def from_form(cls, order, form):
        return cls(order, form.get("card_number", ""), form.get("bank", ""))

    @property
    def masked_number(self):
        return "**** **** **** " + self._card_number[-4:]

    def validate_card(self):
        return len(self._card_number) == 16 and self._card_number.isdigit()

    def pay(self):
        if not self.validate_card():
            raise ValidationError("Card could not be verified.")
        self._mark_paid()
        return True

    def describe(self):
        return f"{self.bank} card {self.masked_number} - RM{self.amount:.2f}"


# [R5] Inheritance: Payment -> QRPayment (super().__init__). [R6] pay() and describe() differ per payment.
class QRPayment(Payment):
    """Pay by scanning a DuitNow QR code."""
    method_name = "QR"
    qr_provider = "DuitNow QR"

    def __init__(self, order):
        super().__init__(order)
        self.reference_no = f"QR{self.payment_id:04d}"

    def notice(self):
        return f"Scan this DuitNow QR code: {self.generate_qr()}"

    def generate_qr(self):
        return f"QR|{self.qr_provider}|{self.reference_no}|RM{self.amount:.2f}"

    def pay(self):
        self._mark_paid()
        return True

    def describe(self):
        return f"{self.qr_provider} ref {self.reference_no} - RM{self.amount:.2f}"
