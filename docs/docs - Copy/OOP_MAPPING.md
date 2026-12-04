# R1-R10 - code map for the lecturer

Every requirement is implemented in the model, stall and service modules. The OOP Tour (`ufood/tour.py`, menu option 7 / the website's OOP Tour page) prints this evidence from live objects. The Group DNA code is `GROUP_DNA` in `ufood/__init__.py`.

| ID | Requirement | Where UFood demonstrates it | How to verify |
|---|---|---|---|
| R1 | Meaningful classes and interacting objects | `models.py`: `UFoodError`, `ValidationError`, `OrderError`, `RewardError`, `Customer`, `Student`, `FoodItem`, `Order`, `Reward`, `Payment`, `CardPayment`, `QRPayment`. `stalls.py`: `FoodStall`, `NoodleStall`, `WesternStall`, `YattsKitchenStall`, `PakAbuWesternStall`, `AlfrescoCornerStall`. `service.py`: `UFoodService`. `console.py`: `ConsoleApp`. `web.py`: `UFoodWeb` (+ nested `Handler`). | `UFoodService` creates stalls, customers, orders and payments that call each other. |
| R2 | `__init__` in every class and class attributes | Every class has a constructor. Class attributes: `Customer.total_customers`, `Order.SERVICE_RATE`, `Order.SST_RATE`, `Payment.next_id`, `FoodStall.stall_count`, `UFoodError.error_count`. | Tour section R2 prints the shared counters. |
| R3 | Private/protected attributes with validating properties | `Customer._name/_user_id/_loyalty_points`, `FoodItem._name/_price`, `Reward._name/_points_cost`, `Order._status`, `Payment._amount/_status`, `CardPayment._card_number/_bank` | Assign a bad value (negative price, 4-digit card, unknown bank) and see a `ValidationError`. |
| R4 | Abstract base class with 2+ abstract methods | `FoodStall`: `prepare_order()`, `specialty()`. `Payment`: `pay()`, `describe()`. | `FoodStall(...)` or `Payment(order)` raises `TypeError`. |
| R5 | Inheritance depth >= 2, `super()` | `FoodStall -> NoodleStall -> YattsKitchenStall`, `FoodStall -> WesternStall -> PakAbuWesternStall / AlfrescoCornerStall`, `Customer -> Student`, `Payment -> CardPayment / QRPayment`. All constructors call `super().__init__()`. | Tour section R5 prints each chain and depth. |
| R6 | Polymorphism | A list of stalls answers `prepare_order()` differently; `Customer.discount_rate()` vs `Student.discount_rate()`; `CardPayment.describe()` vs `QRPayment.describe()`. | Tour section R6. |
| R7 | Class method and static method, both used | Class methods `FoodStall.create_sample_stall()`, `FoodStall.leaf_classes()`, `Payment.create()` (used by `UFoodService.create_payment`). Static methods `FoodItem.validate_price()`, `ConsoleApp.read_int()`. | Tour section R7. |
| R8 | Custom exception hierarchy | `UFoodError` with children `ValidationError`, `OrderError`, `RewardError`; raised in the models and caught in `console.py` and `web.py` so bad input never crashes the app. | Try an empty order, a bad card number or a reward without enough points. |
| R9 | User interface separate from the model | `console.py` (text menu) and `web.py` + `web_ui.html` (website) only call `UFoodService`. Model classes never print or read input. | Change a label in `web_ui.html` without touching a model class. |
| R10 | Several modules, clear `main.py`, docstrings, PEP 8 | `main.py` -> `ufood/` package: `models`, `stalls`, `catalog`, `service`, `console`, `web`, `tour`. | Trace `main.py -> UFoodWeb / ConsoleApp -> UFoodService -> models + stalls`. |

## UML

`docs/UML_Architecture.png` (source: `UML_Architecture.dot`) is a high-level class and module overview.
