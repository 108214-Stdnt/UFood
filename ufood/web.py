"""Browser interface for UFood: a small local website that calls UFoodService.

The page itself is in web_ui.html so the design can be edited without touching Python.
"""
import contextlib
import io
import json
import re
import threading
import webbrowser
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import APP_NAME
from .models import UFoodError
from .service import UFoodService
from .tour import run_oop_tour

PAGE_FILE = Path(__file__).with_name("web_ui.html")
PHOTO_DIR = Path(__file__).resolve().parent.parent / "assets" / "photos"


# 12. UFoodWeb connects the application to the browser interface.
# [R9] The website lives here, separate from the model classes.
class UFoodWeb:
    """Small local website that shows the stalls and takes orders through UFoodService."""
    def __init__(self, service=None):
        self.service = service or UFoodService()
        self.cart = None
        self.lock = threading.Lock()
        self.server = None
        self.thread = None
        self.url = None

    def page(self):
        html = PAGE_FILE.read_text(encoding="utf-8")
        html = html.replace("__NAME__", escape(APP_NAME))
        return html.encode("utf-8")

    @staticmethod
    def fail(message):
        return {"ok": False, "message": message}

    @staticmethod
    def succeed(message):
        return {"ok": True, "message": message}

    def api_state(self, data=None):
        customer = self.service.customer
        mine = []
        if customer:
            for order in self.service.orders_for(customer):
                mine.append({
                    "id": order.order_id, "status": order.status, "total": order.total,
                    "discount": order.discount,
                    "reward_name": order.reward.name if order.reward else "",
                    "reward_discount": order.reward_discount,
                    "payment": order.payment.describe() if order.payment else "",
                    "items": [{"name": food.name, "qty": qty, "amount": food.price * qty}
                              for food, qty in order.items],
                })
        buyers = [
            {"name": c.name, "id": c.user_id, "orders": len(orders),
             "spent": spent, "points": c.loyalty_points}
            for c, orders, spent in self.service.buyer_summary()
        ]
        cart_data = {"items": [], "subtotal": 0, "discount": 0, "reward_name": "",
                     "reward_discount": 0, "service": 0, "sst": 0, "total": 0}
        if self.cart and self.cart.items:
            cart_data = {
                "items": [{"name": food.name, "qty": qty, "amount": food.price * qty}
                          for food, qty in self.cart.items],
                "subtotal": self.cart.subtotal, "discount": self.cart.discount,
                "reward_name": self.cart.reward.name if self.cart.reward else "",
                "reward_discount": self.cart.reward_discount,
                "service": self.cart.service_charge,
                "sst": self.cart.sst, "total": self.cart.total,
            }
        return {
            "ok": True,
            "customer": None if not customer else {
                "name": customer.name, "id": customer.user_id, "points": customer.loyalty_points,
                "type": customer.customer_type},
            "stalls": [{"name": s.name, "specialty": s.specialty(), "location": s.location,
                        "photo": s.cover_photo(), "tags": list(s.tags),
                        "menu": [{"name": f.name, "price": f.price, "photo": f.photo, "category": f.category}
                                 for f in s.menu]}
                       for s in self.service.stalls],
            "stats": {"stalls": len(self.service.stalls),
                      "dishes": sum(len(st.menu) for st in self.service.stalls),
                      "orders": len(self.service.orders), "customers": len(self.service.customers)},
            "top": [{"stall": t["stall_index"], "food": t["food_index"], "name": t["food"].name,
                     "price": t["food"].price, "photo": t["food"].photo, "stall_name": t["stall"].name,
                     "sold": t["sold"], "badge": "Top seller" if t["sold"] else "Best menu"}
                    for t in self.service.top_sellers(5)],
            "rewards": [{"name": r.name, "cost": r.points_cost, "text": r.describe()}
                        for r in self.service.rewards],
            "cart": cart_data, "orders": mine, "buyers": buyers,
        }

    def api_register(self, data):
        try:
            customer, is_new = self.service.register(data.get("name", ""), data.get("id", ""),
                                                data.get("type", "Customer"))
        except UFoodError as error:
            return self.fail(str(error))
        if self.cart and self.cart.customer is not customer:
            self.cart = None
        return self.succeed(("Registered successfully: " if is_new else "Welcome back: ") + str(customer))

    def api_add(self, data):
        if not self.service.customer:
            return self.fail("Please register a customer first.")
        try:
            stall_index = int(data["stall"])
            food_index = int(data["food"])
            quantity = int(data["qty"])
            if not 0 <= stall_index < len(self.service.stalls):
                raise ValueError
            stall = self.service.stalls[stall_index]
            if not 0 <= food_index < len(stall.menu):
                raise ValueError
            food = stall.menu[food_index]
            if self.cart is None:
                self.cart = self.service.start_order()
            self.cart.add_item(food, quantity)
        except (KeyError, ValueError, TypeError, UFoodError) as error:
            return self.fail(str(error) if isinstance(error, UFoodError)
                             else "Please select a valid stall, food and quantity.")
        return self.succeed(f"Added {quantity} x {food.name}.")

    def api_remove(self, data=None):
        if not self.cart:
            return self.fail("Nothing to remove.")
        try:
            food, quantity = self.cart.remove_last_item()
        except UFoodError as error:
            return self.fail(str(error))
        return self.succeed(f"Removed {food.name}.")

    def api_remove_one(self, data):
        if not self.cart:
            return self.fail("Nothing to remove.")
        try:
            food = self.service.stalls[int(data["stall"])].menu[int(data["food"])]
            self.cart.remove_one(food)
        except (KeyError, ValueError, TypeError, IndexError):
            return self.fail("Please select a valid dish.")
        except UFoodError as error:
            return self.fail(str(error))
        return self.succeed(f"Removed one {food.name}.")

    def api_clear(self, data=None):
        if self.cart and self.cart.status == "Pending":
            self.cart.cancel()
        self.cart = None
        return self.succeed("Cart cleared.")

    def api_confirm(self, data=None):
        data = data or {}
        if not self.cart or not self.cart.items:
            return self.fail("Your cart is empty.")
        order = self.cart
        try:
            payment = self.service.create_payment(order, str(data.get("method", "")).strip(), data)
            preparation = "\n".join(self.service.place_order(order, payment))
        except UFoodError as error:
            return self.fail(str(error))
        used = f"Points used: {order.reward.points_cost}\n" if order.reward else ""
        notice = f"{payment.notice()}\n" if payment.notice() else ""
        message = (f"Order #{order.order_id} confirmed. Total: RM{order.total:.2f}\n"
                   f"Paid by: {payment.describe()}\n{notice}{used}"
                   f"Preparation:\n{preparation}\nLoyalty points: {order.customer.loyalty_points}")
        self.cart = None
        return self.succeed(message)

    def api_redeem(self, data):
        if not self.service.customer:
            return self.fail("Please register a customer first.")
        if not self.cart or not self.cart.items:
            return self.fail("Add items to your cart before redeeming a reward.")
        try:
            reward = self.service.find_reward(int(data["reward"]))
            self.cart.redeem(reward)
        except (KeyError, ValueError, TypeError):
            return self.fail("Please choose a reward.")
        except UFoodError as error:
            return self.fail(str(error))
        return self.succeed(f"Reward applied: {reward.name}.")

    def api_unredeem(self, data=None):
        if not self.cart or not self.cart.reward:
            return self.fail("No reward is applied.")
        self.cart.remove_reward()
        return self.succeed("Reward removed.")

    def api_end(self, data=None):
        # End the visit: drop any unfinished cart and log the customer out.
        if self.cart and self.cart.status == "Pending":
            self.cart.cancel()
        self.cart = None
        self.service.log_out()
        return self.succeed("Session ended.")

    def api_tour(self, data=None):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            run_oop_tour(self.service.stalls)
        return {"ok": True, "text": output.getvalue()}

    def dispatch(self, method, path, data):
        get_routes = {"/api/state": self.api_state, "/api/tour": self.api_tour}
        post_routes = {
            "/api/register": self.api_register, "/api/add": self.api_add,
            "/api/remove": self.api_remove, "/api/remove_one": self.api_remove_one, "/api/clear": self.api_clear,
            "/api/confirm": self.api_confirm, "/api/end": self.api_end,
            "/api/redeem": self.api_redeem, "/api/unredeem": self.api_unredeem,
        }
        handler = (get_routes if method == "GET" else post_routes).get(path)
        if handler is None:
            return None
        with self.lock:
            try:
                return handler(data)
            except Exception as error:
                return self.fail(f"Something went wrong: {error}")

    def make_handler(self):
        web = self

        # 13. Handler is nested inside UFoodWeb, but it is still a class.
        class Handler(BaseHTTPRequestHandler):
            """Answers browser requests: the page, dish photos and the JSON API."""
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)

            def log_message(self, *args):
                pass

            def send_payload(self, body, content_type, code=200):
                self.send_response(code)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def send_json(self, payload, code=200):
                self.send_payload(json.dumps(payload).encode("utf-8"),
                                  "application/json; charset=utf-8", code)

            def do_GET(self):
                if self.path in ("/", "/index.html"):
                    self.send_payload(web.page(), "text/html; charset=utf-8")
                    return
                if self.path.startswith("/photos/"):
                    name = self.path[len("/photos/"):]
                    photo = PHOTO_DIR / name
                    if re.fullmatch(r"[a-z0-9_]+\.jpg", name) and photo.is_file():
                        self.send_payload(photo.read_bytes(), "image/jpeg")
                    else:
                        self.send_json({"ok": False, "message": "Not found."}, 404)
                    return
                result = web.dispatch("GET", self.path, None)
                if result is None:
                    self.send_json({"ok": False, "message": "Not found."}, 404)
                else:
                    self.send_json(result)

            def do_POST(self):
                try:
                    length = int(self.headers.get("Content-Length", 0) or 0)
                    data = json.loads(self.rfile.read(length) or b"{}")
                except (ValueError, json.JSONDecodeError):
                    self.send_json({"ok": False, "message": "Bad request."}, 400)
                    return
                result = web.dispatch("POST", self.path, data)
                if result is None:
                    self.send_json({"ok": False, "message": "Not found."}, 404)
                else:
                    self.send_json(result)

        return Handler

    def start(self, open_browser=True):
        if self.server is not None:
            return
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.make_handler())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/"
        print(f"{APP_NAME} website is running at: {self.url}")
        if open_browser and not webbrowser.open(self.url):
            print("Copy the URL above into your browser.")
        print("To stop the website, call web.stop().")

    def wait(self):
        """Keep a script running while the website is up (Ctrl+C stops it)."""
        try:
            self.thread.join()
        except KeyboardInterrupt:
            self.stop()

    def stop(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
            print("Website stopped.")
