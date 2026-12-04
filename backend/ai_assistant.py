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
# COMMON JSON CLEANER
# ==================================

def clean_json_response(response):

    cleaned = response.replace("```json", "")
    cleaned = cleaned.replace("```", "").strip()

    return json.loads(cleaned)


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
    You are an AI assistant for an electrical
    and general hardware shop.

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

    IMPORTANT RULES:

    - If the customer asks for a price without quantity,
      return quantity as null.
    - Never invent a quantity.
    - Identify product names accurately.
    - Return valid JSON only.

    Example 1:

    {{
        "intent": "price_enquiry",
        "products": [
            {{
                "product_name": "LED",
                "quantity": null
            }}
        ]
    }}

    Example 2:

    {{
        "intent": "order_request",
        "products": [
            {{
                "product_name": "LED Bulb",
                "quantity": 10
            }}
        ]
    }}

    Example 3:

    {{
        "intent": "product_availability",
        "products": [
            {{
                "product_name": "LED Bulb",
                "quantity": null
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

        return clean_json_response(response)

    except Exception as error:

        print("AI JSON Error:", error)
        print("AI Response:", response)

        return None


# ==================================
# FUNCTION 3: SEARCH PRODUCTS IN MYSQL
# ==================================

def search_products_in_database(products, intent="general_enquiry"):

    connection = get_db_connection()

    if not connection:
        return None

    cursor = connection.cursor(dictionary=True)

    results = []

    try:

        for item in products:

            product_name = item.get("product_name")
            quantity = item.get("quantity")

            if not product_name:

                results.append({
                    "error": "Product name is required"
                })

                continue

            # Quantity is compulsory only for orders.

            if intent == "order_request":

                if (
                    not isinstance(quantity, (int, float))
                    or isinstance(quantity, bool)
                    or quantity <= 0
                ):

                    results.append({
                        "requested_product": product_name,
                        "error": "Please specify a valid quantity."
                    })

                    continue

            # For price enquiries, use one unit
            # when quantity has not been specified.

            effective_quantity = quantity

            if effective_quantity is None:

                effective_quantity = 1

            # Search exact product name first.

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
                WHERE LOWER(product_name) = LOWER(%s)
                LIMIT 1
            """, (product_name,))

            product = cursor.fetchone()

            # If exact match is unavailable,
            # search using partial product name.

            if not product:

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
                    ORDER BY
                        CASE
                            WHEN LOWER(product_name) LIKE LOWER(%s)
                            THEN 0
                            ELSE 1
                        END
                    LIMIT 1
                """, (
                    f"%{product_name}%",
                    f"{product_name}%"
                ))

                product = cursor.fetchone()

            if not product:

                results.append({
                    "requested_product": product_name,
                    "error": "Product not found in database"
                })

                continue

            price = float(product["selling_price"])
            stock = float(product["stock_quantity"])

            # For price enquiries without quantity,
            # show the price of one unit.

            subtotal = round(
                price * effective_quantity,
                2
            )

            stock_available = stock > 0

            if quantity is not None:

                stock_available = (
                    stock >= float(quantity)
                )

            results.append({

                "requested_product": product_name,

                "product_id": product["product_id"],

                "product_name": product["product_name"],

                "brand": product["brand"],

                "quantity": quantity,

                "selling_price": price,

                "available_stock": stock,

                "unit": product["unit"],

                "stock_available": stock_available,

                "subtotal": subtotal

            })

        return results

    except Exception as error:

        print("Product Search Error:", error)

        return None

    finally:

        cursor.close()
        connection.close()


# ==================================
# FUNCTION 4: CREATE READABLE RESPONSE
# ==================================

def create_enquiry_message(intent, products, total_amount):

    messages = []

    for product in products:

        if "error" in product:

            messages.append(
                f"{product.get('requested_product', 'Product')}: "
                f"{product['error']}"
            )

            continue

        name = product["product_name"]

        price = product["selling_price"]

        stock = product["available_stock"]

        unit = product.get("unit") or "unit"

        if intent == "price_enquiry":

            messages.append(
                f"{name} costs ₹{price:.2f} per {unit}. "
                f"Available stock: {stock:g} {unit}."
            )

        elif intent == "product_availability":

            if stock > 0:

                messages.append(
                    f"Yes! {name} is available. "
                    f"Current stock: {stock:g} {unit}."
                )

            else:

                messages.append(
                    f"Sorry, {name} is currently out of stock."
                )

        elif intent == "order_request":

            if product["stock_available"]:

                messages.append(
                    f"{product.get('quantity')} {unit} of "
                    f"{name} are available. "
                    f"Subtotal: ₹{product['subtotal']:.2f}."
                )

            else:

                messages.append(
                    f"Insufficient stock for {name}. "
                    f"Available stock: {stock:g} {unit}."
                )

        else:

            messages.append(
                f"{name}: ₹{price:.2f} per {unit}. "
                f"Available stock: {stock:g} {unit}."
            )

    if not messages:

        return "I couldn't identify any products."

    response = "\n".join(messages)

    if intent == "order_request":

        response += (
            f"\nTotal amount: ₹{total_amount:.2f}"
        )

    return response


# ==================================
# FUNCTION 5: PROCESS CUSTOMER ENQUIRY
# ==================================

def process_customer_enquiry(message):

    # Step 1: Understand customer message.

    ai_result = understand_customer_message(message)

    if not ai_result:

        return {
            "error": "Could not understand customer message"
        }

    intent = ai_result.get(
        "intent",
        "general_enquiry"
    )

    products = ai_result.get("products", [])

    if not products:

        return {
            "intent": intent,
            "message": "No products identified."
        }

    # Step 2: Search products in MySQL.

    database_results = search_products_in_database(
        products,
        intent
    )

    if database_results is None:

        return {
            "error": "Database search failed"
        }

    # Step 3: Calculate total.

    total_amount = 0

    all_products_available = True

    for item in database_results:

        if "error" in item:

            all_products_available = False

            continue

        if intent == "order_request":

            total_amount += item["subtotal"]

            if not item["stock_available"]:

                all_products_available = False

    # Step 4: Generate readable response.

    readable_message = create_enquiry_message(
        intent,
        database_results,
        total_amount
    )

    # Step 5: Return structured result.

    return {

        "intent": intent,

        "message": readable_message,

        "products": database_results,

        "total_amount": round(total_amount, 2),

        "all_products_available": all_products_available

    }


# ==================================
# FUNCTION 6: AI LOW-STOCK RESTOCKING
# ==================================

def generate_restock_recommendations():

    connection = get_db_connection()

    if not connection:

        return {
            "error": "Database connection failed"
        }

    cursor = connection.cursor(dictionary=True)

    try:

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

        inventory_data = []

        for product in products:

            inventory_data.append({

                "product_id": product["product_id"],

                "product_name": product["product_name"],

                "brand": product["brand"],

                "current_stock": float(
                    product["stock_quantity"]
                ),

                "minimum_stock": float(
                    product["minimum_stock"]
                ),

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

        return clean_json_response(ai_response)

    except Exception as error:

        print("Restocking Recommendation Error:", error)

        return {
            "error": str(error)
        }

    finally:

        cursor.close()
        connection.close()


# ==================================
# FUNCTION 7: AI CUSTOMER REPLY
# ==================================

def generate_customer_reply(message):

    result = process_customer_enquiry(message)

    if "error" in result:

        return result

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

    response = ask_gemini(prompt)

    if not response:

        return {
            "error": "Could not generate customer reply"
        }

    return {

        "customer_reply": response,

        "enquiry_details": result

    }