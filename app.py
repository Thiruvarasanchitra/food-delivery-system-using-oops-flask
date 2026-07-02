from flask import Flask, render_template, request, redirect, session
import mysql.connector
from models import Food, Cart

app = Flask(__name__)
app.secret_key = "secret123"

# ✅ DB CONNECTION
def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="root",   # change if needed
        database="food_app"
    )


# Ensure required tables exist
def ensure_tables():
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255),
                email VARCHAR(255) UNIQUE,
                password VARCHAR(255)
            ) ENGINE=InnoDB
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS food (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255),
                price DECIMAL(10,2)
            ) ENGINE=InnoDB
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                total DECIMAL(10,2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS order_items (
                id INT AUTO_INCREMENT PRIMARY KEY,
                order_id INT,
                food_id INT,
                food_name VARCHAR(255),
                food_price DECIMAL(10,2),
                quantity INT,
                total DECIMAL(10,2)
            ) ENGINE=InnoDB
            """
        )

        conn.commit()
    except mysql.connector.Error:
        # If DB is not available, just skip — errors will surface when endpoints are used
        pass
    finally:
        try:
            cursor.close()
            conn.close()
        except Exception:
            pass

# ✅ CART OBJECT
cart = Cart()


# =========================
# 🔐 LOGIN
# =========================
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        conn = get_connection()
        cursor = conn.cursor()

        email = request.form['email']
        password = request.form['password']

        cursor.execute(
            "SELECT * FROM users WHERE email=%s AND password=%s",
            (email, password)
        )
        user = cursor.fetchone()

        if user:
            session['user_id'] = user[0]
            return redirect("/dashboard")

        return render_template("login.html", error="Invalid email or password")

    if 'user_id' in session:
        return redirect("/dashboard")

    return render_template("login.html")


# =========================
# 📝 REGISTER
# =========================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        conn = get_connection()
        cursor = conn.cursor()

        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        cursor.execute("SELECT id FROM users WHERE email=%s", (email,))
        existing_user = cursor.fetchone()
        if existing_user:
            return render_template("register.html", error="Email is already registered")

        cursor.execute(
            "INSERT INTO users(name,email,password) VALUES(%s,%s,%s)",
            (name, email, password)
        )
        conn.commit()

        return redirect("/")

    if 'user_id' in session:
        return redirect("/dashboard")

    return render_template("register.html")


# =========================
# 🏠 DASHBOARD
# =========================
@app.route("/dashboard")
def dashboard():
    if 'user_id' not in session:
        return redirect("/")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM food")
    foods = cursor.fetchall()

    return render_template("dashboard.html", foods=foods)


# =========================
# ➕ ADD TO CART
# =========================
@app.route("/add/<int:id>")
def add_to_cart(id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM food WHERE id=%s", (id,))
    item = cursor.fetchone()

    if item:
        food_item = Food(item[0], item[1], item[2], quantity=1)
        cart.add_item(food_item)

    return redirect("/cart")


# =========================
# 🛒 VIEW CART
# =========================
@app.route("/cart")
def view_cart():
    total = cart.total_price()
    return render_template("cart.html", items=cart.items, total=total)


# =========================
# 📦 PLACE ORDER
# =========================
@app.route("/order")
def place_order():
    if 'user_id' not in session:
        return redirect("/")

    conn = get_connection()
    cursor = conn.cursor()

    user_id = session['user_id']
    total = cart.total_price()

    # 👉 orders table insert
    cursor.execute(
        "INSERT INTO orders(user_id, total) VALUES(%s,%s)",
        (user_id, total)
    )
    conn.commit()

    order_id = cursor.lastrowid  # 🔥 important

    # 👉 insert each cart item into order_items
    for item in cart.items:
        cursor.execute(
            """
            INSERT INTO order_items(order_id, food_id, food_name, food_price, quantity, total)
            VALUES (%s,%s,%s,%s,%s,%s)
            """,
            (
                order_id,
                item.id,
                item.name,
                item.price,
                item.quantity,
                item.price * item.quantity
            )
        )

    conn.commit()

    cart.clear()

    return "<h2>✅ Order Placed Successfully!</h2><a href='/dashboard'>Go Back</a>"


# =========================
# 🚪 LOGOUT
# =========================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# =========================
# ▶ RUN APP
# =========================
if __name__ == "__main__":
    # create tables if missing to avoid ProgrammingError: table doesn't exist
    ensure_tables()
    app.run(debug=True)