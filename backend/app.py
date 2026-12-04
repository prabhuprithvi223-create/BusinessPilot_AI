from flask import Flask, jsonify
from flask_cors import CORS

from database import get_db_connection
from routes import api

app = Flask(__name__)

CORS(app)

# Register API routes
app.register_blueprint(api)


@app.route("/")
def home():

    return jsonify({
        "message": "Welcome to BusinessPilot AI!",
        "status": "Backend Running"
    })


@app.route("/test-db")
def test_database():

    connection = get_db_connection()

    if connection:
        connection.close()

        return jsonify({
            "status": "success",
            "message": "MySQL Database Connected Successfully!"
        })

    return jsonify({
        "status": "error",
        "message": "Database Connection Failed"
    }), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)