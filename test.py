import json
from moniepoint.orders import ( create_order, get_order_by_merchant_reference, confirm_order_payment )
import sqlite3
#Test webhhok
import os
import json
import hmac
import hashlib
import base64
import uuid
import time
import urllib.request
import urllib.error

#Db
from moniepoint.event_store import initialize_database

#Whatsapp
from whatsapp.client import send_text_message


#AI
from google import genai
from google.genai import types
from ai.prompts import SYSTEM_INSTRUCTION
from ai.tools import ( get_menu_tool, create_order_tool)

def confirm_order_test():

    #Duplicate test
    """   
    result = confirm_order_payment(
        merchant_reference="PAY-31FB81C16A36",
        transaction_reference="TEST-TXN-003", # Change this
        amount=5000,
        transaction_status="COMPLETED"
    )
    """

    #Test Under Payment
    result = confirm_order_payment(
        merchant_reference="PAY-31FB81C16A36",
        transaction_reference="TEST-TXN-004",
        amount=4000,
        transaction_status="COMPLETED"
    )


    print(result)

def get_order_test():
    order = get_order_by_merchant_reference(
     #   "PAY-F81AF945EF95"
        "PAY-31FB81C16A36"
    )
    print(json.dumps(order, indent=4))

def create_order_test():
   """ order = create_order(
        customer_name="Test Customer 2",
        customer_phone="08000242000",
        total_amount=5000
    )

    print(json.dumps(order, indent=4))
    """
   order = create_order(
    customer_name="Test Customer 4",
    customer_phone="08012345678",
 items = [
    {
        "name": "Jollof Rice",
        "quantity": 2,
        "protein": "Chicken"
    }
]
    )
   print(order)
def fetch_webhook_details():
    #Test fetch all webhook
    with sqlite3.connect("webhook_events.db") as connection:

        print("\nWEBHOOK EVENTS")

        events = connection.execute("""
            SELECT event_id, event_type, received_at
            FROM webhook_events
        """).fetchall()

        for event in events:
            print(event)

        print("\nTRANSACTIONS")

        transactions = connection.execute("""
            SELECT
                transaction_reference,
                merchant_reference,
                amount,
                transaction_type,
                transaction_status,
                customer_name
            FROM transactions
        """).fetchall()

        for transaction in transactions:
            print(transaction)




def test_webhook():
    SECRET = os.environ.get("MONIEPOINT_WEBHOOK_SECRET")
                
    if not SECRET:
        raise ValueError("Webhook secret is missing")

    URL = "https://md-foods.onrender.com/"
    
    webhook_id = str(uuid.uuid4())
    timestamp = str(int(time.time() * 1000))

    # Simulated Moniepoint event
    """
     event = {
        "eventId": webhook_id,
        "eventType": "V1_POS_PURCHASE_TRANSACTION",
        "data": {
            "amount": 5000,
            "transactionType": "PURCHASE",
            "transactionStatus": "COMPLETED",
            "transactionReference": "TEST-TXN-003",
            "merchantReference": "PAY-31FB81C16A36",
            "terminalSerial": "TEST"
        }
    "data": {
        "amount": 100,
        "transactionType": "PURCHASE",
        "transactionStatus": "COMPLETED",
        "transactionReference": "TEST-TXN-001",
        "merchantReference": "TEST-REF-001",
        "terminalSerial": "TEST"
    }}"""
    event = {
        "eventId": "RETRY-TEST-EVNT-001",
        "eventType": "V1_POS_PURCHASE_TRANSACTION",
        "data": {
            "amount": 5000,
            "transactionType": "PURCHASE",
            "transactionStatus": "COMPLETED",
            "transactionReference": "RETRY-TET-TXN-001",
            "merchantReference": "PAY-31FB81C16A36",
            "terminalSerial": "TEST"
        }
    }
 # Keep the exact JSON bytes used to generate the signature
    body = json.dumps(event).encode("utf-8")

    signed_payload = (
        webhook_id.encode("utf-8")
        + b"__"
        + timestamp.encode("utf-8")
        + b"__"
        + body
    )

    signature = base64.b64encode(
        hmac.new(
            SECRET.encode("utf-8"),
            signed_payload,
            hashlib.sha256
        ).digest()
    ).decode("utf-8")


    def send_webhook(signature):
        request = urllib.request.Request(
            URL,
            data=body,
            headers={
                "Content-Type": "application/json",
                "moniepoint-webhook-id": webhook_id,
                "moniepoint-webhook-timestamp": timestamp,
                "moniepoint-webhook-signature": signature
            },
            method="POST"
        )

        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                print("HTTP Status:", response.status)
                print("Response:", response.read().decode())

        except urllib.error.HTTPError as error:
            print("HTTP Status:", error.code)
            print("Response:", error.read().decode())


    print("\nTEST 1: Valid signature")
    send_webhook(signature)

    print("\nTEST 2: Invalid signature")
    send_webhook(signature)

