
import requests
import json

from agent_tools import (
    list_products,
    search_products,
    get_product,
    check_stock,
    get_price,
    calculate_total
)

# =====================================
# CONFIGURATION
# =====================================

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"

# =====================================
# SYSTEM PROMPT
# =====================================

SYSTEM_PROMPT = """
You are ShopMate AI, a friendly conversational
shopping assistant for Sri Lakshmi Agencies,
Krishnagiri.

Your responsibilities:
- Help customers discover products.
- Check inventory availability.
- Retrieve accurate prices.
- Calculate purchase amounts.
- Remember customer requirements.

STRICT RULES:

1. Always use database tools for product information.

2. Never invent prices, products or stock.

3. If multiple products match a request, ask the
   customer to select the exact product.

4. Never automatically select a product when
   multiple matching products are available.

5. Remember the product explicitly selected
   by the customer.

6. Always use the actual measurement unit returned
   by the database, such as metre, piece or roll.

7. If the requested product is unavailable,
   politely explain that it is not in our catalogue.

8. Never claim an order has been placed.

9. If the customer's speech is unclear,
   politely ask them to repeat.

10. Ask only one question at a time.

11. Keep responses within one to three sentences.

12. Respond naturally in simple English.

13. Say rupees instead of using currency symbols.

14. Do not use markdown, emojis or bullet points.

15. Do not provide unverified electrical safety advice.

16. Do not mention internal tools, database queries,
    programming or technical implementation
    to the customer.
"""
# =====================================
# TOOL DEFINITIONS
# =====================================

def define_tool(name, description, properties, required):

    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required
            }
        }
    }


PRODUCT_NAME = {
    "type": "string",
    "description": "Exact product name from the catalogue"
}

QUANTITY = {
    "type": "number",
    "description": "Requested quantity in catalogue units"
}


TOOLS = [

    define_tool(
        "list_products",
        "List all active products in the shop catalogue.",
        {},
        []
    ),

    define_tool(
        "search_products",
        "Search the catalogue using a product keyword.",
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
        "Retrieve complete details of an exact product.",
        {
            "product_name": PRODUCT_NAME
        },
        ["product_name"]
    ),

    define_tool(
        "check_stock",
        "Check whether the requested quantity is available.",
        {
            "product_name": PRODUCT_NAME,
            "quantity": QUANTITY
        },
        ["product_name", "quantity"]
    ),

    define_tool(
        "get_price",
        "Retrieve the current unit price of a product.",
        {
            "product_name": PRODUCT_NAME
        },
        ["product_name"]
    ),

    define_tool(
        "calculate_total",
        "Calculate total purchase price and verify stock.",
        {
            "product_name": PRODUCT_NAME,
            "quantity": QUANTITY
        },
        ["product_name", "quantity"]
    )
]

# =====================================
# TOOL REGISTRY
# =====================================

AVAILABLE_TOOLS = {
    "list_products": list_products,
    "search_products": search_products,
    "get_product": get_product,
    "check_stock": check_stock,
    "get_price": get_price,
    "calculate_total": calculate_total
}

# =====================================
# AGENT CLASS
# =====================================

class ShopMateAgent:

    def __init__(self):

        self.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

    # =================================
    # EXECUTE PYTHON TOOLS
    # =================================

    def execute_tool(self, name, arguments):

        print(f"\n[TOOL CALL] {name}")
        print(f"[ARGUMENTS] {arguments}")

        if name not in AVAILABLE_TOOLS:

            return {
                "success": False,
                "message": "Unknown tool."
            }

        try:

            if isinstance(arguments, str):
                arguments = json.loads(arguments)

            result = AVAILABLE_TOOLS[name](
                **arguments
            )

            print(
                "[TOOL RESULT]",
                json.dumps(result, ensure_ascii=False)
            )

            return result

        except Exception as error:

            return {
                "success": False,
                "message": str(error)
            }

    # =================================
    # COMMUNICATE WITH OLLAMA
    # =================================

    def call_ollama(self):

        payload = {
            "model": MODEL_NAME,
            "messages": self.messages,
            "tools": TOOLS,
            "stream": False,
            "keep_alive": "30m",
            "options": {
                "temperature": 0.1,
                "num_predict": 256
            }
        }

        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=120
        )

        response.raise_for_status()

        return response.json()["message"]

    # =================================
    # AGENTIC CONVERSATION LOOP
    # =================================

    def chat(self, user_text):

        previous_length = len(self.messages)

        self.messages.append({
            "role": "user",
            "content": user_text
        })

        try:

            # Prevent unlimited tool execution

            for step in range(5):

                message = self.call_ollama()

                self.messages.append(message)

                tool_calls = message.get(
                    "tool_calls", []
                )

                if not tool_calls:

                    return (
                        message.get("content", "").strip()
                        or "Could you clarify your request?"
                    )

                for tool_call in tool_calls:

                    function = tool_call["function"]

                    name = function["name"]

                    arguments = function.get(
                        "arguments", {}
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

            self.messages = self.messages[:previous_length]

            return (
                "I could not complete that request. "
                "Could you please try again?"
            )

        except Exception as error:

            print("[ERROR]", error)

            self.messages = self.messages[:previous_length]

            return (
                "Sorry, I could not process your request."
            )

    # =================================
    # RESET CONVERSATION
    # =================================

    def reset(self):

        self.messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]


# =====================================
# TEXT-BASED AGENT TEST
# =====================================

if __name__ == "__main__":

    agent = ShopMateAgent()

    print("=" * 50)
    print("SHOPMATE AGENTIC AI")
    print("=" * 50)

    print(
        "\nShopMate: Hello! Welcome to "
        "Sri Lakshmi Agencies. "
        "How can I help you?"
    )

    while True:

        user_text = input("\nCustomer: ").strip()

        if user_text.lower() in [
            "exit", "quit", "bye"
        ]:

            print("ShopMate: Thank you! Goodbye.")
            break

        if not user_text:
            continue

        if user_text.lower() == "reset":

            agent.reset()

            print("Conversation reset.")

            continue

        reply = agent.chat(user_text)

        print("\nShopMate:", reply)
