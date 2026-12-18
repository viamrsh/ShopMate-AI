
import requests
import json
import re
import time

from agent_tools import (
    list_products,
    search_products,
    get_product,
    check_stock,
    get_price,
    calculate_total
)

from order_tools import (
    initialize_order_database,
    prepare_order,
    order_summary,
    save_confirmed_order
)


# ==========================================
# 1. OLLAMA CONFIGURATION
# ==========================================

OLLAMA_URL = "http://localhost:11434/api/chat"

MODEL_NAME = "qwen2.5:3b"

MAX_TOOL_ROUNDS = 6

ORDER_EXPIRY_SECONDS = 300


# ==========================================
# 2. SYSTEM PROMPT
# ==========================================

SYSTEM_PROMPT = """
You are ShopMate AI, a friendly shopping assistant
for Sri Lakshmi Agencies, Krishnagiri.

You help customers with:

- Product discovery
- Inventory availability
- Product prices
- Total price calculation
- Order preparation
- Customer details collection

STRICT RULES:

1. Always use database tools for product information.

2. Never invent products, prices or stock.

3. If multiple products match, ask the customer
   to select the exact product.

4. Never automatically select between multiple
   matching products.

5. Remember the customer's selected product
   and requested quantity.

6. Always use the actual product unit returned
   by the database: metre, piece or roll.

7. A price enquiry is not an order request.

8. Only prepare an order when the customer
   explicitly expresses purchase or order intent.

9. Before preparing an order, collect:
   - Exact product name
   - Quantity
   - Customer name
   - Mobile number

10. Ask for missing information one item at a time.

11. Never invent customer details.

12. Use prepare_customer_order only when all
    required details have been provided.

13. Never claim an order has been confirmed
    or saved. Python handles final confirmation.

14. Do not ask for payment information.

15. Keep responses below 30 words whenever possible.

16. When listing products, mention only names
    unless the customer requests prices or stock.

17. Speak naturally in simple English.

18. Say rupees instead of currency symbols.

19. Do not use markdown or bullet points.

20. Do not provide unverified electrical advice.

21. Do not mention internal tools, databases
    or programming to the customer.

22. Ask only one follow-up question at a time.

23. If the customer says something unclear,
    politely ask them to repeat.

24. This prototype supports one product per order.
"""


# ==========================================
# 3. TOOL SCHEMA GENERATOR
# ==========================================

def define_tool(
    name,
    description,
    properties=None,
    required=None
):

    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties or {},
                "required": required or []
            }
        }
    }


PRODUCT_PROPERTY = {
    "type": "string",
    "description": "Exact product name from database"
}

QUANTITY_PROPERTY = {
    "type": "number",
    "description": "Positive requested quantity"
}


# ==========================================
# 4. AVAILABLE AGENTIC TOOLS
# ==========================================

TOOLS = [

    define_tool(
        "list_products",
        "List all active products in the catalogue."
    ),

    define_tool(
        "search_products",
        "Search products using a product keyword.",
        {
            "query": {
                "type": "string",
                "description": "Product search keyword"
            }
        },
        ["query"]
    ),

    define_tool(
        "get_product",
        "Retrieve details for an exact product.",
        {
            "product_name": PRODUCT_PROPERTY
        },
        ["product_name"]
    ),

    define_tool(
        "check_stock",
        "Check whether a requested quantity is available.",
        {
            "product_name": PRODUCT_PROPERTY,
            "quantity": QUANTITY_PROPERTY
        },
        ["product_name", "quantity"]
    ),

    define_tool(
        "get_price",
        "Retrieve the current unit price of a product.",
        {
            "product_name": PRODUCT_PROPERTY
        },
        ["product_name"]
    ),

    define_tool(
        "calculate_total",
        "Calculate the total price for a product quantity.",
        {
            "product_name": PRODUCT_PROPERTY,
            "quantity": QUANTITY_PROPERTY
        },
        ["product_name", "quantity"]
    ),

    define_tool(
        "prepare_customer_order",
        (
            "Prepare a pending order for customer "
            "review. This does not save or confirm "
            "the order. Only use after the customer "
            "requests an order and supplies all details."
        ),
        {
            "product_name": PRODUCT_PROPERTY,

            "quantity": QUANTITY_PROPERTY,

            "customer_name": {
                "type": "string",
                "description": "Customer's provided name"
            },

            "phone": {
                "type": "string",
                "description": "Customer's Indian mobile number"
            }
        },
        [
            "product_name",
            "quantity",
            "customer_name",
            "phone"
        ]
    )
]


# ==========================================
# 5. INVENTORY TOOL MAPPING
# ==========================================

AVAILABLE_TOOLS = {

    "list_products": list_products,

    "search_products": search_products,

    "get_product": get_product,

    "check_stock": check_stock,

    "get_price": get_price,

    "calculate_total": calculate_total
}


# ==========================================
# 6. NORMALIZE CUSTOMER COMMANDS
# ==========================================

