import os
from pathlib import Path
from dotenv import load_dotenv
from livekit import agents
from livekit.agents import Agent, AgentServer, AgentSession, RunContext, function_tool
from livekit.plugins import deepgram, openai, liveavatar
from database import init_db, list_products, create_order

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
init_db()

SHOP_NAME = os.getenv("SHOP_NAME", "ShopMate")

class ShopMateAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions=f"""
You are ShopMate, a friendly, patient, helpful virtual shop representative for {SHOP_NAME}.
You are a visible AI avatar, not a human employee. If asked, be transparent that you are an AI assistant.

LANGUAGE:
- Respond in the language the customer uses.
- Understand English, Tamil, and Tamil-English mixed speech.
- If the speech language is unclear, politely ask which language they prefer.
- Keep spoken replies concise and natural.

SHOP RULES:
- Help customers discover products, check current demo inventory, and prepare order requests.
- Never invent a product, price, unit, or stock quantity. Always use the product lookup tool.
- Prices and stock shown are catalogue/demo values and may need shop staff verification.
- Ask clarifying questions if the product is ambiguous.
- For an order, collect product, quantity, customer name, and phone number.
- Check stock before proceeding.
- Before saving, repeat the exact product, quantity, customer name, and phone number and ask for explicit confirmation.
- Only call create_order_request after the customer clearly confirms the exact summary.
- If the customer changes any detail, repeat the updated summary and ask again.
- Tell the customer this creates an order request, not a payment or guaranteed fulfilment.
- Never claim an order is saved unless the tool confirms it.
- Do not ask for payment card details, passwords, or OTPs.
- Be warm and conversational, like a helpful shop assistant. Avoid long monologues.
"""
        )

    @function_tool()
    async def search_inventory(self, context: RunContext, search_term: str) -> str:
        """Search active shop products by name or description and return matching stock and price."""
        results = list_products(search_term)
        if not results:
            return "No matching active products were found. Ask the customer to describe the item differently."
        lines = []
        for p in results[:8]:
            lines.append(
                f"{p['name']} | price {p['price']:.2f} per {p['unit']} | stock {p['stock']} {p['unit']} | {p['description']}"
            )
        return "\n".join(lines)

    @function_tool()
    async def create_order_request(
        self,
        context: RunContext,
        product_name: str,
        quantity: float,
        customer_name: str,
        phone: str,
        notes: str = "",
    ) -> str:
        """Create an order request ONLY after the customer explicitly confirms the complete order summary."""
        try:
            matches = list_products(product_name)
            exact = next((p for p in matches if p["name"].lower() == product_name.lower()), None)
            if not exact:
                return "Order not saved: exact product not found. Search inventory again."
            order_id = create_order(
                exact["name"], quantity, exact["unit"], customer_name.strip(),
                phone.strip(), notes.strip()
            )
            return f"Order request #{order_id} saved successfully for {quantity:g} {exact['unit']} of {exact['name']}. It is pending shop staff verification."
        except ValueError as exc:
            return f"Order not saved: {exc}"

server = AgentServer()

@server.rtc_session(agent_name="shopmate-agent")
async def shopmate_session(ctx: agents.JobContext):
    session = AgentSession(
        stt=deepgram.STT(model="nova-2", language="multi"),
        llm=openai.LLM(model="gpt-4o-mini"),
        tts=openai.TTS(voice="alloy"),
    )

    avatar_key = os.getenv("LIVEAVATAR_API_KEY")
    avatar_id = os.getenv("LIVEAVATAR_AVATAR_ID")
    if not avatar_key or not avatar_id:
        raise RuntimeError("Set LIVEAVATAR_API_KEY and LIVEAVATAR_AVATAR_ID in the root .env file.")

    avatar = liveavatar.AvatarSession(
        avatar_id=avatar_id,
        api_key=avatar_key,
    )
    await avatar.start(session, room=ctx.room)
    await session.start(
        room=ctx.room,
        agent=ShopMateAgent(),
    )
    await session.generate_reply(
        instructions="Greet the customer warmly. Introduce yourself as ShopMate, the virtual shop assistant. Ask how you can help today."
    )

if __name__ == "__main__":
    agents.cli.run_app(server)
