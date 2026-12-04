from flask import Blueprint, jsonify, request
from database import get_db_connection

from ai_assistant import (
    process_customer_enquiry,
    generate_restock_recommendations,
    generate_customer_reply
)

api = Blueprint("api", __name__)


# =========================================================
# COMMON VALIDATION FUNCTIONS
# =========================================================

def valid_quantity(value):
    """Accept positive whole-number quantities only."""
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value > 0
    )


def get_json_data():
    return request.get_json(silent=True) or {}


def database_error():
    return jsonify({"error": "Database connection failed"}), 500


# =========================================================
# 1. CATEGORY MANAGEMENT
# =========================================================

@api.route("/categories", methods=["GET"])
def get_categories():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM categories")
        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 2. PRODUCT MANAGEMENT
# =========================================================

@api.route("/products", methods=["GET"])
def get_products():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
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
            ORDER BY p.product_id DESC
        """)

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/products/search", methods=["GET"])
def search_product():

    name = request.args.get("name", "").strip()

    if not name:
        return jsonify({"error": "Search name is required"}), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM products
            WHERE product_name LIKE %s
            ORDER BY product_name
        """, ("%" + name + "%",))

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/products/<int:product_id>/stock", methods=["GET"])
def check_stock(product_id):

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                product_id,
                product_name,
                stock_quantity,
                minimum_stock,
                selling_price
            FROM products
            WHERE product_id = %s
        """, (product_id,))

        product = cursor.fetchone()

        if not product:
            return jsonify({"error": "Product not found"}), 404

        return jsonify(product), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/products", methods=["POST"])
def add_product():

    data = get_json_data()

    required_fields = [
        "product_name",
        "category_id",
        "unit",
        "purchase_price",
        "selling_price",
        "stock_quantity",
        "minimum_stock"
    ]

    for field in required_fields:
        if field not in data or data[field] is None:
            return jsonify({"error": f"{field} is required"}), 400

    if not str(data["product_name"]).strip():
        return jsonify({"error": "Product name cannot be empty"}), 400

    try:
        purchase_price = float(data["purchase_price"])
        selling_price = float(data["selling_price"])
        stock_quantity = float(data["stock_quantity"])
        minimum_stock = float(data["minimum_stock"])
        gst_percentage = float(data.get("gst_percentage", 18))

        if min(
            purchase_price,
            selling_price,
            stock_quantity,
            minimum_stock,
            gst_percentage
        ) < 0:
            return jsonify({
                "error": "Prices, stock and GST cannot be negative"
            }), 400

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid numeric product details"}), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO products (
                product_name,
                brand,
                category_id,
                sku,
                description,
                unit,
                purchase_price,
                selling_price,
                stock_quantity,
                minimum_stock,
                gst_percentage
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data["product_name"].strip(),
            data.get("brand"),
            data["category_id"],
            data.get("sku"),
            data.get("description"),
            data["unit"],
            purchase_price,
            selling_price,
            stock_quantity,
            minimum_stock,
            gst_percentage
        ))

        product_id = cursor.lastrowid
        connection.commit()

        return jsonify({
            "message": "Product added successfully",
            "product_id": product_id
        }), 201

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/products/<int:product_id>", methods=["PUT"])
def update_product(product_id):

    data = get_json_data()

    allowed_fields = [
        "product_name",
        "brand",
        "category_id",
        "sku",
        "description",
        "unit",
        "purchase_price",
        "selling_price",
        "minimum_stock",
        "gst_percentage"
    ]

    update_fields = []
    values = []

    for field in allowed_fields:
        if field in data:
            update_fields.append(f"{field} = %s")
            values.append(data[field])

    if not update_fields:
        return jsonify({"error": "No valid fields provided"}), 400

    for field in [
        "purchase_price",
        "selling_price",
        "minimum_stock",
        "gst_percentage"
    ]:
        if field in data:
            try:
                number = float(data[field])

                if number < 0:
                    return jsonify({
                        "error": f"{field} cannot be negative"
                    }), 400

                values[[
                    f for f in allowed_fields if f in data
                ].index(field)] = number

            except (ValueError, TypeError):
                return jsonify({
                    "error": f"Invalid {field}"
                }), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT product_id
            FROM products
            WHERE product_id = %s
        """, (product_id,))

        if not cursor.fetchone():
            return jsonify({"error": "Product not found"}), 404

        values.append(product_id)

        query = f"""
            UPDATE products
            SET {', '.join(update_fields)}
            WHERE product_id = %s
        """

        cursor.execute(query, tuple(values))
        connection.commit()

        return jsonify({
            "message": "Product updated successfully",
            "product_id": product_id
        }), 200

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT product_id, product_name
            FROM products
            WHERE product_id = %s
        """, (product_id,))

        product = cursor.fetchone()

        if not product:
            return jsonify({"error": "Product not found"}), 404

        cursor.execute("""
            DELETE FROM products
            WHERE product_id = %s
        """, (product_id,))

        connection.commit()

        return jsonify({
            "message": "Product deleted successfully",
            "product_id": product_id,
            "product_name": product["product_name"]
        }), 200

    except Exception as error:
        connection.rollback()

        return jsonify({
            "error": str(error),
            "message": (
                "Product could not be deleted. "
                "It may be linked to existing orders or quotations."
            )
        }), 400

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 3. INVENTORY MANAGEMENT
# =========================================================

@api.route("/inventory", methods=["GET"])
def get_inventory():

    connection = get_db_connection()

    if not connection:
        return database_error()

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
            ORDER BY product_name
        """)

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/inventory/low-stock", methods=["GET"])
def low_stock():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                product_id,
                product_name,
                stock_quantity,
                minimum_stock,
                unit
            FROM products
            WHERE stock_quantity <= minimum_stock
            ORDER BY stock_quantity ASC
        """)

        products = cursor.fetchall()

        return jsonify({
            "low_stock_count": len(products),
            "products": products
        }), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/inventory/update/<int:product_id>", methods=["PUT"])
def update_stock(product_id):

    data = get_json_data()

    if "quantity" not in data:
        return jsonify({"error": "New quantity is required"}), 400

    try:
        new_quantity = float(data["quantity"])

        if new_quantity < 0:
            return jsonify({
                "error": "Stock cannot be negative"
            }), 400

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid quantity"}), 400

    reason = data.get("reason", "Manual stock update")

    connection = get_db_connection()

    if not connection:
        return database_error()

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
            INSERT INTO stock_history (
                product_id,
                previous_quantity,
                changed_quantity,
                new_quantity,
                change_reason
            )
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
            "changed_quantity": changed_quantity,
            "new_quantity": new_quantity
        }), 200

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/inventory/history", methods=["GET"])
def stock_history():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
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

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 4. CUSTOMER MANAGEMENT
# =========================================================

@api.route("/customers", methods=["GET"])
def get_customers():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM customers
            ORDER BY customer_id DESC
        """)

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/customers", methods=["POST"])
def add_customer():

    data = get_json_data()

    customer_name = data.get("customer_name")

    if not customer_name or not str(customer_name).strip():
        return jsonify({"error": "Customer name is required"}), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO customers (
                customer_name,
                phone,
                email,
                address
            )
            VALUES (%s, %s, %s, %s)
        """, (
            str(customer_name).strip(),
            data.get("phone"),
            data.get("email"),
            data.get("address")
        ))

        connection.commit()

        return jsonify({
            "message": "Customer added successfully",
            "customer_id": cursor.lastrowid
        }), 201

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/customers/search", methods=["GET"])
def search_customers():

    name = request.args.get("name", "").strip()

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM customers
            WHERE customer_name LIKE %s
        """, ("%" + name + "%",))

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/customers/<int:customer_id>", methods=["PUT"])
def update_customer(customer_id):

    data = get_json_data()

    customer_name = data.get("customer_name")

    if not customer_name or not str(customer_name).strip():
        return jsonify({"error": "Customer name is required"}), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT customer_id
            FROM customers
            WHERE customer_id = %s
        """, (customer_id,))

        if not cursor.fetchone():
            return jsonify({"error": "Customer not found"}), 404

        cursor.execute("""
            UPDATE customers
            SET customer_name = %s,
                phone = %s,
                email = %s,
                address = %s
            WHERE customer_id = %s
        """, (
            str(customer_name).strip(),
            data.get("phone"),
            data.get("email"),
            data.get("address"),
            customer_id
        ))

        connection.commit()

        return jsonify({
            "message": "Customer updated successfully"
        }), 200

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 5. ENQUIRY MANAGEMENT
# =========================================================

@api.route("/enquiries", methods=["POST"])
def create_enquiry():

    data = get_json_data()

    customer_message = data.get("customer_message")
    customer_id = data.get("customer_id")

    if not customer_message or not str(customer_message).strip():
        return jsonify({
            "error": "Customer message is required"
        }), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO enquiries (
                customer_id,
                customer_message
            )
            VALUES (%s, %s)
        """, (customer_id, customer_message))

        enquiry_id = cursor.lastrowid
        connection.commit()

        return jsonify({
            "message": "Enquiry submitted successfully",
            "enquiry_id": enquiry_id,
            "enquiry_status": "Received"
        }), 201

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/enquiries", methods=["GET"])
def get_enquiries():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                e.enquiry_id,
                e.customer_id,
                c.customer_name,
                e.customer_message,
                e.enquiry_status,
                e.created_at
            FROM enquiries e
            LEFT JOIN customers c
                ON e.customer_id = c.customer_id
            ORDER BY e.created_at DESC
        """)

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/enquiries/<int:enquiry_id>", methods=["GET"])
def get_enquiry(enquiry_id):

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                e.enquiry_id,
                e.customer_id,
                c.customer_name,
                e.customer_message,
                e.enquiry_status,
                e.created_at
            FROM enquiries e
            LEFT JOIN customers c
                ON e.customer_id = c.customer_id
            WHERE e.enquiry_id = %s
        """, (enquiry_id,))

        enquiry = cursor.fetchone()

        if not enquiry:
            return jsonify({"error": "Enquiry not found"}), 404

        return jsonify(enquiry), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/enquiries/<int:enquiry_id>/status", methods=["PUT"])
