from ai_assistant import (
    process_customer_enquiry,
    generate_restock_recommendations,
    generate_customer_reply
)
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
# 9. Get all customers
@api.route("/customers", methods=["GET"])
def get_customers():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT * FROM customers
        ORDER BY customer_id DESC
    """)

    customers = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(customers)
# 10. Add customer
@api.route("/customers", methods=["POST"])
def add_customer():

    data = request.get_json(silent=True) or {}

    customer_name = data.get("customer_name")
    phone = data.get("phone")
    email = data.get("email")
    address = data.get("address")

    if not customer_name or not str(customer_name).strip():
        return jsonify({"error": "Customer name is required"}), 400

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO customers
            (customer_name, phone, email, address)
            VALUES (%s, %s, %s, %s)
        """, (customer_name, phone, email, address))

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
        # 11. Search customers
@api.route("/customers/search", methods=["GET"])
def search_customers():

    name = request.args.get("name", "")

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM customers
        WHERE customer_name LIKE %s
    """, ("%" + name + "%",))

    customers = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(customers)
# 12. Update customer
@api.route("/customers/<int:customer_id>", methods=["PUT"])
def update_customer(customer_id):

    data = request.get_json(silent=True) or {}

    customer_name = data.get("customer_name")
    phone = data.get("phone")
    email = data.get("email")
    address = data.get("address")

    if not customer_name or not str(customer_name).strip():
        return jsonify({"error": "Customer name is required"}), 400

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE customers
            SET customer_name = %s,
                phone = %s,
                email = %s,
                address = %s
            WHERE customer_id = %s
        """, (
            customer_name,
            phone,
            email,
            address,
            customer_id
        ))

        if cursor.rowcount == 0:
            connection.rollback()
            return jsonify({"error": "Customer not found or no changes made"}), 404

        connection.commit()

        return jsonify({
            "message": "Customer updated successfully"
        })

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()
        # ==============================
# ORDER MANAGEMENT APIs
# ==============================

# GET ALL ORDERS
@api.route("/orders", methods=["GET"])
def get_orders():

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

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

    orders = cursor.fetchall()

    cursor.close()
    connection.close()

    return jsonify(orders)


# CREATE NEW ORDER
@api.route("/orders", methods=["POST"])
def create_order():

    data = request.get_json()

    customer_id = data.get("customer_id")
    items = data.get("items", [])

    if not customer_id or not items:
        return jsonify({
            "error": "Customer ID and order items are required"
        }), 400

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        # Check customer
        cursor.execute(
            "SELECT customer_id FROM customers WHERE customer_id = %s",
            (customer_id,)
        )

        if not cursor.fetchone():
            connection.rollback()
            return jsonify({"error": "Customer not found"}), 404

        total_amount = 0
        order_items = []

        # Check products and calculate total
        for item in items:

            product_id = item.get("product_id")
            quantity = item.get("quantity")

            if not product_id or not isinstance(quantity, int) or quantity <= 0:
                connection.rollback()
                return jsonify({
                    "error": "Valid product ID and positive quantity are required"
                }), 400

            cursor.execute("""
                SELECT product_id, product_name, selling_price, stock_quantity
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

            if product["stock_quantity"] < quantity:
                connection.rollback()
                return jsonify({
                    "error": f"Insufficient stock for {product['product_name']}"
                }), 400

            price = product["selling_price"]
            subtotal = price * quantity
            total_amount += subtotal

            order_items.append({
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": price,
                "subtotal": subtotal
            })

        # Create order
        cursor.execute("""
            INSERT INTO orders
            (customer_id, total_amount, order_status)
            VALUES (%s, %s, 'Pending Approval')
        """, (customer_id, total_amount))

        order_id = cursor.lastrowid

        # Insert order items
        for item in order_items:

            cursor.execute("""
                INSERT INTO order_items
                (order_id, product_id, quantity, unit_price, subtotal)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                order_id,
                item["product_id"],
                item["quantity"],
                item["unit_price"],
                item["subtotal"]
            ))

        # Send order for owner approval
        cursor.execute("""
            INSERT INTO approvals
            (order_id, action_type, approval_status)
            VALUES (%s, 'Order', 'Pending')
        """, (order_id,))

        connection.commit()

        return jsonify({
            "message": "Order created successfully. Waiting for owner approval.",
            "order_id": order_id,
            "total_amount": float(total_amount),
            "order_status": "Pending Approval"
        }), 201

    except Exception as error:

        connection.rollback()

        return jsonify({
            "error": str(error)
        }), 500

    finally:
        cursor.close()
        connection.close()


