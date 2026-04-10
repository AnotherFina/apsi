from flask import Flask, render_template, request, redirect, session
import mysql.connector
from datetime import date
from urllib.parse import quote

app = Flask(__name__)
app.secret_key = "supermarket_secret"

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="supermarket"
)

WA_NUMBER = "6285838999169"

# ================= STATUS (ADMIN ONLY) =================
def update_status(product):
    days_left = (product["expired_date"] - date.today()).days
    hampir_habis = product["stock"] == 1
    hampir_expired = days_left <= 3

    if hampir_habis and hampir_expired:
        status = "Produk hampir habis dan hampir expired"
    elif hampir_habis:
        status = "Produk hampir habis"
    elif hampir_expired:
        status = "Produk hampir expired"
    else:
        status = "Aman"

    cur = db.cursor()
    cur.execute("UPDATE products SET status=%s WHERE id=%s", (status, product["id"]))
    db.commit()
    return status

def wa_link(product):
    if product["status"] == "Aman":
        return None
    msg = f"{product['status']} - {product['name']}"
    return f"https://wa.me/{WA_NUMBER}?text={quote(msg)}"

# ================= LOGIN =================
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        cur = db.cursor(dictionary=True)
        cur.execute(
            "SELECT * FROM users WHERE username=%s AND password=%s",
            (request.form["username"], request.form["password"])
        )
        user = cur.fetchone()

        if user:
            session["user"] = user["username"]
            session["role"] = user["role"]
            return redirect("/admin" if user["role"] == "admin" else "/kasir")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ================= ADMIN =================
@app.route("/admin")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect("/")

    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM products")
    products = cur.fetchall()

    for p in products:
        p["status"] = update_status(p)
        p["wa_link"] = wa_link(p)

    return render_template("admin_dashboard.html", products=products)

@app.route("/add", methods=["GET", "POST"])
def add_product():
    if session.get("role") != "admin":
        return redirect("/")

    if request.method == "POST":
        cur = db.cursor()
        cur.execute(
            "INSERT INTO products (name, price, stock, expired_date, status) VALUES (%s,%s,%s,%s,%s)",
            (request.form["name"], request.form["price"], request.form["stock"],
             request.form["expired"], "Aman")
        )
        db.commit()
        return redirect("/admin")

    return render_template("add_product.html")

# ================= KASIR =================
@app.route("/kasir")
def kasir_dashboard():
    if session.get("role") != "kasir":
        return redirect("/")

    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id, name, price, stock FROM products")
    products = cur.fetchall()

    return render_template("kasir_dashboard.html", products=products)

@app.route("/buy/<int:id>", methods=["POST"])
def buy(id):
    if session.get("role") != "kasir":
        return redirect("/")

    qty = int(request.form["qty"])
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM products WHERE id=%s", (id,))
    p = cur.fetchone()

    if qty > p["stock"]:
        return "Stok tidak cukup"

    total = p["price"] * qty

    cur.execute("UPDATE products SET stock=%s WHERE id=%s", (p["stock"] - qty, id))
    cur.execute(
        "INSERT INTO transactions (product_id, qty, total_price) VALUES (%s,%s,%s)",
        (id, qty, total)
    )
    db.commit()

    return redirect(f"/struk/{id}/{qty}")

# ================= STRUK =================
@app.route("/struk/<int:id>/<int:qty>")
def struk(id, qty):
    if session.get("role") != "kasir":
        return redirect("/")

    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM products WHERE id=%s", (id,))
    p = cur.fetchone()

    total = p["price"] * qty
    return render_template("struk.html", product=p, qty=qty, total=total)

# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)
