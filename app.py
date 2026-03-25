from flask import *
import sqlite3
import pandas as pd
from database import init_db, get_db

app = Flask(__name__)
app.secret_key = "secret123"

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cur = conn.cursor()

        cur.execute("INSERT INTO users(username,password) VALUES(?,?)",(username,password))

        conn.commit()
        conn.close()

        return redirect("/")

    return render_template("register.html")

# ---------------- LOGIN ----------------
@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE username=? AND password=?",(username,password))
        user = cur.fetchone()

        conn.close()

        if user:
            session["user"] = user[1]
            session["user_id"] = user[0]
            return redirect("/dashboard")

        return "Invalid login ❌"

    return render_template("login.html")

# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    return render_template("dashboard.html", user=session["user"])

# ---------------- ADD PRODUCT ----------------
@app.route("/add-product", methods=["GET","POST"])
def add_product():
    if "user" not in session:
        return redirect("/")

    if request.method == "POST":
        name = request.form["name"]
        price = int(request.form["price"])
        qty = int(request.form["qty"])

        conn = get_db()
        cur = conn.cursor()

        cur.execute("""
        INSERT INTO products(user_id,name,price,quantity)
        VALUES(?,?,?,?)
        """,(session["user_id"], name, price, qty))

        conn.commit()
        conn.close()

        return redirect("/products")

    return render_template("add_product.html")

# ---------------- VIEW PRODUCTS ----------------
@app.route("/products")
def products():
    if "user" not in session:
        return redirect("/")

    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT * FROM products WHERE user_id=?",(session["user_id"],))
    data = cur.fetchall()

    conn.close()

    return render_template("products.html", data=data)


@app.route("/purchase/<int:id>", methods=["GET","POST"])
def purchase(id):
    if request.method == "POST":
        qty = int(request.form["qty"])

        conn = get_db()
        cur = conn.cursor()

        # purchase entry
        cur.execute("INSERT INTO purchases(product_id,quantity,date) VALUES(?,?,date('now'))",(id, qty))

        # update stock
        cur.execute("UPDATE products SET quantity = quantity + ? WHERE id=?",(qty, id))

        conn.commit()
        conn.close()

        return redirect("/products")

    return render_template("purchase.html", id=id)


@app.route("/sale/<int:id>", methods=["GET","POST"])
def sale(id):
    if request.method == "POST":
        qty = int(request.form["qty"])

        conn = get_db()
        cur = conn.cursor()

        # check current stock
        cur.execute("SELECT quantity FROM products WHERE id=?",(id,))
        current = cur.fetchone()[0]

        if qty > current:
            return "Not enough stock ❌"

        # sale entry
        cur.execute("INSERT INTO sales(product_id,quantity,date) VALUES(?,?,date('now'))",(id, qty))

        # update stock
        cur.execute("UPDATE products SET quantity = quantity - ? WHERE id=?",(qty, id))

        conn.commit()
        conn.close()

        return redirect("/products")

    return render_template("sale.html", id=id)


@app.route("/today-sales")
def today_sales():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    SELECT products.name, sales.quantity, sales.date
    FROM sales
    JOIN products ON sales.product_id = products.id
    WHERE date = date('now')
    """)

    data = cur.fetchall()
    conn.close()

    return render_template("today_sales.html", data=data)


@app.route("/monthly-sales")
def monthly_sales():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    SELECT products.name, SUM(sales.quantity)
    FROM sales
    JOIN products ON sales.product_id = products.id
    WHERE strftime('%Y-%m', date) = strftime('%Y-%m', 'now')
    GROUP BY products.name
    """)

    data = cur.fetchall()
    conn.close()

    return render_template("monthly.html", data=data)


@app.route("/download-excel")
def download_excel():
    conn = get_db()

    df = pd.read_sql_query("""
    SELECT products.name, sales.quantity, sales.date
    FROM sales
    JOIN products ON sales.product_id = products.id
    """, conn)

    conn.close()

    file = "report.xlsx"
    df.to_excel(file, index=False)

    return send_file(file, as_attachment=True)

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- MAIN ----------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)