def update_enquiry_status(enquiry_id):

    data = get_json_data()
    status = data.get("enquiry_status")

    allowed_statuses = [
        "Received",
        "Processing",
        "Quoted",
        "Converted",
        "Closed"
    ]

    if status not in allowed_statuses:
        return jsonify({"error": "Invalid enquiry status"}), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT enquiry_id
            FROM enquiries
            WHERE enquiry_id = %s
        """, (enquiry_id,))

        if not cursor.fetchone():
            return jsonify({"error": "Enquiry not found"}), 404

        cursor.execute("""
            UPDATE enquiries
            SET enquiry_status = %s
            WHERE enquiry_id = %s
        """, (status, enquiry_id))

        connection.commit()

        return jsonify({
            "message": "Enquiry status updated successfully",
            "enquiry_id": enquiry_id,
            "enquiry_status": status
        }), 200

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 6. ORDER MANAGEMENT
# =========================================================

@api.route("/orders", methods=["GET"])
def get_orders():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                o.order_id,
                c.customer_name,
                o.total_amount,
                o.order_status,
                o.created_at
            FROM orders o
            LEFT JOIN customers c
                ON o.customer_id = c.customer_id
            ORDER BY o.order_id DESC
        """)

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/orders", methods=["POST"])
def create_order():

    data = get_json_data()

    customer_id = data.get("customer_id")
    items = data.get("items", [])

    if not customer_id or not isinstance(items, list) or not items:
        return jsonify({
            "error": "Customer ID and order items are required"
        }), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute("""
            SELECT customer_id
            FROM customers
            WHERE customer_id = %s
        """, (customer_id,))

        if not cursor.fetchone():
            connection.rollback()
            return jsonify({"error": "Customer not found"}), 404

        # Combine duplicate product IDs before validating stock.
        quantities = {}

        for item in items:

            if not isinstance(item, dict):
                connection.rollback()
                return jsonify({"error": "Invalid order item"}), 400

            product_id = item.get("product_id")
            quantity = item.get("quantity")

            if (
                not isinstance(product_id, int)
                or isinstance(product_id, bool)
                or product_id <= 0
                or not valid_quantity(quantity)
            ):
                connection.rollback()
                return jsonify({
                    "error": "Valid product ID and positive whole-number quantity are required"
                }), 400

            quantities[product_id] = (
                quantities.get(product_id, 0) + quantity
            )

        total_amount = 0
        order_items = []

        for product_id, quantity in quantities.items():

            cursor.execute("""
                SELECT
                    product_id,
                    product_name,
                    selling_price,
                    stock_quantity
                FROM products
                WHERE product_id = %s
                FOR UPDATE
            """, (product_id,))

            product = cursor.fetchone()

            if not product:
                connection.rollback()
                return jsonify({
                    "error": f"Product ID {product_id} not found"
                }), 404

            available_stock = float(product["stock_quantity"])

            if available_stock < quantity:
                connection.rollback()
                return jsonify({
                    "error": f"Insufficient stock for {product['product_name']}",
                    "available_stock": available_stock,
                    "requested_quantity": quantity
                }), 400

            price = float(product["selling_price"])
            subtotal = price * quantity
            total_amount += subtotal

            order_items.append({
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": price,
                "subtotal": subtotal
            })

        cursor.execute("""
            INSERT INTO orders (
                customer_id,
                total_amount,
                order_status
            )
            VALUES (%s, %s, 'Pending Approval')
        """, (customer_id, total_amount))

        order_id = cursor.lastrowid

        for item in order_items:
            cursor.execute("""
                INSERT INTO order_items (
                    order_id,
                    product_id,
                    quantity,
                    unit_price,
                    subtotal
                )
                VALUES (%s, %s, %s, %s, %s)
            """, (
                order_id,
                item["product_id"],
                item["quantity"],
                item["unit_price"],
                item["subtotal"]
            ))

        cursor.execute("""
            INSERT INTO approvals (
                order_id,
                action_type,
                approval_status
            )
            VALUES (%s, 'Order', 'Pending')
        """, (order_id,))

        connection.commit()

        return jsonify({
            "message": "Order created successfully. Waiting for owner approval.",
            "order_id": order_id,
            "total_amount": round(total_amount, 2),
            "order_status": "Pending Approval",
            "all_products_available": True
        }), 201

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/orders/<int:order_id>", methods=["GET"])
def get_order_details(order_id):

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT *
            FROM orders
            WHERE order_id = %s
        """, (order_id,))

        order = cursor.fetchone()

        if not order:
            return jsonify({"error": "Order not found"}), 404

        cursor.execute("""
            SELECT
                oi.product_id,
                p.product_name,
                oi.quantity,
                oi.unit_price,
                oi.subtotal
            FROM order_items oi
            JOIN products p
                ON oi.product_id = p.product_id
            WHERE oi.order_id = %s
        """, (order_id,))

        order["items"] = cursor.fetchall()

        return jsonify(order), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 7. ORDER APPROVAL MANAGEMENT
# =========================================================

@api.route("/approvals/pending", methods=["GET"])
def get_pending_approvals():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                a.approval_id,
                a.order_id,
                c.customer_name,
                o.total_amount,
                o.order_status,
                a.approval_status,
                a.created_at
            FROM approvals a
            JOIN orders o
                ON a.order_id = o.order_id
            JOIN customers c
                ON o.customer_id = c.customer_id
            WHERE a.approval_status = 'Pending'
              AND a.order_id IS NOT NULL
            ORDER BY a.approval_id DESC
        """)

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/approvals/<int:approval_id>/decision", methods=["POST"])
def decide_order_approval(approval_id):

    data = get_json_data()
    decision = data.get("decision")

    if decision not in ["Approved", "Rejected"]:
        return jsonify({
            "error": "Decision must be Approved or Rejected"
        }), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute("""
            SELECT approval_id, order_id, approval_status
            FROM approvals
            WHERE approval_id = %s
              AND order_id IS NOT NULL
            FOR UPDATE
        """, (approval_id,))

        approval = cursor.fetchone()

        if not approval:
            connection.rollback()
            return jsonify({"error": "Approval not found"}), 404

        if approval["approval_status"] != "Pending":
            connection.rollback()
            return jsonify({
                "error": "This order has already been processed"
            }), 400

        order_id = approval["order_id"]

        cursor.execute("""
            SELECT order_id, order_status
            FROM orders
            WHERE order_id = %s
            FOR UPDATE
        """, (order_id,))

        order = cursor.fetchone()

        if not order or order["order_status"] != "Pending Approval":
            connection.rollback()
            return jsonify({
                "error": "Order is not pending approval"
            }), 400

        if decision == "Approved":

            cursor.execute("""
                SELECT product_id, quantity
                FROM order_items
                WHERE order_id = %s
            """, (order_id,))

            items = cursor.fetchall()

            if not items:
                connection.rollback()
                return jsonify({"error": "Order has no items"}), 400

            # Check all stock before deducting any stock.
            for item in items:

                cursor.execute("""
                    SELECT product_name, stock_quantity
                    FROM products
                    WHERE product_id = %s
                    FOR UPDATE
                """, (item["product_id"],))

                product = cursor.fetchone()

                if (
                    not product
                    or float(product["stock_quantity"]) < float(item["quantity"])
                ):
                    connection.rollback()
                    return jsonify({
                        "error": f"Insufficient stock for product ID {item['product_id']}"
                    }), 400

            # Deduct stock after every item passes validation.
            for item in items:

                cursor.execute("""
                    SELECT stock_quantity
                    FROM products
                    WHERE product_id = %s
                    FOR UPDATE
                """, (item["product_id"],))

                product = cursor.fetchone()

                previous_quantity = float(product["stock_quantity"])
                new_quantity = previous_quantity - float(item["quantity"])

                cursor.execute("""
                    UPDATE products
                    SET stock_quantity = %s
                    WHERE product_id = %s
                """, (new_quantity, item["product_id"]))

                cursor.execute("""
                    INSERT INTO stock_history (
                        product_id,
                        previous_quantity,
                        changed_quantity,
                        new_quantity,
                        change_reason
                    )
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    item["product_id"],
                    previous_quantity,
                    -float(item["quantity"]),
                    new_quantity,
                    f"Order #{order_id} approved"
                ))

        cursor.execute("""
            UPDATE approvals
            SET approval_status = %s
            WHERE approval_id = %s
        """, (decision, approval_id))

        cursor.execute("""
            UPDATE orders
            SET order_status = %s
            WHERE order_id = %s
        """, (decision, order_id))

        connection.commit()

        return jsonify({
            "message": f"Order {decision.lower()} successfully",
            "order_id": order_id,
            "approval_status": decision,
            "order_status": decision
        }), 200

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 8. QUOTATION MANAGEMENT
# =========================================================

@api.route("/quotations", methods=["GET"])
def get_quotations():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                q.quotation_id,
                c.customer_name,
                q.total_amount,
                q.quotation_status,
                q.created_at
            FROM quotations q
            LEFT JOIN customers c
                ON q.customer_id = c.customer_id
            ORDER BY q.quotation_id DESC
        """)

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/quotations", methods=["POST"])
def create_quotation():

    data = get_json_data()

    customer_id = data.get("customer_id")
    items = data.get("items", [])

    if not customer_id or not isinstance(items, list) or not items:
        return jsonify({
            "error": "Customer ID and quotation items are required"
        }), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute("""
            SELECT customer_id
            FROM customers
            WHERE customer_id = %s
        """, (customer_id,))

        if not cursor.fetchone():
            connection.rollback()
            return jsonify({"error": "Customer not found"}), 404

        quantities = {}

        for item in items:

            if not isinstance(item, dict):
                connection.rollback()
                return jsonify({"error": "Invalid quotation item"}), 400

            product_id = item.get("product_id")
            quantity = item.get("quantity")

            if (
                not isinstance(product_id, int)
                or isinstance(product_id, bool)
                or product_id <= 0
                or not valid_quantity(quantity)
            ):
                connection.rollback()
                return jsonify({
                    "error": "Valid product ID and positive whole-number quantity are required"
                }), 400

            quantities[product_id] = (
                quantities.get(product_id, 0) + quantity
            )

        total_amount = 0
        quotation_items = []

        for product_id, quantity in quantities.items():

            cursor.execute("""
                SELECT
                    product_id,
                    product_name,
                    selling_price,
                    stock_quantity
                FROM products
                WHERE product_id = %s
                FOR UPDATE
            """, (product_id,))

            product = cursor.fetchone()

            if not product:
                connection.rollback()
                return jsonify({
                    "error": f"Product ID {product_id} not found"
                }), 404

            available_stock = float(product["stock_quantity"])

            if available_stock < quantity:
                connection.rollback()
                return jsonify({
                    "error": f"Insufficient stock for {product['product_name']}",
                    "available_stock": available_stock,
                    "requested_quantity": quantity
                }), 400

            price = float(product["selling_price"])
            subtotal = price * quantity
            total_amount += subtotal

            quotation_items.append({
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": price,
                "subtotal": subtotal
            })

        cursor.execute("""
            INSERT INTO quotations (
                customer_id,
                total_amount,
                quotation_status
            )
            VALUES (%s, %s, 'Draft')
        """, (customer_id, total_amount))

        quotation_id = cursor.lastrowid

        for item in quotation_items:
            cursor.execute("""
                INSERT INTO quotation_items (
                    quotation_id,
                    product_id,
                    quantity,
                    unit_price,
                    subtotal
                )
                VALUES (%s, %s, %s, %s, %s)
            """, (
                quotation_id,
                item["product_id"],
                item["quantity"],
                item["unit_price"],
                item["subtotal"]
            ))

        connection.commit()

        return jsonify({
            "message": "Quotation created successfully",
            "quotation_id": quotation_id,
            "customer_id": customer_id,
            "total_amount": round(total_amount, 2),
            "quotation_status": "Draft",
            "all_products_available": True,
            "items": quotation_items
        }), 201

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/quotations/<int:quotation_id>", methods=["GET"])
def get_quotation_details(quotation_id):

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                q.quotation_id,
                q.customer_id,
                c.customer_name,
                q.total_amount,
                q.quotation_status,
                q.created_at
            FROM quotations q
            JOIN customers c
                ON q.customer_id = c.customer_id
            WHERE q.quotation_id = %s
        """, (quotation_id,))

        quotation = cursor.fetchone()

        if not quotation:
            return jsonify({"error": "Quotation not found"}), 404

        cursor.execute("""
            SELECT
                qi.product_id,
                p.product_name,
                qi.quantity,
                qi.unit_price,
                qi.subtotal
            FROM quotation_items qi
            JOIN products p
                ON qi.product_id = p.product_id
            WHERE qi.quotation_id = %s
        """, (quotation_id,))

        quotation["items"] = cursor.fetchall()

        return jsonify(quotation), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/quotations/<int:quotation_id>/submit", methods=["POST"])
def submit_quotation(quotation_id):

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute("""
            SELECT quotation_id, quotation_status
            FROM quotations
            WHERE quotation_id = %s
            FOR UPDATE
        """, (quotation_id,))

        quotation = cursor.fetchone()

        if not quotation:
            connection.rollback()
            return jsonify({"error": "Quotation not found"}), 404

        if quotation["quotation_status"] != "Draft":
            connection.rollback()
            return jsonify({
                "error": "Only draft quotations can be submitted"
            }), 400

        cursor.execute("""
            UPDATE quotations
            SET quotation_status = 'Pending Approval'
            WHERE quotation_id = %s
        """, (quotation_id,))

        cursor.execute("""
            INSERT INTO approvals (
                quotation_id,
                action_type,
                approval_status
            )
            VALUES (%s, 'Quotation', 'Pending')
        """, (quotation_id,))

        connection.commit()

        return jsonify({
            "message": "Quotation submitted for owner approval",
            "quotation_id": quotation_id,
            "quotation_status": "Pending Approval"
        }), 200

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/approvals/quotations/pending", methods=["GET"])
def get_pending_quotations():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                a.approval_id,
                a.quotation_id,
                c.customer_name,
                q.total_amount,
                q.quotation_status,
                a.approval_status,
                a.created_at
            FROM approvals a
            JOIN quotations q
                ON a.quotation_id = q.quotation_id
            JOIN customers c
                ON q.customer_id = c.customer_id
            WHERE a.approval_status = 'Pending'
              AND a.quotation_id IS NOT NULL
            ORDER BY a.approval_id DESC
        """)

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/approvals/quotations/<int:approval_id>/decision", methods=["POST"])
def decide_quotation_approval(approval_id):

    data = get_json_data()
    decision = data.get("decision")

    if decision not in ["Approved", "Rejected"]:
        return jsonify({
            "error": "Decision must be Approved or Rejected"
        }), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute("""
            SELECT approval_id, quotation_id, approval_status
            FROM approvals
            WHERE approval_id = %s
              AND quotation_id IS NOT NULL
            FOR UPDATE
        """, (approval_id,))

        approval = cursor.fetchone()

        if not approval:
            connection.rollback()
            return jsonify({
                "error": "Quotation approval not found"
            }), 404

        if approval["approval_status"] != "Pending":
            connection.rollback()
            return jsonify({
                "error": "Quotation has already been processed"
            }), 400

        quotation_id = approval["quotation_id"]

        cursor.execute("""
            SELECT quotation_status
            FROM quotations
            WHERE quotation_id = %s
            FOR UPDATE
        """, (quotation_id,))

        quotation = cursor.fetchone()

        if (
            not quotation
            or quotation["quotation_status"] != "Pending Approval"
        ):
            connection.rollback()
            return jsonify({
                "error": "Quotation is not pending approval"
            }), 400

        cursor.execute("""
            UPDATE approvals
            SET approval_status = %s
            WHERE approval_id = %s
        """, (decision, approval_id))

        cursor.execute("""
            UPDATE quotations
            SET quotation_status = %s
            WHERE quotation_id = %s
        """, (decision, quotation_id))

        connection.commit()

        return jsonify({
            "message": f"Quotation {decision.lower()} successfully",
            "quotation_id": quotation_id,
            "approval_status": decision,
            "quotation_status": decision
        }), 200

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 9. CREATE ORDER FROM APPROVED QUOTATION
# =========================================================

