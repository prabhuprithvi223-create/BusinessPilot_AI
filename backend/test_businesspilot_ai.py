import json
from ai_assistant import process_customer_enquiry

message = "I need 10 LED bulbs and 2 ceiling fans. What is the total price?"

result = process_customer_enquiry(message)

print("\n========== BUSINESSPILOT AI RESULT ==========")

print(json.dumps(result, indent=4))

print("\n=============================================")