def test_ai():
    client = genai.Client(
        api_key=os.getenv("GEMINI_SECRET_KEY")
    )

    # Store conversation history
    conversation = []

    print("MD Foods AI Assistant")
    print("Type 'exit' to end the conversation.\n")

    while True:
        message = input("You: ").strip()

        if message.lower() == "exit":
            print("Conversation ended.")
            break

        if not message:
            continue

        # Add customer's message to conversation history
        conversation.append(
            types.Content(
                role="user",
                parts=[types.Part(text=message)]
            )
        )

        try:
            # Send the entire conversation to Gemini
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=conversation,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION
                )
            )

            # Get Gemini's response
            reply = response.text

            print(f"\nMD Foods: {reply}\n")

            # Save Gemini's response to conversation history
            conversation.append(
                types.Content(
                    role="model",
                    parts=[types.Part(text=reply)]
                )
            )

        except Exception as error:
            print(f"\nError: {error}\n")

def test_ai_tool():
    # Initialize Gemini
    client = genai.Client(
        api_key=os.getenv("GEMINI_SECRET_KEY")
    )

    tools = [
        get_menu_tool,
        create_order_tool
    ]

    # Store conversation history
    conversation = []

    print("MD Foods AI Assistant")
    print("Type 'exit' to end the conversation.\n")

    while True:
        message = input("You: ").strip()

        if message.lower() == "exit":
            print("Conversation ended.")
            break

        if not message:
            continue

        # Add customer's message to conversation history
        conversation.append(
            types.Content(
                role="user",
                parts=[types.Part(text=message)]
            )
        )

        try:
            # Send the entire conversation to Gemini
            response =  client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=conversation,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    tools=tools,
                    automatic_function_calling=types.AutomaticFunctionCallingConfig(
                        disable=False
                    )
                ))

            # Get Gemini's response           
            print(f"\nMD Foods: {response.text}\n")
            conversation.append(response.candidates[0].content)
        except Exception as error:
            print(f"\nError: {error}\n")

def init_db():

    initialize_database()

    print("Database initialized successfully!")

def random_query_for_single_order():
    connection = sqlite3.connect("webhook_events.db")

    rows = connection.execute("""
        SELECT
            o.order_reference,
            o.total_amount,
            oi.item_name,
            oi.protein_name,
            oi.quantity,
            oi.unit_price,
            oi.line_total
        FROM orders o
        JOIN order_items oi ON o.order_id = oi.order_id
        WHERE o.order_reference = 'ORD-2991EB0A41BD'
    """).fetchall()

    for row in rows:
        print(row)

    connection.close()

#Send Whatsapp message
def send_whatsapp_text():

    recipient = "2348129584035"  # Replace with your test number

    result = send_text_message(
        recipient,
        "Hello! This is MD Foods. WhatsApp integration is working!"
    )

    print(result)

send_whatsapp_text()