# GET ORDER DETAILS
@api.route("/orders/<int:order_id>", methods=["GET"])
def get_order_details(order_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM orders
        WHERE order_id = %s
    """, (order_id,))

    order = cursor.fetchone()

    if not order:
        cursor.close()
        connection.close()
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

    cursor.close()
    connection.close()

    return jsonify(order)
# =====================================
# ORDER APPROVAL APIs
# =====================================

# GET ALL PENDING APPROVALS

@api.route("/approvals/pending", methods=["GET"])
def get_pending_approvals():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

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

        approvals = cursor.fetchall()

        return jsonify(approvals), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()
        # =====================================
# APPROVE OR REJECT ORDER API
# =====================================

@api.route("/approvals/<int:approval_id>/decision", methods=["POST"])
def decide_order_approval(approval_id):

    data = request.get_json(silent=True) or {}
    decision = data.get("decision")

    if decision not in ["Approved", "Rejected"]:
        return jsonify({
            "error": "Decision must be Approved or Rejected"
        }), 400

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        # Check approval
        cursor.execute("""
            SELECT approval_id, order_id, approval_status
            FROM approvals
            WHERE approval_id = %s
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

        # Check order
        cursor.execute("""
            SELECT order_id, order_status
            FROM orders
            WHERE order_id = %s
            FOR UPDATE
        """, (order_id,))

        order = cursor.fetchone()

        if not order or order["order_status"] != "Pending Approval":
            connection.rollback()
            return jsonify({"error": "Order is not pending approval"}), 400

        # If approved, deduct stock
        if decision == "Approved":

            cursor.execute("""
                SELECT product_id, quantity
                FROM order_items
                WHERE order_id = %s
            """, (order_id,))

            items = cursor.fetchall()

            for item in items:

                cursor.execute("""
                    SELECT product_name, stock_quantity
                    FROM products
                    WHERE product_id = %s
                    FOR UPDATE
                """, (item["product_id"],))

                product = cursor.fetchone()

                if not product or product["stock_quantity"] < item["quantity"]:
                    connection.rollback()
                    return jsonify({
                        "error": f"Insufficient stock for product ID {item['product_id']}"
                    }), 400

                previous_quantity = product["stock_quantity"]
                new_quantity = previous_quantity - item["quantity"]

                cursor.execute("""
                    UPDATE products
                    SET stock_quantity = %s
                    WHERE product_id = %s
                """, (new_quantity, item["product_id"]))

                cursor.execute("""
                    INSERT INTO stock_history
                    (product_id, previous_quantity, changed_quantity,
                     new_quantity, change_reason)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    item["product_id"],
                    previous_quantity,
                    -item["quantity"],
                    new_quantity,
                    f"Order #{order_id} approved"
                ))

        # Update approval status
        cursor.execute("""
            UPDATE approvals
            SET approval_status = %s
            WHERE approval_id = %s
        """, (decision, approval_id))

        # Update order status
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
        # =====================================
# QUOTATION MANAGEMENT APIs
# =====================================

# GET ALL QUOTATIONS

@api.route("/quotations", methods=["GET"])
def get_quotations():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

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

        quotations = cursor.fetchall()

        return jsonify(quotations), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()
        # =====================================
# CREATE NEW QUOTATION API
# =====================================

@api.route("/quotations", methods=["POST"])
def create_quotation():

    data = request.get_json(silent=True) or {}

    customer_id = data.get("customer_id")
    items = data.get("items", [])

    if not customer_id or not items:
        return jsonify({
            "error": "Customer ID and quotation items are required"
        }), 400

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        # Check customer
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

        # Validate products and calculate amount
        for item in items:

            product_id = item.get("product_id")
            quantity = item.get("quantity")

            if not product_id or not isinstance(quantity, int) or quantity <= 0:
                connection.rollback()
                return jsonify({
                    "error": "Valid product ID and positive quantity are required"
                }), 400

            cursor.execute("""
                SELECT product_id, product_name, selling_price
                FROM products
                WHERE product_id = %s
            """, (product_id,))

            product = cursor.fetchone()

            if not product:
                connection.rollback()
                return jsonify({
                    "error": f"Product ID {product_id} not found"
                }), 404

            price = product["selling_price"]
            subtotal = price * quantity
            total_amount += subtotal

            quotation_items.append({
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": price,
                "subtotal": subtotal
            })

        # Create quotation
        cursor.execute("""
            INSERT INTO quotations
            (customer_id, total_amount, quotation_status)
            VALUES (%s, %s, 'Draft')
        """, (customer_id, total_amount))

        quotation_id = cursor.lastrowid

        # Insert quotation items
        for item in quotation_items:

            cursor.execute("""
                INSERT INTO quotation_items
                (quotation_id, product_id, quantity, unit_price, subtotal)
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
            "total_amount": float(total_amount),
            "quotation_status": "Draft"
        }), 201

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()
        # =====================================
