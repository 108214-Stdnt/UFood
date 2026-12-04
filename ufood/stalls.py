"""Food stall hierarchy: abstract FoodStall, two middle classes and three concrete stalls."""
from abc import ABC, abstractmethod

from .menus import ALFRESCO_MENU, PAK_ABU_MENU, YATTS_MENU
from .models import FoodItem, ValidationError


# [R4] Abstract class (abc): FoodStall has two @abstractmethod, prepare_order() and specialty().
class FoodStall(ABC):
    """Abstract parent of every stall in the food court."""
    stall_count = 0  # [R2] class attribute (counter)
    region = "Sarawak"
    cover = ""   # photo of the stall front, inside assets/photos
    tags = ()    # filter chips shown on the home page

    def __init__(self, name, location, cooking_style):
        self.name = name
        self.location = location
        self.cooking_style = cooking_style
        self.menu = []
        FoodStall.stall_count += 1

    def add_food(self, food):
        self.menu.append(food)

    def load_menu(self, rows):
        """Fill the menu from (name, price, section, photo) rows in menus.py."""
        for row in rows:
            self.add_food(FoodItem(*row))

    def handles(self, order):
        return any(food in self.menu for food, quantity in order.items)

    def cover_photo(self):
        return self.cover or (self.menu[0].photo if self.menu else "")

    def describe(self):
        return f"{self.name} ({self.cooking_style}) at {self.location}"

    # [R6] polymorphism: every stall answers prepare_order() in its own way.
    @abstractmethod
    def prepare_order(self, order):
        raise NotImplementedError

    @abstractmethod
    def specialty(self):
        raise NotImplementedError

    # [R7] class method: factory that builds a stall from a short name.
    @classmethod
    def create_sample_stall(cls, stall_type):
        registered = {
            "pakabu": PakAbuWesternStall,
            "yatts": YattsKitchenStall,
            "alfresco": AlfrescoCornerStall,
        }
        stall_class = registered.get(str(stall_type).lower())
        if stall_class is None:
            raise ValidationError("Unknown stall type.")
        return stall_class()

    # [R7] class method: lists the concrete stall classes.
    @classmethod
    def leaf_classes(cls):
        subs = cls.__subclasses__()
        if not subs:
            return [cls]
        return [leaf for sub in subs for leaf in sub.leaf_classes()]


# [R5] Inheritance, parent -> child: FoodStall -> NoodleStall (super().__init__).
class NoodleStall(FoodStall):
    """A stall that serves noodles and soups."""
    def __init__(self, name, location, cooking_style, noodle_type):
        super().__init__(name, location, cooking_style)
        self.noodle_type = noodle_type

    def describe(self):
        return super().describe() + f" - serves {self.noodle_type} noodles"


# [R5] Inheritance, parent -> child: FoodStall -> WesternStall (super().__init__).
class WesternStall(FoodStall):
    """A stall that serves western food."""
    def __init__(self, name, location, cooking_style, serves):
        super().__init__(name, location, cooking_style)
        self.serves = serves

    def describe(self):
        return super().describe() + f" - serves {self.serves}"


# [R5] Grandchild: FoodStall -> NoodleStall -> YattsKitchenStall.
class YattsKitchenStall(NoodleStall):
    """Yatt's Kitchen: laksa, soups and nasi ayam."""
    cover = "yatts_cover.jpg"
    tags = ("Nasi ayam", "Noodles & soup")

    def __init__(self):
        super().__init__("Yatt's Kitchen", "Main Hall", "soup and rice", "soup")
        self.load_menu(YATTS_MENU)

    def prepare_order(self, order):
        return f"{self.name}: ladling soup and plating nasi ayam for Order #{order.order_id}."

    def specialty(self):
        return "Laksa & Nasi Ayam"


# [R5] Grandchild: FoodStall -> WesternStall -> PakAbuWesternStall.
class PakAbuWesternStall(WesternStall):
    """Pak Abu Western: ayam penyet, chicken grill and spaghetti."""
    cover = "pak_abu_cover.jpg"
    tags = ("Western", "Nasi ayam")

    def __init__(self):
        super().__init__("Pak Abu Western", "Main Hall", "grilled and fried",
                         "ayam penyet, chicken grill and spaghetti")
        self.load_menu(PAK_ABU_MENU)

    def prepare_order(self, order):
        return f"{self.name}: grilling chicken and plating Order #{order.order_id}."

    def specialty(self):
        return "Nasi Ayam Penyet"


# [R5] Grandchild: FoodStall -> WesternStall -> AlfrescoCornerStall.
class AlfrescoCornerStall(WesternStall):
    """Alfresco Corner @ UNIMAS: chops, pizza, snacks and breakfast."""
    cover = "alfresco_cover.jpg"
    tags = ("Western", "Pizza", "Breakfast")

    def __init__(self):
        super().__init__("Alfresco Corner @ UNIMAS", "Main Hall", "grilled and baked",
                         "chops, pizza, snacks and breakfast")
        self.load_menu(ALFRESCO_MENU)

    def prepare_order(self, order):
        return f"{self.name}: grilling chops and baking pizza for Order #{order.order_id}."

    def specialty(self):
        return "Chicken Chop"
