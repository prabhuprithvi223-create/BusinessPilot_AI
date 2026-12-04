from flask import Blueprint, jsonify, request
from database import get_db_connection

api = Blueprint("api", __name__)


# 1. Get all categories
@api.route("/categories", methods=["GET"])
def get_categories():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM categories")

    categories = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(categories)


# 2. Get all products
@api.route("/products", methods=["GET"])
def get_products():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            p.product_id,
            p.product_name,
            p.brand,
            p.sku,
            p.unit,
            p.selling_price,
            p.stock_quantity,
            p.minimum_stock,
            c.category_name,
            c.category_type
        FROM products p
        LEFT JOIN categories c
        ON p.category_id = c.category_id
    """)

    products = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(products)


# 3. Search for a product
@api.route("/products/search", methods=["GET"])
def search_product():

    name = request.args.get("name", "")

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM products
        WHERE product_name LIKE %s
    """, ("%" + name + "%",))

    products = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(products)


# 4. Check product stock
@api.route("/products/<int:product_id>/stock", methods=["GET"])
def check_stock(product_id):

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT product_id, product_name, stock_quantity,
               minimum_stock, selling_price
        FROM products
        WHERE product_id = %s
    """, (product_id,))

    product = cursor.fetchone()

    cursor.close()
    connection.close()

    if not product:
        return jsonify({"error": "Product not found"}), 404

    return jsonify(product)
# 5. View all inventory
@api.route("/inventory", methods=["GET"])
def get_inventory():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            product_id,
            product_name,
            brand,
            stock_quantity,
            minimum_stock,
            unit
        FROM products
        ORDER BY product_name
    """)

    inventory = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(inventory)
# 6. Get low-stock products
@api.route("/inventory/low-stock", methods=["GET"])
def low_stock():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            product_id,
            product_name,
            stock_quantity,
            minimum_stock,
            unit
        FROM products
        WHERE stock_quantity <= minimum_stock
    """)

    products = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify({
        "low_stock_count": len(products),
        "products": products
    })
# 7. Update product stock
@api.route("/inventory/update/<int:product_id>", methods=["PUT"])
def update_stock(product_id):

    data = request.get_json(silent=True) or {}

    if "quantity" not in data:
        return jsonify({"error": "New quantity is required"}), 400

    try:
        new_quantity = float(data["quantity"])

        if new_quantity < 0:
            return jsonify({"error": "Stock cannot be negative"}), 400

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid quantity"}), 400

    reason = data.get("reason", "Manual stock update")

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute("""
            SELECT stock_quantity
            FROM products
            WHERE product_id = %s
            FOR UPDATE
        """, (product_id,))

        product = cursor.fetchone()

        if not product:
            connection.rollback()
            return jsonify({"error": "Product not found"}), 404

        previous_quantity = float(product["stock_quantity"])
        changed_quantity = new_quantity - previous_quantity

        cursor.execute("""
            UPDATE products
            SET stock_quantity = %s
            WHERE product_id = %s
        """, (new_quantity, product_id))

        cursor.execute("""
            INSERT INTO stock_history
            (product_id, previous_quantity, changed_quantity,
             new_quantity, change_reason)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            product_id,
            previous_quantity,
            changed_quantity,
            new_quantity,
            reason
        ))

        connection.commit()

        return jsonify({
            "message": "Stock updated successfully",
            "previous_quantity": previous_quantity,
            "new_quantity": new_quantity
        })

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()
        # 8. View stock history
@api.route("/inventory/history", methods=["GET"])
def stock_history():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            h.history_id,
            p.product_name,
            h.previous_quantity,
            h.changed_quantity,
            h.new_quantity,
            h.change_reason,
            h.created_at
        FROM stock_history h
        JOIN products p
        ON h.product_id = p.product_id
        ORDER BY h.created_at DESC
    """)

    history = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(history)