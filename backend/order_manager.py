
import re
import time
import math

from agent_tools import (
    list_products,
    calculate_total
)

from order_tools import (
    initialize_order_database,
    prepare_order,
    save_confirmed_order
)


# ==========================================
# 1. CONFIGURATION
# ==========================================

ORDER_EXPIRY_SECONDS = 300

NUMBER_WORDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
    "hundred": 100
}


# ==========================================
# 2. TEXT UTILITIES
# ==========================================

def normalize(text):

    text = text.lower().strip()

    text = re.sub(
        r"(?<=\d)\s*mm\b",
        " mm",
        text
    )

    text = text.replace(
        "millimetres", "mm"
    )

    text = text.replace(
        "millimeters", "mm"
    )

    text = text.replace(
        "millimetre", "mm"
    )

    text = text.replace(
        "millimeter", "mm"
    )

    text = re.sub(
        r"\s+", " ", text
    )

    return text.strip()


def normalize_command(text):

    return re.sub(
        r"\s+",
        " ",
        re.sub(
            r"[^\w\s]",
            "",
            text.lower()
        )
    ).strip()


# ==========================================
# 3. PURCHASE INTENT
# ==========================================

def is_order_intent(text):

    text = normalize(text)

    # Avoid treating price enquiries as orders.
    if re.search(
        r"\b(price|cost|how much|available|stock)\b",
        text
    ):
        return False

    if re.search(
        r"\b(don't|do not|not want|cancel)\b",
        text
    ):
        return False

    patterns = [
        r"\bi want\b",
        r"\bi need\b",
        r"\bi would like\b",
        r"\bi'd like\b",
        r"\bi will take\b",
        r"\bi'll take\b",
        r"\bplace an order\b",
        r"\bplace order\b",
        r"\bwant to buy\b",
        r"\bwant to order\b",
        r"\bwould like to buy\b",
        r"^buy\b",
        r"^order\b"
    ]

    return any(
        re.search(pattern, text)
        for pattern in patterns
    )


# ==========================================
# 4. PRODUCT MATCHING
# ==========================================

def find_matching_products(text, products=None):

    text = normalize(text)

    if products is None:
        products = list_products()

    exact_matches = []

    for product in products:

        name = normalize(product["name"])

        if name in text:

            exact_matches.append(product)

    if exact_matches:
        return exact_matches

    # Identify product categories.
    categories = {
        "copper wire": [
            "copper wire", "copper", "wire", "wires"
        ],
        "led bulb": [
            "led", "bulb", "bulbs", "light"
        ],
        "electrical switch": [
            "switch", "switches"
        ],
        "insulation tape": [
            "tape", "insulation", "pvc"
        ]
    }

    matches = []

    for product in products:

        name = normalize(product["name"])

        # Match product size, such as 2.5 mm.
        size = re.search(
            r"\d+(?:\.\d+)?\s*mm",
            name
        )

        if size:

            size_text = size.group()

            if size_text in text:

                matches.append(product)
                continue

        for category, aliases in categories.items():

            if category not in name:
                continue

            if any(
                re.search(
                    r"\b" + re.escape(alias) + r"\b",
                    text
                )
                for alias in aliases
            ):

                matches.append(product)
                break

    # Prefer explicitly requested wire size.
    requested_size = re.search(
        r"\b\d+(?:\.\d+)?\s*mm\b",
        text
    )

    if requested_size:

        size_text = requested_size.group()

        matches = [
            product
            for product in matches
            if size_text in normalize(product["name"])
        ]

    return matches


# ==========================================
# 5. QUANTITY EXTRACTION
# ==========================================

def parse_number_words(text):

    words = text.lower().split()

    if not words:
        return None

    total = 0
    current = 0

    for word in words:

        if word == "and":
            continue

        if word not in NUMBER_WORDS:
            return None

        number = NUMBER_WORDS[word]

        if number == 100:

            current = max(current, 1) * 100

        else:

            current += number

    total += current

    return float(total)


