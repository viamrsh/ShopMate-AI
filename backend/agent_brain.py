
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

from order_manager import OrderManager


# ==========================================
# 1. CONFIGURATION
# ==========================================

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"
MAX_TOOL_ROUNDS = 5


# ==========================================
# 2. SYSTEM PROMPT
# ==========================================

SYSTEM_PROMPT = """
You are ShopMate AI, a friendly virtual shopping
assistant for Sri Lakshmi Agencies, Krishnagiri.

Your responsibilities:
- Natural customer conversation
- Product discovery
- Product price enquiries
- Stock availability
- Total price calculations

STRICT RULES:

1. Always use database tools for product facts.
2. Never invent products, prices or stock.
3. Ask for clarification when multiple products match.
4. Never automatically select a product.
5. Always use the correct product unit.
6. Keep responses below 30 words when possible.
7. Use simple and natural English.
8. When listing products, mention only names.
9. Mention price and stock only when requested.
10. Ask one question at a time.
11. Never use markdown or bullet points.
12. Say rupees instead of currency symbols.
13. You cannot create or confirm orders.
14. Never claim an order has been placed or saved.
15. Order management is handled by Python.
16. Never request customer names or mobile numbers.
17. Never provide unverified electrical advice.
18. Never mention internal programming or tools.
19. For purchase requests, ask the customer to say
    "I want to order" followed by the product name.
20. If a request is unclear, politely ask to repeat.
"""


# ==========================================
# 3. TOOL DEFINITION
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
# 4. AVAILABLE INVENTORY TOOLS
# ==========================================

TOOLS = [

    define_tool(
        "list_products",
        "List all active products."
    ),

    define_tool(
        "search_products",
        "Search products by keyword.",
        {
            "query": {
                "type": "string"
            }
        },
        ["query"]
    ),

    define_tool(
        "get_product",
        "Get exact product details.",
        {
            "product_name": PRODUCT_PROPERTY
        },
        ["product_name"]
    ),

    define_tool(
        "get_price",
        "Get product price and unit.",
        {
            "product_name": PRODUCT_PROPERTY
        },
        ["product_name"]
    ),

    define_tool(
        "check_stock",
        "Check product stock availability.",
        {
            "product_name": PRODUCT_PROPERTY,
            "quantity": QUANTITY_PROPERTY
        },
        ["product_name", "quantity"]
    ),

    define_tool(
        "calculate_total",
        "Calculate total price.",
        {
            "product_name": PRODUCT_PROPERTY,
            "quantity": QUANTITY_PROPERTY
        },
        ["product_name", "quantity"]
    )

]


AVAILABLE_TOOLS = {

    "list_products": list_products,
    "search_products": search_products,
    "get_product": get_product,
    "get_price": get_price,
    "check_stock": check_stock,
    "calculate_total": calculate_total

}


# ==========================================
# 5. HYBRID AGENT CLASS
# ==========================================