@api.route("/quotations/<int:quotation_id>/create-order", methods=["POST"])
def create_order_from_quotation(quotation_id):

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute("""
            SELECT *
            FROM quotations
            WHERE quotation_id = %s
            FOR UPDATE
        """, (quotation_id,))

        quotation = cursor.fetchone()

        if not quotation:
            connection.rollback()
            return jsonify({"error": "Quotation not found"}), 404

        if quotation["quotation_status"] != "Approved":
            connection.rollback()
            return jsonify({
                "error": "Only approved quotations can be converted into orders"
            }), 400

        cursor.execute("""
            SELECT order_id
            FROM orders
            WHERE quotation_id = %s
        """, (quotation_id,))

        existing_order = cursor.fetchone()

        if existing_order:
            connection.rollback()
            return jsonify({
                "error": "Order already exists for this quotation",
                "order_id": existing_order["order_id"]
            }), 400

        cursor.execute("""
            SELECT product_id, quantity, unit_price, subtotal
            FROM quotation_items
            WHERE quotation_id = %s
        """, (quotation_id,))

        items = cursor.fetchall()

        if not items:
            connection.rollback()
            return jsonify({
                "error": "No items found in quotation"
            }), 400

        # Validate every item before creating the order.
        for item in items:

            cursor.execute("""
                SELECT product_name, stock_quantity
                FROM products
                WHERE product_id = %s
                FOR UPDATE
            """, (item["product_id"],))

            product = cursor.fetchone()

            if not product:
                connection.rollback()
                return jsonify({
                    "error": "Product not found",
                    "product_id": item["product_id"]
                }), 404

            if float(product["stock_quantity"]) < float(item["quantity"]):
                connection.rollback()
                return jsonify({
                    "error": "Insufficient stock",
                    "product_name": product["product_name"],
                    "available_stock": float(product["stock_quantity"]),
                    "requested_quantity": float(item["quantity"])
                }), 400

        cursor.execute("""
            INSERT INTO orders (
                customer_id,
                quotation_id,
                total_amount,
                order_status
            )
            VALUES (%s, %s, %s, 'Pending Approval')
        """, (
            quotation["customer_id"],
            quotation_id,
            quotation["total_amount"]
        ))

        order_id = cursor.lastrowid

        for item in items:
            cursor.execute("""
                INSERT INTO order_items (
                    order_id,
                    product_id,
                    quantity,
                    unit_price,
                    subtotal
                )
                VALUES (%s, %s, %s, %s, %s)
            """, (
                order_id,
                item["product_id"],
                item["quantity"],
                item["unit_price"],
                item["subtotal"]
            ))

        cursor.execute("""
            INSERT INTO approvals (
                order_id,
                action_type,
                approval_status
            )
            VALUES (%s, 'Order', 'Pending')
        """, (order_id,))

        connection.commit()

        return jsonify({
            "message": "Order created successfully from approved quotation",
            "quotation_id": quotation_id,
            "order_id": order_id,
            "total_amount": float(quotation["total_amount"]),
            "order_status": "Pending Approval"
        }), 201

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 10. PAYMENT MANAGEMENT
# =========================================================