# GET QUOTATION DETAILS API
# =====================================

@api.route("/quotations/<int:quotation_id>", methods=["GET"])
def get_quotation_details(quotation_id):

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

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
        # =====================================
# SUBMIT QUOTATION FOR APPROVAL
# =====================================

@api.route("/quotations/<int:quotation_id>/submit", methods=["POST"])
def submit_quotation(quotation_id):

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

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
            INSERT INTO approvals
            (quotation_id, action_type, approval_status)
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
        # =====================================
# GET PENDING QUOTATIONS FOR APPROVAL
# =====================================

@api.route("/approvals/quotations/pending", methods=["GET"])
def get_pending_quotations():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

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

        quotations = cursor.fetchall()

        return jsonify(quotations), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()
        # =====================================
# APPROVE OR REJECT QUOTATION API
# =====================================

@api.route("/approvals/quotations/<int:approval_id>/decision", methods=["POST"])
def decide_quotation_approval(approval_id):

    data = request.get_json(silent=True) or {}
    decision = data.get("decision")

    if decision not in ["Approved", "Rejected"]:
        return jsonify({
            "error": "Decision must be Approved or Rejected"
        }), 400

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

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
            return jsonify({"error": "Quotation approval not found"}), 404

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

        if not quotation or quotation["quotation_status"] != "Pending Approval":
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
        # =====================================
# PAYMENT MANAGEMENT APIs
# =====================================

# GET ALL PAYMENTS

@api.route("/payments", methods=["GET"])
def get_payments():

    connection = get_db_connection()

    if not connection:
        return jsonify({
            "error": "Database connection failed"
        }), 500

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

        payments = cursor.fetchall()

        return jsonify(payments), 200

    except Exception as error:

        return jsonify({
            "error": str(error)
        }), 500

    finally:
        cursor.close()
        connection.close()
        # =====================================
# RECORD CUSTOMER PAYMENT API
# =====================================

