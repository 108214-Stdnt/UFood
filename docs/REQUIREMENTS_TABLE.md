# Appendix A - Requirements Table (KMK2213 group project)

Fill in the last column with the member who wrote each item. In the live program, menu option **7. OOP Tour** (or the website's OOP Tour page) prints every item below with its `[R#]` tag. Search the code for `# [R6]` and so on to find each one.

| Item | File | Class / method | Menu option that shows it | Written by |
|---|---|---|---|---|
| R1 | `ufood/service.py`, `models.py`, `stalls.py` | 21 classes. `UFoodService` links `Customer`, `Student`, `Order`, `FoodItem`, `Reward`, `Payment`, the stalls | 4 Create order | |
| R2 | `ufood/models.py`, `stalls.py` | `__init__` in every class. Class attributes: `Customer.total_customers`, `Order.next_id`, `Payment.next_id`, `FoodStall.stall_count`, `UFoodError.error_count` | 7 OOP Tour | |
| R3 | `ufood/models.py` | Private attributes with `@property` setters: `Customer._name / _user_id / _loyalty_points`, `FoodItem._price`, `Order._status`, `Payment._status`, `CardPayment._card_number / _bank`, `Reward._points_cost` | 1 Register (empty name), 4 Create order (bad card number) | |
| R4 | `ufood/stalls.py`, `models.py` | `FoodStall` (`prepare_order`, `specialty`) and `Payment` (`pay`, `describe`) | 7 OOP Tour | |
| R5 | `ufood/stalls.py`, `models.py` | `FoodStall -> NoodleStall -> YattsKitchenStall`; `FoodStall -> WesternStall -> PakAbuWesternStall / AlfrescoCornerStall`; `Payment -> CardPayment / QRPayment`; `Customer -> Student`. All use `super().__init__()` | 7 OOP Tour | |
| R6 | `ufood/stalls.py`, `models.py`, `tour.py` | One loop calls `prepare_order()` on every stall; also `discount_rate()` (Customer / Student) and `describe()` (CardPayment / QRPayment). No `isinstance` checks | 4 Create order (stalls prepare the order), 7 OOP Tour | |
| R7 | `ufood/stalls.py`, `models.py`, `console.py` | `@classmethod`: `FoodStall.create_sample_stall`, `FoodStall.leaf_classes`, `Payment.create`. `@staticmethod`: `FoodItem.validate_price`, `ConsoleApp.read_int` | 7 OOP Tour, 4 Create order | |
| R8 | `ufood/models.py` | `UFoodError` (base) with `ValidationError`, `OrderError`, `RewardError`; caught in `console.py` and `web.py` | 4 Create order (bad input), 7 OOP Tour | |
| R9 | `ufood/console.py`, `web.py`, `web_ui.html` | Text menu and website call `UFoodService`; the model classes never print or read input | Every option | |
| R10 | `main.py`, `ufood/*.py` | Several `.py` files, `main.py` starts the program, every class has a docstring | Run `python main.py console` | |