def normalize_text(text):

    text = text.lower().strip()

    text = re.sub(
        r"[^\w\s]",
        "",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()

CONFIRM_COMMANDS = {
    "confirm",
    "confirm order",
    "confirm the order",
    "yes confirm",
    "yes confirm order",
    "yes confirm the order",
    "please confirm",
    "please confirm order",
    "i confirm the order"
}


CANCEL_COMMANDS = {

    "cancel order",

    "cancel the order",

    "cancel my order",

    "no cancel order",

    "do not confirm",

    "cancel"
}


# ==========================================
# 7. SHOPMATE AGENT CLASS
# ==========================================

class ShopMateAgent:

    def __init__(self):

        initialize_order_database()

        self.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        self.pending_order = None

        self.pending_order_time = None

        self.last_order = None

        print("[AGENT] ShopMate brain initialized.")


    # ======================================
    # 8. PREPARE PENDING ORDER
    # ======================================

    def prepare_customer_order(
        self,
        product_name,
        quantity,
        customer_name,
        phone
    ):

        if self.pending_order is not None:

            return {
                "success": False,
                "error": (
                    "An order is already awaiting "
                    "confirmation or cancellation."
                )
            }

        result = prepare_order(
            product_name=product_name,
            quantity=quantity,
            customer_name=customer_name,
            phone=phone
        )

        if not result["success"]:

            return result

        self.pending_order = result

        self.pending_order_time = time.monotonic()

        print("\n[ORDER] Pending order prepared.")

        print(
            "[ORDER] Product:",
            result["product_name"]
        )

        print(
            "[ORDER] Quantity:",
            result["quantity"]
        )

        print(
            "[ORDER] Total:",
            result["total_amount"]
        )

        # Do not expose the phone number or
        # confirmation token in tool results.

        return {
            "success": True,
            "status": "AWAITING_CONFIRMATION",
            "product_name": result["product_name"],
            "quantity": result["quantity"],
            "unit": result["unit"],
            "total_amount": result["total_amount"]
        }


    # ======================================
    # 9. CHECK ORDER EXPIRATION
    # ======================================

    def order_expired(self):

        if self.pending_order_time is None:

            return False

        elapsed = (
            time.monotonic() -
            self.pending_order_time
        )

        return elapsed > ORDER_EXPIRY_SECONDS


    # ======================================
    # 10. CLEAR PENDING ORDER
    # ======================================

    def clear_pending_order(self):

        self.pending_order = None

        self.pending_order_time = None


    # ======================================
    # 11. CONFIRM ORDER
    # ======================================

    def confirm_pending_order(self):

        if self.pending_order is None:

            return "There is no pending order to confirm."

        if self.order_expired():

            self.clear_pending_order()

            return (
                "Your order quotation has expired. "
                "Please prepare a new order."
            )

        print("\n[ORDER] Customer confirmation received.")

        result = save_confirmed_order(
            self.pending_order
        )

        if not result["success"]:

            self.clear_pending_order()

            return (
                "Sorry, the order could not be saved. "
                "Please prepare a new order."
            )

        self.last_order = result

        self.clear_pending_order()

        print(
            "[ORDER] Saved successfully. ID:",
            result["order_id"]
        )

        response = (
            f"Your order has been confirmed. "
            f"Your order ID is {result['order_id']}. "
            f"The total amount is "
            f"{result['total_amount']:.2f} rupees. "
            "Thank you!"
        )

        # Start a fresh conversation after
        # completing an order.

        self.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "assistant",
                "content": response
            }
        ]

        return response


    # ======================================
    # 12. CANCEL PENDING ORDER
    # ======================================

    def cancel_pending_order(self):

        if self.pending_order is None:

            return "There is no pending order to cancel."

        self.clear_pending_order()

        print("[ORDER] Pending order cancelled.")

        self.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        return (
            "Your pending order has been cancelled. "
            "How else can I help you?"
        )


    # ======================================
    # 13. EXECUTE AGENTIC TOOLS
    # ======================================

    def execute_tool(self, name, arguments):

        print(f"\n[TOOL CALL] {name}")

        try:

            if isinstance(arguments, str):

                arguments = json.loads(arguments)

            if not isinstance(arguments, dict):

                raise ValueError("Invalid tool arguments.")

            # Mask customer details in terminal logs.

            safe_arguments = arguments.copy()

            if "phone" in safe_arguments:

                safe_arguments["phone"] = "***"

            if "customer_name" in safe_arguments:

                safe_arguments["customer_name"] = "***"

            print("[ARGUMENTS]", safe_arguments)

            if name == "prepare_customer_order":

                result = self.prepare_customer_order(
                    **arguments
                )

            elif name in AVAILABLE_TOOLS:

                result = AVAILABLE_TOOLS[name](
                    **arguments
                )

            else:

                return {
                    "success": False,
                    "error": "Unknown tool."
                }

            print(
                "[TOOL RESULT]",
                json.dumps(
                    result,
                    ensure_ascii=False
                )
            )

            return result

        except Exception as error:

            print("[TOOL ERROR]", error)

            return {
                "success": False,
                "error": "Unable to execute the tool."
            }


    # ======================================
    # 14. CALL OLLAMA
    # ======================================

    def call_ollama(self):

        payload = {

            "model": MODEL_NAME,

            "messages": self.messages,

            "tools": TOOLS,

            "stream": False,

            "keep_alive": "30m",

            "options": {
                "temperature": 0.1,
                "num_predict": 256,
                "num_ctx": 4096
            }
        }

        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=120
        )

        response.raise_for_status()

        return response.json()["message"]


    # ======================================
    # 15. MAIN AGENTIC CONVERSATION
    # ======================================

    def chat(self, user_text):

        user_text = str(user_text).strip()

        if not user_text:

            return "Could you please repeat that?"

        normalized = normalize_text(user_text)

        # ----------------------------------
        # CONFIRMATION IS HANDLED BY PYTHON
        # NOT BY THE LANGUAGE MODEL
        # ----------------------------------

        if normalized in CONFIRM_COMMANDS:

            return self.confirm_pending_order()

        if normalized in CANCEL_COMMANDS:

            return self.cancel_pending_order()

        # ----------------------------------
        # HANDLE PENDING ORDERS
        # ----------------------------------

        if self.pending_order is not None:

            if self.order_expired():

                self.clear_pending_order()

                self.messages = [
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT
                    }
                ]

                return (
                    "Your order quotation has expired. "
                    "Please prepare a new order."
                )

            # Prevent changes to a pending order
            # without a fresh customer review.

            return (
                "Your order is awaiting confirmation. "
                "Please say confirm order, "
                "or cancel order to make changes."
            )

        # ----------------------------------
        # SEND NORMAL REQUEST TO OLLAMA
        # ----------------------------------

        previous_length = len(self.messages)

        self.messages.append({
            "role": "user",
            "content": user_text
        })

        try:

            for _ in range(MAX_TOOL_ROUNDS):

                assistant_message = self.call_ollama()

                self.messages.append(
                    assistant_message
                )

                tool_calls = assistant_message.get(
                    "tool_calls",
                    []
                )

                # --------------------------
                # NO TOOL CALL REQUIRED
                # --------------------------

                if not tool_calls:

                    content = assistant_message.get(
                        "content",
                        ""
                    ).strip()

                    if content:

                        return content

                    return (
                        "Could you please provide "
                        "more details?"
                    )

                # --------------------------
                # EXECUTE REQUESTED TOOLS
                # --------------------------

                for tool_call in tool_calls:

                    function = tool_call.get(
                        "function",
                        {}
                    )

                    tool_name = function.get(
                        "name",
                        ""
                    )

                    arguments = function.get(
                        "arguments",
                        {}
                    )

                    result = self.execute_tool(
                        tool_name,
                        arguments
                    )

                    self.messages.append({
                        "role": "tool",
                        "tool_name": tool_name,
                        "content": json.dumps(
                            result,
                            ensure_ascii=False
                        )
                    })

                    # ----------------------
                    # RETURN EXACT ORDER
                    # SUMMARY FROM PYTHON
                    # ----------------------

                    if self.pending_order is not None:

                        summary = order_summary(
                            self.pending_order
                        )

                        self.messages.append({
                            "role": "assistant",
                            "content": summary
                        })

                        return summary

            self.messages = (
                self.messages[:previous_length]
            )

            return (
                "Sorry, I could not complete "
                "your request. Please try again."
            )

        except Exception as error:

            print("[AGENT ERROR]", error)

            self.messages = (
                self.messages[:previous_length]
            )

            return (
                "Sorry, I am having trouble processing "
                "your request. Please try again."
            )


    # ======================================
    # 16. RESET CONVERSATION
    # ======================================

    def reset(self):

        self.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        self.clear_pending_order()

        self.last_order = None

        print("[AGENT] Conversation reset.")