@api.route("/payments", methods=["POST"])
def create_payment():

    data = request.get_json(silent=True) or {}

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
            return jsonify({"error": "Amount must be greater than zero"}), 400

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid payment amount"}), 400

    valid_methods = ["Cash", "UPI", "Card", "Bank Transfer"]

    if payment_method not in valid_methods:
        return jsonify({
            "error": "Invalid payment method"
        }), 400

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    try:
        connection.start_transaction()

        # Check order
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

        # Calculate previous payments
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

        if amount > balance:
            connection.rollback()
            return jsonify({
                "error": "Payment exceeds the remaining balance",
                "remaining_balance": round(balance, 2)
            }), 400

        # Insert payment
        cursor.execute("""
            INSERT INTO payments
            (order_id, amount, payment_method, payment_status, payment_date)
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
        # =====================================
# GET PAYMENT HISTORY BY ORDER ID
# =====================================

@api.route("/payments/order/<int:order_id>", methods=["GET"])
def get_order_payments(order_id):

    connection = get_db_connection()

    if not connection:
        return jsonify({
            "error": "Database connection failed"
        }), 500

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

        payments = cursor.fetchall()

        return jsonify(payments), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()
        # =====================================
# PAYMENT SUMMARY API
# =====================================

@api.route("/payments/summary/<int:order_id>", methods=["GET"])
def get_payment_summary(order_id):

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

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
            GROUP BY o.order_id, c.customer_name, o.total_amount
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
# =====================================
# DASHBOARD SUMMARY API
# =====================================

@api.route("/dashboard/summary", methods=["GET"])
def dashboard_summary():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    try:
        # Total Products
        cursor.execute("SELECT COUNT(*) AS total_products FROM products")
        products = cursor.fetchone()

        # Total Customers
        cursor.execute("SELECT COUNT(*) AS total_customers FROM customers")
        customers = cursor.fetchone()

        # Total Orders
        cursor.execute("SELECT COUNT(*) AS total_orders FROM orders")
        orders = cursor.fetchone()

        # Total Revenue from successful payments
        cursor.execute("""
            SELECT COALESCE(SUM(amount), 0) AS total_revenue
            FROM payments
            WHERE payment_status = 'Paid'
        """)
        revenue = cursor.fetchone()

        # Pending Approvals
        cursor.execute("""
            SELECT COUNT(*) AS pending_approvals
            FROM approvals
            WHERE approval_status = 'Pending'
        """)
        approvals = cursor.fetchone()

        # Low Stock Products
        cursor.execute("""
            SELECT COUNT(*) AS low_stock_products
            FROM products
            WHERE stock_quantity <= minimum_stock
        """)
        low_stock = cursor.fetchone()

        return jsonify({
            "total_products": products["total_products"],
            "total_customers": customers["total_customers"],
            "total_orders": orders["total_orders"],
            "total_revenue": float(revenue["total_revenue"]),
            "pending_approvals": approvals["pending_approvals"],
            "low_stock_products": low_stock["low_stock_products"]
        }), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()
# =====================================
# DASHBOARD RECENT ORDERS API
# =====================================

@api.route("/dashboard/recent-orders", methods=["GET"])
def dashboard_recent_orders():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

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
# =====================================
# DASHBOARD LOW STOCK PRODUCTS API
# =====================================

@api.route("/dashboard/low-stock", methods=["GET"])
def dashboard_low_stock():

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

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

        products = cursor.fetchall()

        return jsonify(products), 200

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()
# =====================================
# ADD NEW PRODUCT API
# =====================================

@api.route("/products", methods=["POST"])
def add_product():

    data = request.get_json()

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
        if field not in data:
            return jsonify({"error": f"{field} is required"}), 400

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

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
            data["product_name"],
            data.get("brand"),
            data["category_id"],
            data.get("sku"),
            data.get("description"),
            data["unit"],
            data["purchase_price"],
            data["selling_price"],
            data["stock_quantity"],
            data["minimum_stock"],
            data.get("gst_percentage", 18)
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
# =====================================
# UPDATE PRODUCT API
# =====================================

@api.route("/products/<int:product_id>", methods=["PUT"])
def update_product(product_id):

    data = request.get_json()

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

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT product_id FROM products WHERE product_id = %s",
            (product_id,)
        )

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
# =====================================
# DELETE PRODUCT API
# =====================================

@api.route("/products/<int:product_id>", methods=["DELETE"])
def delete_product(product_id):

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT product_id, product_name FROM products WHERE product_id = %s",
            (product_id,)
        )

        product = cursor.fetchone()

        if not product:
            return jsonify({"error": "Product not found"}), 404

        cursor.execute(
            "DELETE FROM products WHERE product_id = %s",
            (product_id,)
        )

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
            "message": "Product could not be deleted. It may be linked to existing orders or quotations."
        }), 400

    finally:
        cursor.close()
        connection.close()
        # ==============================
# ENQUIRY MANAGEMENT APIs
# ==============================

@api.route("/enquiries", methods=["POST"])
def create_enquiry():

    data = request.get_json(silent=True) or {}

    customer_message = data.get("customer_message")
    customer_id = data.get("customer_id")

    if not customer_message:
        return jsonify({"error": "Customer message is required"}), 400

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO enquiries (customer_id, customer_message)
            VALUES (%s, %s)
        """, (customer_id, customer_message))

        connection.commit()

        enquiry_id = cursor.lastrowid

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
        return jsonify({"error": "Database connection failed"}), 500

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

        enquiries = cursor.fetchall()

        return jsonify(enquiries)

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/enquiries/<int:enquiry_id>", methods=["GET"])
def get_enquiry(enquiry_id):

    connection = get_db_connection()

    if not connection:
        return jsonify({"error": "Database connection failed"}), 500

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

        return jsonify(enquiry)

    except Exception as error:
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()


