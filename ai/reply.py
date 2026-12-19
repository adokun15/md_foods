import os 
#AI
from google import genai
from google.genai import types
from ai.prompts import SYSTEM_INSTRUCTION
from ai.tools import ( get_menu_tool, create_order_tool)


# Initialize Gemini once
client = genai.Client(
    api_key=os.getenv("GEMINI_SECRET_KEY")
)

tools = [
    get_menu_tool,
    create_order_tool
]

# Each WhatsApp customer gets a separate conversation
conversations = {}


def get_whatsapp_reply(sender, message):
    conversation = conversations.setdefault(sender, [])

    conversation.append(
        types.Content(
            role="user",
            parts=[types.Part(text=message)]
        )
    )

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=conversation,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            tools=tools,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(
                disable=False
            )
        )
    )

    conversation.append(response.candidates[0].content)

    return response.text