def extract_quantity(text, allow_bare=False):

    text = normalize(text)

    units = (
        r"metres?|meters?|pieces?|"
        r"rolls?|units?|(?:led\s+)?bulbs?|switches?"
    )

    # Numeric quantity with unit.
    match = re.search(
        rf"(?<![\d.-])(\d+(?:\.\d+)?)\s*(?:{units})\b",
        text
    )

    if match:

        return float(match.group(1))

    # Spoken quantity with unit.
    word_pattern = "|".join(
        NUMBER_WORDS.keys()
    )

    match = re.search(
        rf"\b((?:(?:{word_pattern}|and)[ -]+)*"
        rf"(?:{word_pattern}))\s+(?:{units})\b",
        text
    )

    if match:

        return parse_number_words(
            match.group(1).replace("-", " ")
        )

    # Accept a bare number when explicitly
    # asking for the quantity.
    if allow_bare:
        text = re.sub(r"^(exactly|just|only)\s+", "", text)

        if re.fullmatch(
            r"\d+(?:\.\d+)?",
            text.strip(" .")
        ):

            return float(text.strip(" ."))

        number = parse_number_words(
            text.strip(" .")
        )

        if number is not None:

            return number

    return None


# ==========================================
# 6. PHONE EXTRACTION
# ==========================================

def extract_phone(text):

    text = text.lower()

    # Convert spoken individual digits.
    for word, number in NUMBER_WORDS.items():

        if number <= 9:

            text = re.sub(
                rf"\b{word}\b",
                str(number),
                text
            )

    digits = re.sub(
        r"\D", "", text
    )

    if len(digits) == 12 and digits.startswith("91"):

        digits = digits[2:]

    if re.fullmatch(
        r"[6-9]\d{9}",
        digits
    ):

        return digits

    return None


# ==========================================
# 7. CUSTOMER NAME EXTRACTION
# ==========================================

def extract_name(text):

    text = text.strip()

    text = re.sub(
        r"^(my name is|i am|i'm|this is|name is)\s+",
        "",
        text,
        flags=re.IGNORECASE
    )

    # Remove phone information.
    text = re.split(
        r"\b(?:phone|mobile|number)\b",
        text,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0]

    text = re.sub(
        r"[\d()+-]+",
        "",
        text
    )

    text = text.strip(" ,.!")

    if not 2 <= len(text) <= 100:

        return None

    if not all(
        char.isalpha() or char in " .'-"
        for char in text
    ):

        return None

    if normalize_command(text) in {
        "yes", "no", "okay", "ok",
        "confirm", "cancel", "thank you"
    }:

        return None

    return text.title()


# ==========================================
# 8. ORDER STATE MACHINE
# ==========================================