@api.route("/payments", methods=["GET"])
def get_payments():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                p.payment_id,
                p.order_id,
                c.customer_name,
                p.amount,
                p.payment_method,
                p.payment_status,
                p.payment_date
            FROM payments p
            JOIN orders o
                ON p.order_id = o.order_id
            JOIN customers c
                ON o.customer_id = c.customer_id
            ORDER BY p.payment_id DESC
        """)

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/payments", methods=["POST"])
def create_payment():

    data = get_json_data()

    order_id = data.get("order_id")
    amount = data.get("amount")
    payment_method = data.get("payment_method")

    if not order_id or amount is None or not payment_method:
        return jsonify({
            "error": "Order ID, amount and payment method are required"
        }), 400

    try:
        amount = float(amount)

        if amount <= 0:
            return jsonify({
                "error": "Amount must be greater than zero"
            }), 400

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid payment amount"}), 400

    valid_methods = [
        "Cash",
        "UPI",
        "Card",
        "Bank Transfer"
    ]

    if payment_method not in valid_methods:
        return jsonify({"error": "Invalid payment method"}), 400

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute("""
            SELECT order_id, total_amount, order_status
            FROM orders
            WHERE order_id = %s
            FOR UPDATE
        """, (order_id,))

        order = cursor.fetchone()

        if not order:
            connection.rollback()
            return jsonify({"error": "Order not found"}), 404

        if order["order_status"] not in ["Approved", "Completed"]:
            connection.rollback()
            return jsonify({
                "error": "Payment can only be recorded for approved orders"
            }), 400

        cursor.execute("""
            SELECT COALESCE(SUM(amount), 0) AS paid_amount
            FROM payments
            WHERE order_id = %s
              AND payment_status = 'Paid'
        """, (order_id,))

        payment_data = cursor.fetchone()

        paid_amount = float(payment_data["paid_amount"])
        total_amount = float(order["total_amount"])
        balance = total_amount - paid_amount

        if balance <= 0:
            connection.rollback()
            return jsonify({
                "error": "This order is already fully paid",
                "remaining_balance": 0
            }), 400

        if amount > balance:
            connection.rollback()
            return jsonify({
                "error": "Payment exceeds the remaining balance",
                "remaining_balance": round(balance, 2)
            }), 400

        cursor.execute("""
            INSERT INTO payments (
                order_id,
                amount,
                payment_method,
                payment_status,
                payment_date
            )
            VALUES (%s, %s, %s, 'Paid', NOW())
        """, (order_id, amount, payment_method))

        payment_id = cursor.lastrowid

        connection.commit()

        return jsonify({
            "message": "Payment recorded successfully",
            "payment_id": payment_id,
            "order_id": order_id,
            "amount": amount,
            "payment_method": payment_method,
            "payment_status": "Paid",
            "remaining_balance": round(balance - amount, 2)
        }), 201

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/payments/order/<int:order_id>", methods=["GET"])
def get_order_payments(order_id):

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                payment_id,
                order_id,
                amount,
                payment_method,
                payment_status,
                payment_date
            FROM payments
            WHERE order_id = %s
            ORDER BY payment_id DESC
        """, (order_id,))

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/payments/summary/<int:order_id>", methods=["GET"])
def get_payment_summary(order_id):

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                o.order_id,
                c.customer_name,
                o.total_amount,
                COALESCE(SUM(
                    CASE
                        WHEN p.payment_status = 'Paid'
                        THEN p.amount
                        ELSE 0
                    END
                ), 0) AS paid_amount
            FROM orders o
            JOIN customers c
                ON o.customer_id = c.customer_id
            LEFT JOIN payments p
                ON o.order_id = p.order_id
            WHERE o.order_id = %s
            GROUP BY
                o.order_id,
                c.customer_name,
                o.total_amount
        """, (order_id,))

        summary = cursor.fetchone()

        if not summary:
            return jsonify({"error": "Order not found"}), 404

        total = float(summary["total_amount"])
        paid = float(summary["paid_amount"])
        balance = total - paid

        summary["total_amount"] = total
        summary["paid_amount"] = paid
        summary["remaining_balance"] = round(balance, 2)

        if balance <= 0:
            summary["payment_status"] = "Fully Paid"
        elif paid > 0:
            summary["payment_status"] = "Partially Paid"
        else:
            summary["payment_status"] = "Unpaid"

        return jsonify(summary), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 11. DASHBOARD MANAGEMENT
# =========================================================

@api.route("/dashboard/summary", methods=["GET"])
def dashboard_summary():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT COUNT(*) AS total_products
            FROM products
        """)
        products = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS total_customers
            FROM customers
        """)
        customers = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS total_orders
            FROM orders
        """)
        orders = cursor.fetchone()

        cursor.execute("""
            SELECT COALESCE(SUM(amount), 0) AS total_revenue
            FROM payments
            WHERE payment_status = 'Paid'
        """)
        revenue = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS pending_approvals
            FROM approvals
            WHERE approval_status = 'Pending'
        """)
        approvals = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS low_stock_products
            FROM products
            WHERE stock_quantity <= minimum_stock
        """)
        low_stock_products = cursor.fetchone()

        return jsonify({
            "total_products": products["total_products"],
            "total_customers": customers["total_customers"],
            "total_orders": orders["total_orders"],
            "total_revenue": float(revenue["total_revenue"]),
            "pending_approvals": approvals["pending_approvals"],
            "low_stock_products": low_stock_products["low_stock_products"]
        }), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/dashboard/recent-orders", methods=["GET"])
