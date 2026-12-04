from database import get_db_connection
import os
import json
from dotenv import load_dotenv
from google import genai

# ==================================
# LOAD ENVIRONMENT VARIABLES
# ==================================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found in .env file")


# ==================================
# CONNECT TO GEMINI AI
# ==================================

client = genai.Client(api_key=api_key)


# ==================================
# FUNCTION 1: BASIC GEMINI RESPONSE
# ==================================

def ask_gemini(message):

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=message
        )

        return response.text

    except Exception as error:
        print("Gemini API Error:", error)
        return None


# ==================================
# FUNCTION 2: UNDERSTAND CUSTOMER MESSAGE
# ==================================

def understand_customer_message(message):

    prompt = f"""
    You are an AI assistant for an electrical and general hardware shop.

    Understand the customer's message.

    Identify:
    1. Customer intention
    2. Product names
    3. Required quantities

    Possible intentions:
    - price_enquiry
    - product_availability
    - general_enquiry
    - order_request

    Return valid JSON only.

    Do not invent products or quantities.
    If quantity is not mentioned, return null.

    Example:

    {{
        "intent": "price_enquiry",
        "products": [
            {{
                "product_name": "LED Bulb",
                "quantity": 10
            }},
            {{
                "product_name": "Ceiling Fan",
                "quantity": 2
            }}
        ]
    }}

    Customer message:
    {message}
    """

    response = ask_gemini(prompt)

    if not response:
        return None

    try:

        cleaned_response = response.replace(
            "```json", ""
        ).replace("```", "").strip()

        result = json.loads(cleaned_response)

        return result

    except json.JSONDecodeError:

        print("AI returned invalid JSON:", response)

        return None


# ==================================
# FUNCTION 3: SEARCH PRODUCTS IN MYSQL
# ==================================

def search_products_in_database(products):

    connection = get_db_connection()

    if not connection:
        return None

    cursor = connection.cursor(dictionary=True)

    results = []

    try:

        for item in products:

            product_name = item.get("product_name")
            quantity = item.get("quantity")

            # Validate product name

            if not product_name:
                results.append({
                    "error": "Product name is required"
                })
                continue

            # Validate quantity

            if (
                not isinstance(quantity, (int, float))
                or isinstance(quantity, bool)
                or quantity <= 0
            ):

                results.append({
                    "requested_product": product_name,
                    "error": "Valid product quantity is required"
                })

                continue

            # Search product in MySQL

            cursor.execute("""
                SELECT
                    product_id,
                    product_name,
                    brand,
                    selling_price,
                    stock_quantity,
                    minimum_stock,
                    unit
                FROM products
                WHERE product_name LIKE %s
            """, (f"%{product_name.rstrip('sS')}%",))

            product = cursor.fetchone()

            if product:

                price = float(product["selling_price"])
                stock = float(product["stock_quantity"])

                subtotal = price * quantity

                results.append({

                    "requested_product": product_name,

                    "product_id": product["product_id"],

                    "product_name": product["product_name"],

                    "brand": product["brand"],

                    "quantity": quantity,

                    "selling_price": price,

                    "available_stock": stock,

                    "stock_available": stock >= quantity,

                    "subtotal": round(subtotal, 2)

                })

            else:

                results.append({

                    "requested_product": product_name,

                    "error": "Product not found in database"

                })

        return results

    except Exception as error:

        print("Product Search Error:", error)

        return None

    finally:

        cursor.close()

        connection.close()


# ==================================
# FUNCTION 4: PROCESS CUSTOMER ENQUIRY
# ==================================

def process_customer_enquiry(message):

    # Step 1: Understand customer message using Gemini

    ai_result = understand_customer_message(message)

    if not ai_result:

        return {
            "error": "Could not understand customer message"
        }

    # Step 2: Extract products

    products = ai_result.get("products", [])

    if not products:

        return {
            "intent": ai_result.get("intent"),
            "message": "No products identified"
        }

    # Step 3: Search products in MySQL

    database_results = search_products_in_database(products)

    if database_results is None:

        return {
            "error": "Database search failed"
        }

    # Step 4: Calculate total amount

    total_amount = 0

    all_products_available = True

    for item in database_results:

        if "error" in item:

            all_products_available = False

            continue

        total_amount += item["subtotal"]

        if not item["stock_available"]:

            all_products_available = False

    # Step 5: Return complete result

    return {

        "intent": ai_result.get("intent"),

        "products": database_results,

        "total_amount": round(total_amount, 2),

        "all_products_available": all_products_available

    }
# ==================================
# AI LOW-STOCK RESTOCKING RECOMMENDATION
# ==================================

def generate_restock_recommendations():

    connection = get_db_connection()

    if not connection:
        return {
            "error": "Database connection failed"
        }

    cursor = connection.cursor(dictionary=True)

    try:

        # Get low-stock products
        cursor.execute("""
            SELECT
                product_id,
                product_name,
                brand,
                stock_quantity,
                minimum_stock,
                unit
            FROM products
            WHERE stock_quantity <= minimum_stock
        """)

        products = cursor.fetchall()

        if not products:
            return {
                "message": "All products have sufficient stock",
                "recommendations": []
            }

        # Prepare inventory data for Gemini
        inventory_data = []

        for product in products:

            inventory_data.append({
                "product_id": product["product_id"],
                "product_name": product["product_name"],
                "brand": product["brand"],
                "current_stock": float(product["stock_quantity"]),
                "minimum_stock": float(product["minimum_stock"]),
                "unit": product["unit"]
            })

        prompt = f"""
        You are an inventory management assistant
        for an electrical and hardware shop.

        Analyze the following low-stock products.

        For each product, provide:
        1. Restocking urgency (High, Medium, Low)
        2. Recommended purchase quantity
        3. A short explanation.

        Recommend enough quantity to bring stock
        to at least twice its minimum stock level,
        minus the current stock.

        Use only the supplied inventory data.
        Do not invent products.

        Return valid JSON only.

        Format:
        {{
            "recommendations": [
                {{
                    "product_id": 2,
                    "product_name": "LED Bulb 9W",
                    "urgency": "High",
                    "recommended_quantity": 18,
                    "reason": "Current stock is below minimum level"
                }}
            ]
        }}

        Inventory:
        {json.dumps(inventory_data)}
        """

        ai_response = ask_gemini(prompt)

        if not ai_response:
            return {
                "error": "Gemini AI response failed"
            }

        cleaned_response = ai_response.replace(
            "```json", ""
        ).replace("```", "").strip()

        result = json.loads(cleaned_response)

        return result

    except Exception as error:

        print("Restocking Recommendation Error:", error)

        return {
            "error": str(error)
        }

    finally:

        cursor.close()
        connection.close()
        # ==================================
# AI CUSTOMER REPLY GENERATION
# ==================================

def generate_customer_reply(message):

    # Step 1: Analyze customer enquiry
    result = process_customer_enquiry(message)

    if "error" in result:
        return result

    # Step 2: Prepare accurate database information
    prompt = f"""
    You are a helpful assistant for an electrical
    and hardware shop.

    Generate a polite and simple reply to the customer.

    Use ONLY the product information provided below.
    Do not invent prices, stock quantities or products.

    If a product is unavailable or insufficient in stock,
    clearly inform the customer.

    Customer message:
    {message}

    Verified inventory information:
    {json.dumps(result)}

    Write a short, friendly customer response.
    """

    # Step 3: Generate reply using Gemini
    response = ask_gemini(prompt)

    if not response:
        return {
            "error": "Could not generate customer reply"
        }

    return {
        "customer_reply": response,
        "enquiry_details": result
    }