class OrderManager:

    def __init__(self):

        initialize_order_database()

        self.reset()


    def reset(self):

        self.state = "IDLE"

        self.product = None

        self.candidates = []

        self.quantity = None

        self.customer_name = None

        self.phone = None

        self.pending_order = None

        self.pending_time = None


    @property
    def active(self):

        return self.state != "IDLE"


    # ======================================
    # 9. START ORDER
    # ======================================

    def start_order(self, text):

        self.reset()

        self.quantity = extract_quantity(text)

        matches = find_matching_products(text)

        if not matches:

            self.state = "SELECT_PRODUCT"

            self.candidates = list_products()

            return (
                "Which product would you like to order?"
            )

        if len(matches) > 1:

            self.state = "SELECT_PRODUCT"

            self.candidates = matches

            names = " or ".join(
                product["name"]
                for product in matches
            )

            return f"Would you like {names}?"

        self.product = matches[0]

        return self.advance_order()


    # ======================================
    # 10. ADVANCE ORDER WORKFLOW
    # ======================================

    def advance_order(self):

        if self.product is None:

            self.state = "SELECT_PRODUCT"

            return "Which product would you like?"

        if self.quantity is None:

            self.state = "GET_QUANTITY"

            return (
                f"How many {self.product['unit']}s "
                f"of {self.product['name']} "
                "would you like?"
            )

        if (
            not math.isfinite(self.quantity)
            or self.quantity <= 0
        ):

            self.quantity = None

            self.state = "GET_QUANTITY"

            return "Please provide a positive quantity."

        if (
            self.product["unit"] in {"piece", "roll"}
            and not self.quantity.is_integer()
        ):

            self.quantity = None

            self.state = "GET_QUANTITY"

            return "Please provide a whole-number quantity."

        quotation = calculate_total(
            self.product["name"],
            self.quantity
        )

        if not quotation.get("success"):

            self.quantity = None

            self.state = "GET_QUANTITY"

            return (
                "That quantity is unavailable. "
                "Please enter a smaller quantity."
            )

        if self.customer_name is None:

            self.state = "GET_NAME"

            return (
                f"Your total is "
                f"{quotation['total_amount']:g} rupees. "
                "Please enter your name using your keyboard."
            )

        if self.phone is None:

            self.state = "GET_PHONE"

            return (
                "Please provide your "
                "10-digit mobile number using your keyboard."
            )

        return self.prepare_confirmation()


    # ======================================
    # 11. PREPARE CONFIRMATION
    # ======================================

    def prepare_confirmation(self):

        result = prepare_order(
            product_name=self.product["name"],
            quantity=self.quantity,
            customer_name=self.customer_name,
            phone=self.phone
        )

        if not result.get("success"):

            error = result.get(
                "error",
                "Unable to prepare order."
            )

            self.reset()

            return (
                f"{error} "
                "Please start a new order."
            )

        self.pending_order = result

        self.pending_time = time.monotonic()

        self.state = "AWAIT_CONFIRMATION"

        print("[ORDER] Pending order prepared.")

        return self.get_summary()


    # ======================================
    # 12. ORDER SUMMARY
    # ======================================

    def get_pending_order_summary(self):
        """Return only display-safe fields; never expose the full phone."""
        if self.state != "AWAIT_CONFIRMATION" or self.pending_order is None:
            return None
        order = self.pending_order
        remaining = max(0, ORDER_EXPIRY_SECONDS - (time.monotonic() - self.pending_time))
        return {
            "confirmation_id": order["confirmation_id"],
            "customer_name": order["customer_name"],
            "product_name": order["product_name"],
            "quantity": order["quantity"],
            "unit": order["unit"],
            "unit_price": order["unit_price"],
            "total_amount": order["total_amount"],
            "currency": order.get("currency", "INR"),
            "mobile_masked": "********" + order["phone"][-2:],
            "status": "AWAITING_CONFIRMATION",
            "expires_in_seconds": math.ceil(remaining),
        }

    def get_summary(self):
        order = self.get_pending_order_summary()
        if order is None:
            return "There is no pending order."
        unit = order["unit"] + ("s" if order["quantity"] != 1 else "")
        return (
            f"{order['customer_name']}, {order['quantity']:g} {unit} of "
            f"{order['product_name']} costs {order['total_amount']:g} rupees. "
            f"Mobile number ending in {' '.join(order['mobile_masked'][-2:])}. "
            "Please review your order and click Confirm Order or Cancel Order."
        )

    def resolve_pending_order(self, confirmation_id, decision):
        """Call from the single conversation worker, not concurrently."""
        def failure(message, status="ERROR"):
            return {"success": False, "status": status, "message": message}

        if decision not in {"confirm", "cancel"}:
            return failure("Invalid order decision.")
        if self.state != "AWAIT_CONFIRMATION" or self.pending_order is None:
            return failure("There is no prepared order.")
        if not isinstance(confirmation_id, str) or confirmation_id != self.pending_order["confirmation_id"]:
            return failure("This order reference is no longer valid.")
        if time.monotonic() - self.pending_time >= ORDER_EXPIRY_SECONDS:
            self.reset()
            return failure("Your quotation has expired. Please start a new order.", "EXPIRED")
        if decision == "cancel":
            self.reset()
            return {"success": True, "status": "CANCELLED", "confirmation_id": confirmation_id,
                    "message": "Your pending order has been cancelled."}
        result = save_confirmed_order(self.pending_order)
        if not result.get("success"):
            self.reset()
            return failure("The order could not be saved. Please start a new order.")
        order_id = result["order_id"]
        total = result["total_amount"]
        print(f"[ORDER] Database transaction successful. Order ID: {order_id}")
        self.reset()
        return {"success": True, "status": "CONFIRMED", "confirmation_id": confirmation_id,
                "order_id": order_id, "total_amount": total,
                "message": f"Your order is confirmed. Your order ID is {order_id}. The total is {total:g} rupees. Thank you!"}

    def confirm_order(self):
        if self.pending_order is None:
            return "There is no prepared order to confirm yet."
        return self.resolve_pending_order(self.pending_order["confirmation_id"], "confirm")["message"]


    # ======================================
    # 14. PROCESS CUSTOMER INPUT
    # ======================================

    def handle(self, text):

        text = str(text).strip()

        command = normalize_command(text)

        confirm_commands = {
            "confirm order",
            "confirm the order",
            "yes confirm order",
            "yes confirm the order",
            "i confirm the order"
        }

        cancel_commands = {
            "cancel",
            "cancel order",
            "cancel the order",
            "cancel my order",
            "do not confirm"
        }

        # Never forward confirmation commands
        # to the language model.
        if command in confirm_commands:

            return self.confirm_order()

        if command in {
            "confirm", "yes confirm", "please confirm"
        }:

            if self.state == "AWAIT_CONFIRMATION":

                return (
                    "Please say confirm order "
                    "to complete your purchase."
                )

            return "There is no prepared order to confirm."

        if command in cancel_commands:

            if not self.active:

                return "There is no pending order to cancel."

            self.reset()

            return (
                "Your pending order has been cancelled."
            )

        # ----------------------------------
        # IDLE STATE
        # ----------------------------------

        if self.state == "IDLE":

            if is_order_intent(text):

                return self.start_order(text)

            # None means normal LLM conversation.
            return None

        # ----------------------------------
        # PRODUCT SELECTION
        # ----------------------------------

        if self.state == "SELECT_PRODUCT":

            matches = find_matching_products(
                text,
                self.candidates
            )

            if not matches:

                return (
                    "Please specify the exact product name."
                )

            if len(matches) > 1:

                names = " or ".join(
                    product["name"]
                    for product in matches
                )

                return f"Please choose {names}."

            self.product = matches[0]

            quantity = extract_quantity(text)

            if quantity is not None:

                self.quantity = quantity

            return self.advance_order()

        # ----------------------------------
        # QUANTITY COLLECTION
        # ----------------------------------

        if self.state == "GET_QUANTITY":

            quantity = extract_quantity(
                text,
                allow_bare=True
            )

            if quantity is None:

                return (
                    "Please tell me the required quantity."
                )

            self.quantity = quantity

            return self.advance_order()

        # ----------------------------------
        # CUSTOMER NAME COLLECTION
        # ----------------------------------

        if self.state == "GET_NAME":

            name = extract_name(text)

            if name is None:

                return "Please tell me your name."

            self.customer_name = name

            phone = extract_phone(text)

            if phone:

                self.phone = phone

            return self.advance_order()

        # ----------------------------------
        # MOBILE NUMBER COLLECTION
        # ----------------------------------

        if self.state == "GET_PHONE":

            phone = extract_phone(text)

            if phone is None:

                return (
                    "Please repeat your valid "
                    "10-digit mobile number using your keyboard."
                )

            self.phone = phone

            return self.advance_order()

        # ----------------------------------
        # EXPLICIT CONFIRMATION
        # ----------------------------------

        if self.state == "AWAIT_CONFIRMATION":

            if (
                time.monotonic() - self.pending_time
                > ORDER_EXPIRY_SECONDS
            ):

                self.reset()

                return (
                    "Your quotation has expired. "
                    "Please start again."
                )

            return (
                "Please say confirm order to proceed, "
                "or cancel order to make changes."
            )

        self.reset()

        return "Please start your order again."


# ==========================================
# 15. INDEPENDENT TEST
# ==========================================

if __name__ == "__main__":

    manager = OrderManager()

    print("=" * 50)
    print("SHOPMATE ORDER MANAGER")
    print("=" * 50)

    while True:

        try:

            text = input("\nCustomer: ").strip()

            if normalize_command(text) in {
                "bye", "quit", "exit"
            }:

                manager.reset()
                break

            response = manager.handle(text)

            print(
                "[STATE]",
                manager.state
            )

            if response is None:

                print(
                    "ShopMate: Normal conversation "
                    "would be handled by Ollama."
                )

            else:

                print(f"ShopMate: {response}")

        except KeyboardInterrupt:

            manager.reset()
            break
