"""OOP tour: a printed walk through the course concepts using real UFood objects."""
from abc import ABC

from .models import (CardPayment, Customer, FoodItem, Order, OrderError, Payment, QRPayment,
                     Reward, RewardError, Student, UFoodError, ValidationError)
from .stalls import (AlfrescoCornerStall, FoodStall, NoodleStall, PakAbuWesternStall,
                     WesternStall, YattsKitchenStall)


def run_oop_tour(stalls):
    # Imported here so tour.py and the interface modules do not import each other at load time.
    from .console import ConsoleApp
    from .service import UFoodService
    from .web import UFoodWeb

    print("\n" + "=" * 60)
    print("UFOOD OOP TOUR")
    print("=" * 60)

    classes = (UFoodError, ValidationError, OrderError, RewardError,
               Customer, Student, FoodItem, Order, Reward,
               Payment, CardPayment, QRPayment,
               FoodStall, NoodleStall, WesternStall,
               YattsKitchenStall, PakAbuWesternStall, AlfrescoCornerStall,
               UFoodService, ConsoleApp, UFoodWeb)

    print("\n[R1] Classes and objects")
    customer = Customer("Demo Customer", "DEMO01")
    food = FoodItem("Demo Laksa", 8.00, "Demo")
    order = Order(customer)
    print(f"Created: {customer}")
    print(f"Created: {food}")
    print(f"Created: {order}")
    print("Stalls: " + ", ".join(stall.name for stall in stalls))
    print(f"Classes in the design: {len(classes)} (plus the nested web Handler)")
    print("Classes: " + ", ".join(cls.__name__ for cls in classes))

    print("\n[R2] Constructors and class attributes")
    print(f"Food items created: {FoodItem.item_count}")
    print(f"Customers created: {Customer.total_customers}")
    print(f"Stalls created: {FoodStall.stall_count}")
    print(f"Next order number: {Order.next_id}")
    print(f"Next payment number: {Payment.next_id}")
    print(f"Service charge: {Order.SERVICE_RATE:.0%}; SST: {Order.SST_RATE:.0%}")
    print(f"Errors raised so far: {UFoodError.error_count}")
    print("Every class defines __init__: " + str(all("__init__" in vars(cls) for cls in classes)))

    print("\n[R3] Encapsulation and validation")
    print(f"Initial loyalty points: {customer.loyalty_points}")
    customer.loyalty_points = 10
    print(f"Updated loyalty points: {customer.loyalty_points}")
    print("Protected fields: Customer._name, Customer._user_id, Customer._loyalty_points, "
          "FoodItem._name, FoodItem._price, Order._status, Payment._amount, "
          "CardPayment._card_number")
    tests = [
        ("invalid price", lambda: setattr(food, "price", -5)),
        ("invalid points", lambda: setattr(customer, "loyalty_points", -1)),
        ("invalid quantity", lambda: order.add_item(food, 0)),
        ("invalid status", lambda: setattr(order, "status", "Lost")),
        ("empty customer name", lambda: setattr(customer, "name", " ")),
        ("empty food name", lambda: setattr(food, "name", " ")),
    ]
    for label, action in tests:
        try:
            action()
            print(f"Unexpectedly accepted {label}.")
        except UFoodError as error:
            print(f"Rejected {label} ({type(error).__name__}): {error}")

    print("\n[R4] Abstraction")
    print("FoodStall is abstract and cannot be instantiated directly.")
    print("Abstract methods: " + ", ".join(sorted(FoodStall.__abstractmethods__)))
    print("Implemented by: " + ", ".join(cls.__name__ for cls in FoodStall.leaf_classes()))
    print("Payment is abstract too and cannot be instantiated directly.")
    print("Abstract methods: " + ", ".join(sorted(Payment.__abstractmethods__)))
    print("Implemented by: " + ", ".join(cls.__name__ for cls in Payment.__subclasses__()))

    print("\n[R5] Inheritance")
    for leaf in FoodStall.leaf_classes():
        chain = [cls.__name__ for cls in leaf.__mro__ if cls not in (ABC, object)]
        print(f"{' -> '.join(chain)}  (depth {len(chain) - 1})")
    print("Concrete child classes: " + ", ".join(cls.__name__ for cls in FoodStall.leaf_classes()))
    print("Each child calls super().__init__() to pass its details up the chain.")
    print(" -> ".join(c.__name__ for c in Student.__mro__ if c is not object) + "  (a Student IS-A Customer)")
    for child in Payment.__subclasses__():
        print(" -> ".join(c.__name__ for c in child.__mro__ if c not in (ABC, object))
              + f"  (a {child.__name__} IS-A Payment)")
    print(YattsKitchenStall().describe())

    print("\n[R6] Polymorphism: calling prepare_order() on 3 stalls, discount_rate() on 2 customers, describe() on 2 payments")
    order.add_item(stalls[0].menu[0], 1)
    for stall in stalls:
        print(stall.prepare_order(order))
    for person in (customer, Student("Demo Student", "STU01")):
        print(f"{person.customer_type} discount rate: {person.discount_rate():.0%}")
    order.add_item(food, 1)
    rewards = [Reward("RM3 off", 30, 3.00), Reward("RM6 off", 60, 6.00)]
    for reward in rewards:
        print(f"{reward} -> {reward.describe()} "
              f"(worth RM{reward.value(order):.2f} on this order)")
    try:
        order.redeem(rewards[0])
    except RewardError as error:
        print(f"Redeem rejected ({type(error).__name__}): {error}")
    customer.add_points(100)
    order.redeem(rewards[0])
    print(f"Redeemed {order.reward.name}: reward discount RM{order.reward_discount:.2f}, "
          f"new total RM{order.total:.2f}")
    demo_order = Order(customer)
    demo_order.add_item(food, 2)
    payments = [CardPayment(demo_order, "1234 5678 9012 3456", "Maybank"),
                QRPayment(demo_order)]
    for payment in payments:
        print(f"{payment.method_name} payment: {payment.describe()}")
    print("QR code text: " + payments[1].generate_qr())
    demo_order.set_payment(payments[0])
    demo_order.confirm()
    print(f"Order #{demo_order.order_id} is {demo_order.status}; "
          f"payment status: {demo_order.payment.status}")

    print("\n[R7] Class and static methods")
    sample = FoodStall.create_sample_stall("yatts")
    print(f"Factory created: {sample.name}")
    print(f"Static price validation: RM{FoodItem.validate_price(5):.2f}")
    fresh = Order(customer)
    fresh.add_item(food, 1)
    print(f"Payment factory created: {Payment.create('QR', fresh).describe()}")

    print("\n[R8] Exceptions: bad input is caught by our own error classes, so the program never crashes")
    print("Error family: UFoodError -> " + ", ".join(cls.__name__ for cls in UFoodError.__subclasses__()))
    failures = [
        ("bad price", lambda: FoodItem("Invalid food", -5, "Test")),
        ("empty order", lambda: Order(customer).confirm()),
        ("unknown stall", lambda: FoodStall.create_sample_stall("sushi")),
        ("redeem without points", lambda: (lambda o: (o.add_item(food, 1), o.redeem(rewards[0])))(
            Order(Customer("Poor Guy", "P01")))),
        ("bad card number", lambda: CardPayment(order, "1234")),
        ("unknown bank", lambda: CardPayment(order, "1234 5678 9012 3456", "FakeBank")),
        ("confirm without payment", lambda: (lambda o: (o.add_item(food, 1), o.confirm()))(
            Order(customer))),
        ("paying twice", lambda: payments[0].pay()),
    ]
    for label, action in failures:
        try:
            action()
        except ValidationError as error:
            print(f"Recovered from {label} - ValidationError: {error}")
        except OrderError as error:
            print(f"Recovered from {label} - OrderError: {error}")
        except UFoodError as error:
            print(f"Recovered from {label} - {type(error).__name__} (caught by the base class): {error}")
    print(f"Errors raised in total: {UFoodError.error_count}")

    print("\n[R9] User interfaces")
    print("The project provides both a Python text menu (console.py) and a browser-based website (web.py).")
    print("Both call UFoodService, so the model classes never print or read input.")

    print("\n[R10] Code organisation: several .py files, a main.py and a docstring in every class")
    print("Every class has a docstring: " + str(all(cls.__doc__ for cls in classes)))
    print("The code is split into modules inside the ufood package:")
    print("models.py (errors, Customer, Student, FoodItem, Order, Reward, Payment family),")
    print("stalls.py (stall hierarchy), catalog.py (sample data), service.py (business rules),")
    print("console.py (text menu), web.py + web_ui.html (website), tour.py (this tour).")
    print("main.py is the entry point.")
    print("Student is a Customer subclass that overrides discount_rate().")

    print("\nOOP Tour complete.")
    print("=" * 60)
