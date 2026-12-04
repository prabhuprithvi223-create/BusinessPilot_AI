from ai_assistant import ask_gemini

message = "Hello Gemini! Introduce yourself in one sentence."

response = ask_gemini(message)

if response:
    print("\nGemini Response:")
    print(response)
else:
    print("Gemini connection failed.")