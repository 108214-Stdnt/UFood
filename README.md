# UFood - Sarawak Food Court

A food-court ordering prototype for the KMK2543 OOP project: three stalls with their real menus (Pak Abu Western, Yatt's Kitchen, Alfresco Corner @ UNIMAS), student discount, loyalty rewards, **Card (6 Malaysian banks) or DuitNow QR** payment, a text menu and a browser website. Payments are **simulated only** - never enter a real card number.

## Run it

1. Extract **all** files from the ZIP into a normal folder (do not run from inside the ZIP).
2. Open a terminal in the folder that contains `main.py` (Python 3.10+, no extra packages).
3. `python main.py` starts the website and opens your browser. `python main.py console` starts the text menu.
4. In Jupyter: open `UFood_Launcher.ipynb` from the project folder and run the launch cell; stop it with the `web.stop()` cell. After editing a `.py` file, restart the kernel.

## Which files do what?

| File | Role |
|---|---|
| `UFood_Launcher.ipynb` | The Jupyter launcher: run its first code cell to open the website |
| `main.py` | Entry point: `launch_web()` and `launch_console()` |
| `assets/photos/` | Stall photos and dish photos cropped from the menu boards |
| `ufood/__init__.py` | `APP_NAME` |
| `ufood/models.py` | Error family, `Customer`, `Student`, `FoodItem`, `Order`, `Reward`, `Payment`, `CardPayment`, `QRPayment` |
| `ufood/stalls.py` | `FoodStall` hierarchy and the three stalls |
| `ufood/menus.py` | The menu boards: dish names, prices and photo files |
| `ufood/catalog.py` | Sample stalls, menus and rewards |
| `ufood/service.py` | `UFoodService`: business rules used by both interfaces |
| `ufood/console.py` | `ConsoleApp` text menu |
| `ufood/web.py`, `ufood/web_ui.html` | Website server and page (HTML/CSS/JS editable) |
| `ufood/tour.py` | OOP Tour (menu option 7 and the website's OOP Tour page) |
| `docs/REQUIREMENTS_TABLE.md` | Appendix A: R1-R10 table (file, class, menu option) |
| `docs/APPENDIX_C_AI_USE_DRAFT.md` | Draft of the AI Use Declaration |
| `docs/UML_Architecture.png/.dot` | UML overview |
| `tests/test_ufood.py` | Automated checks |

## How ordering works (website)

1. Browse the stalls on the home page (search box and category chips at the top).
2. Open a stall, press **+** on a dish, and use **-** / **+** in the basket on the right.
3. Press **Go to checkout**, optionally apply a reward, pick Card or DuitNow QR, then **Pay & confirm order**.

## Rules in one place

- Student discount 10%; service charge 10%; SST 6%; 1 loyalty point per RM1 paid.
- The home-page slider shows the top-selling dishes (portions sold in confirmed orders). Until something sells it shows each stall's signature dish as "Best menu".
- Rewards: RM3 off (30 pts), RM6 off (60 pts), RM10 off (100 pts).
- An order needs a payment before it can be confirmed. Changing the cart drops any earlier payment.
- Card: 16 digits and a bank (Bank Rakyat, CIMB, Bank Islam, RHB, Maybank, Public Bank). QR: DuitNow QR only.

## Testing

`python -m unittest discover -s tests -v`