# ==========================================
# 17. TERMINAL TESTING
# ==========================================

if __name__ == "__main__":

    print("=" * 60)

    print("SHOPMATE AGENTIC ORDER ASSISTANT")

    print("=" * 60)

    agent = ShopMateAgent()

    print(
        "\nShopMate: Hello! Welcome to "
        "Sri Lakshmi Agencies. "
        "How can I help you today?"
    )

    while True:

        try:

            user_input = input(
                "\nCustomer: "
            ).strip()

            if not user_input:

                continue

            normalized = normalize_text(
                user_input
            )

            if normalized in {
                "exit",
                "quit",
                "bye",
                "goodbye"
            }:

                agent.reset()

                print(
                    "\nShopMate: Thank you. "
                    "Have a wonderful day!"
                )

                break

            if normalized == "reset":

                agent.reset()

                print(
                    "\nShopMate: Conversation reset. "
                    "How can I help you?"
                )

                continue

            start_time = time.perf_counter()

            response = agent.chat(
                user_input
            )

            elapsed = (
                time.perf_counter() - start_time
            )

            print(f"\nShopMate: {response}")

            print(
                f"[RESPONSE TIME] {elapsed:.2f} seconds"
            )

        except KeyboardInterrupt:

            agent.reset()

            print("\nShopMate session ended.")

            break
