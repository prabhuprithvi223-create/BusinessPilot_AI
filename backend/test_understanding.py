import json
from ai_assistant import understand_customer_message

message = "I need 10 LED bulbs and 2 ceiling fans. What is the total price?"

result = understand_customer_message(message)

print("\nAI Understanding Result:")

if result:
    print(json.dumps(result, indent=4))
else:
    print("Could not understand the customer message.")