def dashboard_recent_orders():

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                o.order_id,
                c.customer_name,
                o.total_amount,
                o.order_status,
                o.created_at
            FROM orders o
            JOIN customers c
                ON o.customer_id = c.customer_id
            ORDER BY o.created_at DESC
            LIMIT 5
        """)

        orders = cursor.fetchall()

        for order in orders:
            order["total_amount"] = float(order["total_amount"])

        return jsonify(orders), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/dashboard/low-stock", methods=["GET"])
def dashboard_low_stock():

    connection = get_db_connection()

    if not connection:
        return database_error()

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
            ORDER BY stock_quantity ASC
        """)

        return jsonify(cursor.fetchall()), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 12. AI CUSTOMER ENQUIRY
# =========================================================

@api.route("/ai/enquiry", methods=["POST"])
def ai_customer_enquiry():

    data = get_json_data()

    customer_message = data.get("customer_message")

    if not customer_message or not str(customer_message).strip():
        return jsonify({
            "error": "Customer message is required"
        }), 400

    try:
        result = process_customer_enquiry(customer_message)

        if isinstance(result, dict) and "error" in result:
            return jsonify(result), 400

        return jsonify(result), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500


# =========================================================
# 13. AI AUTOMATIC QUOTATION GENERATION
# =========================================================