@api.route("/enquiries/<int:enquiry_id>/status", methods=["PUT"])
def update_enquiry_status(enquiry_id):

    data = request.get_json(silent=True) or {}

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
        return jsonify({"error": "Database connection failed"}), 500

    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE enquiries
            SET enquiry_status = %s
            WHERE enquiry_id = %s
        """, (status, enquiry_id))

        if cursor.rowcount == 0:
            cursor.execute("""
                SELECT enquiry_id
                FROM enquiries
                WHERE enquiry_id = %s
            """, (enquiry_id,))

            if not cursor.fetchone():
                return jsonify({"error": "Enquiry not found"}), 404

        connection.commit()

        return jsonify({
            "message": "Enquiry status updated successfully",
            "enquiry_id": enquiry_id,
            "enquiry_status": status
        })

    except Exception as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 500

    finally:
        cursor.close()
        connection.close()
       # =====================================
# AI CUSTOMER ENQUIRY API
# =====================================

@api.route("/ai/enquiry", methods=["POST"])
def ai_customer_enquiry():

    data = request.get_json(silent=True) or {}

    customer_message = data.get("customer_message")

    if not customer_message:
        return jsonify({
            "error": "Customer message is required"
        }), 400

    result = process_customer_enquiry(customer_message)

    return jsonify(result), 200 
# =====================================
# AI AUTOMATIC QUOTATION GENERATION
# =====================================

@api.route("/ai/quotation", methods=["POST"])
def create_ai_quotation():

    data = request.get_json(silent=True) or {}

    customer_id = data.get("customer_id")
    customer_message = data.get("customer_message")

    if not customer_id or not customer_message:
        return jsonify({
            "error": "Customer ID and customer message are required"
        }), 400

    # Process customer message using Gemini AI
    ai_result = process_customer_enquiry(customer_message)

    if "error" in ai_result:
        return jsonify(ai_result), 400

    products = ai_result.get("products", [])

    if not products:
        return jsonify({
            "error": "No products identified"
        }), 400

    # Check product availability
    for item in products:

        if "error" in item:
            return jsonify({
                "error": item["error"],
                "product": item.get("requested_product")
            }), 400

        if not item.get("stock_available"):
            return jsonify({
                "error": "Insufficient stock",
                "product": item["product_name"],
                "available_stock": item["available_stock"],
                "requested_quantity": item["quantity"]
            }), 400

    connection = get_db_connection()

    if not connection:
        return jsonify({
            "error": "Database connection failed"
        }), 500

    cursor = connection.cursor(dictionary=True)

    try:

        connection.start_transaction()

        # Check customer
        cursor.execute("""
            SELECT customer_id
            FROM customers
            WHERE customer_id = %s
        """, (customer_id,))

        if not cursor.fetchone():
            connection.rollback()
            return jsonify({
                "error": "Customer not found"
            }), 404

        total_amount = 0
        quotation_items = []

        # Verify products and calculate prices again
        for item in products:

            product_id = item["product_id"]
            quantity = item["quantity"]

            if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
                connection.rollback()
                return jsonify({
                    "error": "Invalid product quantity"
                }), 400

            cursor.execute("""
                SELECT product_id, product_name, selling_price, stock_quantity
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

        # Save quotation
        cursor.execute("""
            INSERT INTO quotations
            (customer_id, total_amount, quotation_status)
            VALUES (%s, %s, 'Draft')
        """, (customer_id, total_amount))

        quotation_id = cursor.lastrowid

        # Save quotation items
        for item in quotation_items:

            cursor.execute("""
                INSERT INTO quotation_items
                (quotation_id, product_id, quantity, unit_price, subtotal)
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
            "items": quotation_items
        }), 201

    except Exception as error:

        connection.rollback()

        return jsonify({
            "error": str(error)
        }), 500

    finally:

        cursor.close()
        connection.close()
        # CREATE ORDER FROM APPROVED QUOTATION

@api.route("/quotations/<int:quotation_id>/create-order", methods=["POST"])
def create_order_from_quotation(quotation_id):

    connection = get_db_connection()

    if not connection:
        return jsonify({
            "error": "Database connection failed"
        }), 500

    cursor = connection.cursor(dictionary=True)

    try:

        connection.start_transaction()

        # Step 1: Check quotation
        cursor.execute("""
            SELECT *
            FROM quotations
            WHERE quotation_id = %s
            FOR UPDATE
        """, (quotation_id,))

        quotation = cursor.fetchone()

        if not quotation:
            connection.rollback()
            return jsonify({
                "error": "Quotation not found"
            }), 404

        # Step 2: Check quotation approval
        if quotation["quotation_status"] != "Approved":
            connection.rollback()
            return jsonify({
                "error": "Only approved quotations can be converted into orders"
            }), 400

        # Step 3: Prevent duplicate order creation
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

        # Step 4: Get quotation items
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

        # Step 5: Verify available stock
        for item in items:

            cursor.execute("""
                SELECT product_id, product_name, stock_quantity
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

            if product["stock_quantity"] < item["quantity"]:
                connection.rollback()
                return jsonify({
                    "error": "Insufficient stock",
                    "product_name": product["product_name"],
                    "available_stock": float(product["stock_quantity"]),
                    "requested_quantity": float(item["quantity"])
                }), 400

        # Step 6: Create order
        cursor.execute("""
            INSERT INTO orders
            (customer_id, quotation_id, total_amount, order_status)
            VALUES (%s, %s, %s, 'Pending Approval')
        """, (
            quotation["customer_id"],
            quotation_id,
            quotation["total_amount"]
        ))

        order_id = cursor.lastrowid

        # Step 7: Insert order items
        for item in items:

            cursor.execute("""
                INSERT INTO order_items
                (order_id, product_id, quantity, unit_price, subtotal)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                order_id,
                item["product_id"],
                item["quantity"],
                item["unit_price"],
                item["subtotal"]
            ))

        # Step 8: Send order for owner approval
        cursor.execute("""
            INSERT INTO approvals
            (order_id, action_type, approval_status)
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

        return jsonify({
            "error": str(error)
        }), 500

    finally:

        cursor.close()
        connection.close()
        # =====================================
# AI RESTOCKING RECOMMENDATIONS
# =====================================

@api.route("/ai/restock-recommendations", methods=["GET"])
def ai_restock_recommendations():

    result = generate_restock_recommendations()

    if "error" in result:
        return jsonify(result), 500

    return jsonify(result), 200
# =====================================
# AI CUSTOMER REPLY API
# =====================================

@api.route("/ai/customer-reply", methods=["POST"])
def ai_customer_reply():

    data = request.get_json(silent=True) or {}

    customer_message = data.get("customer_message")

    if not customer_message:
        return jsonify({
            "error": "Customer message is required"
        }), 400

    result = generate_customer_reply(customer_message)

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result), 200


   