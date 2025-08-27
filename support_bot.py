import os
from openai import OpenAI
from dotenv import load_dotenv

# ---------------------------
# Load API Key
# ---------------------------
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ---------------------------
# Simulated Order Database
# ---------------------------
orders_db = {
    "123": "Shipped",
    "456": "Processing",
    "789": "Delivered",
}

# ---------------------------
# Function Tools
# ---------------------------
def get_order_status(order_id: str) -> str:
    """Simulates fetching order status"""
    if order_id in orders_db:
        return f"Order {order_id} is currently {orders_db[order_id]}."
    else:
        return f"Sorry, I couldn’t find any order with ID {order_id}."

# Tool schema
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Fetch the status of an order by its ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                },
                "required": ["order_id"],
            },
        },
    }
]

# ---------------------------
# Guardrail Function
# ---------------------------
def guardrail_check(user_message: str) -> bool:
    """Simple guardrail: block offensive/negative messages"""
    bad_words = ["stupid", "idiot", "hate", "angry", "refund now!"]
    return any(word in user_message.lower() for word in bad_words)

# ---------------------------
# Agents
# ---------------------------
def bot_agent(user_message: str):
    """Main bot agent"""
    # Guardrail check
    if guardrail_check(user_message):
        return "⚠️ Please keep the conversation polite. I’m here to help!"

    # Ask model
    response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": "You are a helpful Customer Support Bot. Answer FAQs, track orders, and escalate if needed."},
        {"role": "user", "content": user_message},
    ],
    tools=tools,
    tool_choice="auto"
    
)


    message = response.choices[0].message

    # Tool Call
    if message.tool_calls:
        for tool_call in message.tool_calls:
            if tool_call.function.name == "get_order_status":
                args = eval(tool_call.function.arguments)
                result = get_order_status(**args)

                # Send follow-up with tool result
                followup = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": "You are a helpful Customer Support Bot."},
                        {"role": "user", "content": user_message},
                        message,
                        {"role": "tool", "tool_call_id": tool_call.id, "content": result},
                    ],
                )
                return followup.choices[0].message.content

    return message.content


def human_agent(user_message: str):
    """Simulated Human Agent (escalation)"""
    return f"🤝 A human support agent will assist you with: '{user_message}'"

# ---------------------------
# Escalation Logic
# ---------------------------
def handle_message(user_message: str):
    # If query is too complex / not related
    if "manager" in user_message.lower() or "escalate" in user_message.lower():
        return human_agent(user_message)

    # Default bot handling
    return bot_agent(user_message)

# ---------------------------
# Test Cases
# ---------------------------
if __name__ == "__main__":
    tests = [
        "What is your return policy?",
        "Can you check order 123?",
        "Check order 9999",
        "You are stupid!",
        "I want to talk to a manager!",
    ]

    for q in tests:
        print(f"Q: {q}")
        print("A:", handle_message(q))
        print("-" * 50)