@api.route("/ai/quotation", methods=["POST"])
def create_ai_quotation():

    data = get_json_data()

    customer_id = data.get("customer_id")
    customer_message = data.get("customer_message")

    if not customer_id or not customer_message:
        return jsonify({
            "error": "Customer ID and customer message are required"
        }), 400

    try:
        ai_result = process_customer_enquiry(customer_message)

    except Exception as error:
        return jsonify({
            "error": f"AI processing failed: {str(error)}"
        }), 500

    if not isinstance(ai_result, dict):
        return jsonify({"error": "Invalid AI response"}), 500

    if "error" in ai_result:
        return jsonify(ai_result), 400

    products = ai_result.get("products", [])

    if not products:
        return jsonify({"error": "No products identified"}), 400

    quantities = {}

    for item in products:

        if not isinstance(item, dict):
            return jsonify({"error": "Invalid AI product data"}), 400

        if "error" in item:
            return jsonify({
                "error": item["error"],
                "product": item.get("requested_product")
            }), 400

        product_id = item.get("product_id")
        quantity = item.get("quantity")

        if (
            not isinstance(product_id, int)
            or isinstance(product_id, bool)
            or product_id <= 0
            or not valid_quantity(quantity)
        ):
            return jsonify({
                "error": "Invalid product ID or quantity returned by AI"
            }), 400

        quantities[product_id] = (
            quantities.get(product_id, 0) + quantity
        )

    connection = get_db_connection()

    if not connection:
        return database_error()

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        cursor.execute("""
            SELECT customer_id
            FROM customers
            WHERE customer_id = %s
        """, (customer_id,))

        if not cursor.fetchone():
            connection.rollback()
            return jsonify({"error": "Customer not found"}), 404

        total_amount = 0
        quotation_items = []

        for product_id, quantity in quantities.items():

            cursor.execute("""
                SELECT
                    product_id,
                    product_name,
                    selling_price,
                    stock_quantity
                FROM products
                WHERE product_id = %s
                FOR UPDATE
            """, (product_id,))

            product = cursor.fetchone()

            if not product:
                connection.rollback()
                return jsonify({
                    "error": "Product not found",
                    "product_id": product_id
                }), 404

            price = float(product["selling_price"])
            stock = float(product["stock_quantity"])

            if stock < quantity:
                connection.rollback()
                return jsonify({
                    "error": "Insufficient stock",
                    "product_name": product["product_name"],
                    "available_stock": stock,
                    "requested_quantity": quantity
                }), 400

            subtotal = price * quantity
            total_amount += subtotal

            quotation_items.append({
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": price,
                "subtotal": subtotal
            })

        cursor.execute("""
            INSERT INTO quotations (
                customer_id,
                total_amount,
                quotation_status
            )
            VALUES (%s, %s, 'Draft')
        """, (customer_id, total_amount))

        quotation_id = cursor.lastrowid

        for item in quotation_items:
            cursor.execute("""
                INSERT INTO quotation_items (
                    quotation_id,
                    product_id,
                    quantity,
                    unit_price,
                    subtotal
                )
                VALUES (%s, %s, %s, %s, %s)
            """, (
                quotation_id,
                item["product_id"],
                item["quantity"],
                item["unit_price"],
                item["subtotal"]
            ))

        connection.commit()

        return jsonify({
            "message": "AI quotation generated successfully",
            "quotation_id": quotation_id,
            "customer_id": customer_id,
            "total_amount": round(total_amount, 2),
            "quotation_status": "Draft",
            "all_products_available": True,
            "items": quotation_items
        }), 201

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


# =========================================================
# 14. AI RESTOCK RECOMMENDATIONS
# =========================================================

@api.route("/ai/restock-recommendations", methods=["GET"])
def ai_restock_recommendations():

    try:
        result = generate_restock_recommendations()

        if isinstance(result, dict) and "error" in result:
            return jsonify(result), 500

        return jsonify(result), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500


# =========================================================
# 15. AI CUSTOMER REPLY
# =========================================================

@api.route("/ai/customer-reply", methods=["POST"])
def ai_customer_reply():

    data = get_json_data()

    customer_message = data.get("customer_message")

    if not customer_message or not str(customer_message).strip():
        return jsonify({
            "error": "Customer message is required"
        }), 400

    try:
        result = generate_customer_reply(customer_message)

        if isinstance(result, dict) and "error" in result:
            return jsonify(result), 400

        return jsonify(result), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500