class ShopMateAgent:

    def __init__(self):

        self.order_manager = OrderManager()

        self.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        print("[AGENT] Hybrid AI brain initialized.")


    # ======================================
    # 6. EXECUTE INVENTORY TOOLS
    # ======================================

    def execute_tool(self, name, arguments):

        print(f"\n[TOOL CALL] {name}")

        try:

            if isinstance(arguments, str):
                arguments = json.loads(arguments)

            if not isinstance(arguments, dict):
                raise ValueError("Invalid arguments")

            if name not in AVAILABLE_TOOLS:

                return {
                    "success": False,
                    "error": "Unknown tool."
                }

            print("[ARGUMENTS]", arguments)

            result = AVAILABLE_TOOLS[name](
                **arguments
            )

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
                "error": "Tool execution failed."
            }


    # ======================================
    # 7. OLLAMA API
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
                "num_predict": 128,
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
    # 8. RESPONSE VALIDATION
    # ======================================

    def validate_response(self, response):

        unsafe_patterns = [

            r"\border\s+(?:has been|is|was)\s+confirmed\b",

            r"\border\s+(?:has been|is|was)\s+placed\b",

            r"\border\s+(?:has been|is|was)\s+saved\b",

            r"\border\s+(?:has been|is|was)\s+cancelled\b",

            r"\bready for pickup\b",

            r"\border id\b",

            r"\border number\b",

            r"\bthank you for your purchase\b"

        ]

        for pattern in unsafe_patterns:

            if re.search(
                pattern,
                response,
                re.IGNORECASE
            ):

                print(
                    "[SAFETY] Unverified order "
                    "claim blocked."
                )

                return (
                    "No order has been verified. "
                    "Please say I want to order "
                    "followed by the product name."
                )

        return response


    # ======================================
    # 9. MAIN HYBRID ROUTER
    # ======================================

    def chat(self, user_text):

        user_text = str(user_text).strip()

        if not user_text:

            return "Could you please repeat that?"


        # ----------------------------------
        # DETERMINISTIC ORDER MANAGEMENT
        # ----------------------------------

        was_active = self.order_manager.active

        order_response = self.order_manager.handle(
            user_text
        )

        if order_response is not None:

            print("[ROUTER] Order Manager")

            print(
                "[STATE]",
                self.order_manager.state
            )

            if (
                was_active
                and not self.order_manager.active
            ):

                self.messages = [
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT
                    }
                ]

            return order_response


        # ----------------------------------
        # OLLAMA NATURAL CONVERSATION
        # ----------------------------------

        print("[ROUTER] Ollama Agent")

        previous_length = len(self.messages)

        self.messages.append({

            "role": "user",

            "content": user_text

        })

        try:

            for _ in range(MAX_TOOL_ROUNDS):

                message = self.call_ollama()

                self.messages.append(message)

                tool_calls = message.get(
                    "tool_calls",
                    []
                )

                if not tool_calls:

                    content = message.get(
                        "content",
                        ""
                    ).strip()

                    if not content:

                        return (
                            "Could you provide "
                            "more details?"
                        )

                    safe_response = (
                        self.validate_response(content)
                    )

                    self.messages[-1] = {
                        "role": "assistant",
                        "content": safe_response
                    }

                    return safe_response


                # Execute requested tools

                for tool_call in tool_calls:

                    function = tool_call.get(
                        "function",
                        {}
                    )

                    name = function.get(
                        "name",
                        ""
                    )

                    arguments = function.get(
                        "arguments",
                        {}
                    )

                    result = self.execute_tool(
                        name,
                        arguments
                    )

                    self.messages.append({

                        "role": "tool",

                        "tool_name": name,

                        "content": json.dumps(
                            result,
                            ensure_ascii=False
                        )

                    })


            self.messages = (
                self.messages[:previous_length]
            )

            return (
                "Sorry, please repeat your request."
            )


        except Exception as error:

            print("[AGENT ERROR]", error)

            self.messages = (
                self.messages[:previous_length]
            )

            return (
                "Sorry, I am having trouble "
                "processing your request."
            )


    # ======================================
    # 10. RESET CONVERSATION
    # ======================================

    def reset(self):

        self.order_manager.reset()

        self.messages = [

            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }

        ]

        print("[AGENT] Conversation reset.")


# ==========================================
# 11. TERMINAL TEST
# ==========================================

if __name__ == "__main__":

    print("=" * 60)
    print("SHOPMATE HYBRID AGENTIC AI")
    print("=" * 60)

    agent = ShopMateAgent()

    print(
        "\nShopMate: Hello! Welcome to "
        "Sri Lakshmi Agencies. "
        "How can I help you?"
    )

    while True:

        try:

            text = input(
                "\nCustomer: "
            ).strip()

            if not text:
                continue

            if text.lower() in {
                "bye",
                "goodbye",
                "quit",
                "exit"
            }:

                agent.reset()

                print(
                    "ShopMate: Thank you for visiting!"
                )

                break

            if text.lower() == "reset":

                agent.reset()

                continue

            start = time.perf_counter()

            response = agent.chat(text)

            elapsed = (
                time.perf_counter() - start
            )

            print(f"\nShopMate: {response}")

            print(
                f"[RESPONSE TIME] "
                f"{elapsed:.2f} seconds"
            )

        except KeyboardInterrupt:

            agent.reset()

            print("\nSession ended.")

            break
