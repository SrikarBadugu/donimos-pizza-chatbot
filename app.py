from fastapi import FastAPI, Request
import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()
print("EMAIL_ADDRESS:", os.getenv("EMAIL_ADDRESS"))
print("EMAIL_PASSWORD:", os.getenv("EMAIL_PASSWORD"))

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL")

print("EMAIL_ADDRESS:", EMAIL_ADDRESS)
print("EMAIL_PASSWORD length:", len(EMAIL_PASSWORD) if EMAIL_PASSWORD else None)

app = FastAPI()

session_orders = {}

def send_email(to_email, subject, body):
    msg = EmailMessage()
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        smtp.send_message(msg)

@app.post("/webhook")
async def dialogflow_webhook(request: Request):
    body = await request.json()

    session_id = body.get("session")
    intent_name = body["queryResult"]["intent"]["displayName"]
    parameters = body["queryResult"].get("parameters", {})

    print("Intent:", intent_name)
    print("Parameters:", parameters)

    if session_id not in session_orders:
        session_orders[session_id] = []

    # Store pizza when ordered
    if intent_name == "Order Pizza":
        pizza_type = parameters.get("Pizza_type")
        pizza_size = parameters.get("Pizza_size")

        session_orders[session_id].append({
            "type": pizza_type,
            "size": pizza_size
        })

        print("Current Orders:", session_orders[session_id])

        return {
            "fulfillmentText": f"{pizza_size} {pizza_type} pizza added to your order 🍕. Would you like to add another?"
        }

    # Final confirmation
    if intent_name == "CustomerDetails":
        name = parameters.get("CustomerName")

        pizzas = session_orders.get(session_id, [])

        pizza_summary = ", ".join(
            [f"{p['size']} {p['type']}" for p in pizzas]
        )

        response_text = f"Thank you {name}! Your order for {pizza_summary} has been placed successfully 🍕"

        session_orders[session_id] = []

        customer_email = parameters.get("CustomerEmail")

        # Email body
        email_body = (
            f"Hello {name},\n\n"
            f"Thank you for ordering from Donimo's Pizza!\n\n"
            f"Order Details:\n"
            f"{pizza_summary}\n\n"
            #f"Total Amount: ${total}\n\n"
            f"Your order will arrive in 30 minutes.\n\n"
            f"Enjoy your meal! 🍕"
        )

        # Send email to customer
        send_email(customer_email, "Your Donimo's Pizza Order Confirmation", email_body)

        # Send email to admin
        send_email(
            ADMIN_EMAIL,
            "New Pizza Order Received",
            f"Customer: {name}\nEmail: {customer_email}\nOrder: {pizza_summary}"
        )

        return {
            "fulfillmentText": response_text
        }

    return {
        "fulfillmentText": "We have received your order. You will receive a confirmation shortly. Thank you for ordering Donimo's Pizza!"   
    }