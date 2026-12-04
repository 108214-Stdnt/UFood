"""Text-menu interface for UFood.

This module only prints and reads input. All business rules live in UFoodService.
"""
from . import APP_NAME
from .models import CardPayment, UFoodError, ValidationError
from .service import UFoodService
from .tour import run_oop_tour


# [R9] The text menu lives here, separate from the model classes.
class ConsoleApp:
    """Menu-driven console application for customers."""

    def __init__(self, service=None):
        self.service = service or UFoodService()

    # [R7] static method: keeps asking until the customer types a whole number (never crashes).
    @staticmethod
    def read_int(prompt):
        while True:
            try:
                return int(input(prompt).strip())
            except ValueError:
                print("Please enter a whole number.")

    def banner(self):
        print("\n" + "=" * 60)
        print(APP_NAME.upper().center(60))
        print("=" * 60)

    def run(self):
        while True:
            self.banner()
            print("1. Register customer")
            print("2. View stalls")
            print("3. View menu")
            print("4. Create order")
            print("5. View my orders")
            print("6. View previous buyers")
            print("7. OOP Tour")
            print("8. Exit")
            choice = input("\nChoose an option: ").strip()
            try:
                if choice == "1":
                    self.register_customer()
                elif choice == "2":
                    self.show_stalls()
                elif choice == "3":
                    self.show_all_menus()
                elif choice == "4":
                    self.create_order()
                elif choice == "5":
                    self.show_orders()
                elif choice == "6":
                    self.show_previous_buyers()
                elif choice == "7":
                    run_oop_tour(self.service.stalls)
                elif choice == "8":
                    print(f"Thank you for using {APP_NAME}!")
                    break
                else:
                    print("Invalid menu choice.")
            except UFoodError as error:
                print(f"\nError: {error}")
            input("\nPress Enter to continue...")

    def register_customer(self):
        name = input("Customer name: ").strip()
        user_id = input("Customer ID: ").strip()
        is_student = input("Are you a student? Students get 10% off (y/n): ").strip().lower() == "y"
        customer, is_new = self.service.register(name, user_id, "Student" if is_student else "Customer")
        print(("Registered successfully: " if is_new else "Welcome back: ") + str(customer))

    def show_stalls(self):
        print("\n--- AVAILABLE STALLS ---")
        for index, stall in enumerate(self.service.stalls, start=1):
            print(f"{index}. {stall.name} - {stall.specialty()}")

    @staticmethod
    def show_menu(stall):
        print(f"\n--- {stall.name} ---")
        for index, food in enumerate(stall.menu, start=1):
            print(f"{index}. {food}")

    def show_all_menus(self):
        for stall in self.service.stalls:
            self.show_menu(stall)

    def choose_reward(self, order):
        points = self.service.customer.loyalty_points
        if points <= 0:
            return
        print(f"\nYou have {points} loyalty points. You can redeem a reward.")
        for number, reward in enumerate(self.service.rewards, start=1):
            print(f"{number}. {reward} - {reward.describe()}")
        print("0. No reward")
        choice = self.read_int("Choose reward: ")
        if choice == 0:
            return
        try:
            order.redeem(self.service.find_reward(choice - 1))
            print(f"Reward applied: {order.reward.name}")
        except UFoodError as error:
            print(error)

    def ask_payment(self, order):
        """Ask how the customer wants to pay. Returns (method, form fields) for the service."""
        print("\n--- PAYMENT ---")
        print(f"Amount to pay: RM{order.total:.2f}")
        print("1. Card")
        print("2. DuitNow QR")
        choice = self.read_int("Choose payment method: ")
        if choice == 1:
            for number, bank in enumerate(CardPayment.BANKS, start=1):
                print(f"{number}. {bank}")
            pick = self.read_int("Choose bank: ")
            if not 1 <= pick <= len(CardPayment.BANKS):
                raise ValidationError("Please choose a valid bank.")
            number = input("Card number (16 digits): ").strip()
            return "Card", {"card_number": number, "bank": CardPayment.BANKS[pick - 1]}
        if choice == 2:
            return "QR", {}
        raise ValidationError("Please choose 1 for Card or 2 for DuitNow QR.")

    def pay_and_confirm(self, order):
        """Keep asking for a payment until the order is confirmed or the customer gives up.

        Returns the stall preparation messages, or None if the customer gave up.
        """
        while True:
            try:
                method, form = self.ask_payment(order)
                payment = self.service.create_payment(order, method, form)
                if payment.notice():
                    print(payment.notice())
                return self.service.place_order(order, payment)
            except UFoodError as error:
                print(f"\nPayment problem: {error}")
                if input("Try again? (y/n): ").strip().lower() != "y":
                    return None

    def create_order(self):
        service = self.service
        if service.customer is None:
            print("Please register a customer first.")
            return
        order = service.start_order()
        while True:
            self.show_all_menus()
            print("\nEnter 0 when finished.")
            stall_number = self.read_int(f"Choose stall (1-{len(service.stalls)}): ")
            if stall_number == 0:
                break
            if not 1 <= stall_number <= len(service.stalls):
                print("Invalid stall.")
                continue
            stall = service.stalls[stall_number - 1]
            self.show_menu(stall)
            food_number = self.read_int("Choose food number: ")
            if not 1 <= food_number <= len(stall.menu):
                print("Invalid food.")
                continue
            quantity = self.read_int("Quantity: ")
            try:
                order.add_item(stall.menu[food_number - 1], quantity)
                print("Item added.")
            except UFoodError as error:
                print(error)

        if not order.items:
            order.cancel()
            print("No items were added.")
            return

        self.choose_reward(order)
        self.show_summary(order)

        lines = None
        if input("\nProceed to payment? (y/n): ").strip().lower() == "y":
            lines = self.pay_and_confirm(order)
        if lines is None:
            order.cancel()
            print("Order cancelled.")
            return
        print("\nPayment successful. Order confirmed.")
        print(f"Paid by: {order.payment.describe()}")
        if order.reward:
            print(f"Points used: {order.reward.points_cost}")
        for line in lines:
            print(line)
        print(f"Loyalty points: {service.customer.loyalty_points}")

    def show_summary(self, order):
        customer = self.service.customer
        print("\n--- ORDER SUMMARY ---")
        for food, quantity in order.items:
            print(f"{food.name} x {quantity} = RM{food.price * quantity:.2f}")
        print(f"Subtotal: RM{order.subtotal:.2f}")
        if order.discount:
            print(f"{customer.customer_type} discount ({customer.discount_rate():.0%}): -RM{order.discount:.2f}")
        if order.reward_discount:
            print(f"Reward ({order.reward.name}): -RM{order.reward_discount:.2f}")
        print(f"Service charge (10%): RM{order.service_charge:.2f}")
        print(f"SST (6%): RM{order.sst:.2f}")
        print(f"TOTAL: RM{order.total:.2f}")

    def show_orders(self):
        customer = self.service.customer
        if customer is None:
            print("Please register a customer first.")
            return
        orders = self.service.orders_for(customer)
        if not orders:
            print(f"No orders yet for {customer.name}.")
            return
        for order in orders:
            print(f"\n{order}")
            for food, quantity in order.items:
                print(f" {food.name} x {quantity}")
            print(f" Total: RM{order.total:.2f}")
            if order.payment:
                print(f" Paid by: {order.payment.describe()}")

    def show_previous_buyers(self):
        summary = self.service.buyer_summary()
        if not summary:
            print("No previous buyers yet.")
            return
        print("\n--- PREVIOUS BUYERS ---")
        for number, (customer, orders, spent) in enumerate(summary, start=1):
            print(f"{number}. {customer.name} ({customer.user_id})")
            print(f" Orders: {len(orders)} | Total spent: RM{spent:.2f} "
                  f"| Loyalty points: {customer.loyalty_points}")
        print(f"\nTotal buyers: {len(summary)}")
