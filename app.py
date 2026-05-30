import json
import logging
import os
import hashlib
import smtplib
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
import uuid
from email.message import EmailMessage
from functools import wraps
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import (
    Flask,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = Path(__file__).resolve().parent
PAYU_TEST_KEY = "j3BsDK"
PAYU_TEST_SALT = "KZB1J1LfKcK8GULQ2ZieGqeGFb9ZtPDt"
PAYU_OLD_TEST_SALT = "eCwWELxi"


def load_env_file(path=BASE_DIR / ".env"):
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_env_file()

PRODUCTS = [
    {
        "slug": "iphone-15-phone",
        "name": "iphone 15 5G Smartphone",
        "brand": "NovaTech",
        "category": "Mobiles",
        "description": "A bright 6.6 inch AMOLED phone with 128 GB storage, fast charging, and a crisp triple camera.",
        "price": 17999,
        "mrp": 24999,
        "rating": 4.5,
        "reviews": 18342,
        "stock": 32,
        "badge": "Big Saving",
        "image": "phone.png",
    },
    {
        "slug": "aero-book-pro",
        "name": "AeroBook Pro Laptop",
        "brand": "ByteWorks",
        "category": "Electronics",
        "description": "A slim work laptop with a 14 inch display, 16 GB memory, SSD storage, and all-day battery life.",
        "price": 58990,
        "mrp": 72990,
        "rating": 4.4,
        "reviews": 5341,
        "stock": 15,
        "badge": "Exchange Offer",
        "image": "laptop.png",
    },
    {
        "slug": "sony-max-headphones",
        "name": "Sony Max Wireless Headphones",
        "brand": "Sony",
        "category": "Audio",
        "description": "Over-ear wireless headphones with soft cushions, clean sound, and long battery life.",
        "price": 2499,
        "mrp": 4999,
        "rating": 4.3,
        "reviews": 20109,
        "stock": 80,
        "badge": "Best Seller",
        "image": "headphones.png",
    },
    {
        "slug": "fitloop-smart-watch",
        "name": "FitLoop Smart Watch",
        "brand": "Wristly",
        "category": "Wearables",
        "description": "A fitness watch with heart-rate tracking, sleep insights, sport modes, and a bright color display.",
        "price": 3299,
        "mrp": 6999,
        "rating": 4.2,
        "reviews": 9975,
        "stock": 44,
        "badge": "Today Only",
        "image": "watch.png",
    },
    {
        "slug": "stride-runner-shoes",
        "name": "Stride Runner Sports Shoes",
        "brand": "UrbanKicks",
        "category": "Fashion",
        "description": "Lightweight running shoes with a breathable knit upper and cushioned sole for daily training.",
        "price": 1899,
        "mrp": 3499,
        "rating": 4.1,
        "reviews": 12611,
        "stock": 60,
        "badge": "Hot Deal",
        "image": "shoes.png",
    },
    {
        "slug": "trailmate-backpack",
        "name": "TrailMate Laptop Backpack",
        "brand": "PackHouse",
        "category": "Fashion",
        "description": "A 28 L backpack with laptop padding, bottle pockets, and a weather-resistant shell.",
        "price": 1499,
        "mrp": 2699,
        "rating": 4.3,
        "reviews": 6342,
        "stock": 51,
        "badge": "Top Rated",
        "image": "realbag.png",
    },
    {
        "slug": "echo-cube-speaker",
        "name": "Echo Cube Portable Speaker",
        "brand": "SoundMint",
        "category": "Audio",
        "description": "A compact wireless speaker with deep sound, splash resistance, and quick pairing.",
        "price": 2199,
        "mrp": 3999,
        "rating": 4.0,
        "reviews": 4725,
        "stock": 39,
        "badge": "New Arrival",
        "image": "speaker.png",
    },
    {
        "slug": "chefmate-mixer",
        "name": "ChefMate Mixer Grinder",
        "brand": "HomeEase",
        "category": "Home",
        "description": "A 750 W mixer grinder with three jars, strong blades, and an easy-clean body.",
        "price": 3699,
        "mrp": 5599,
        "rating": 4.1,
        "reviews": 3210,
        "stock": 27,
        "badge": "Kitchen Pick",
        "image": "mixer.png",
    },
    {
        "slug": "pixelshot-camera",
        "name": "PixelShot Mirrorless Camera",
        "brand": "Lensora",
        "category": "Electronics",
        "description": "A travel-friendly mirrorless camera with a 24 MP sensor, flip screen, and fast autofocus.",
        "price": 44990,
        "mrp": 56990,
        "rating": 4.6,
        "reviews": 1187,
        "stock": 12,
        "badge": "Creator Choice",
        "image": "camera.png",
    },
    {
        "slug": "tab-lite-10",
        "name": "Tab Lite 10 Tablet",
        "brand": "NovaTech",
        "category": "Mobiles",
        "description": "A 10 inch entertainment tablet with stereo speakers, 64 GB storage, and a slim metal body.",
        "price": 12999,
        "mrp": 16999,
        "rating": 4.2,
        "reviews": 2864,
        "stock": 24,
        "badge": "Family Pick",
        "image": "tablet.png",
    },
]


def create_app(test_config=None):
    app = Flask(__name__)
    mail_configured = all(
        os.environ.get(name)
        for name in ("MAIL_SERVER", "MAIL_USERNAME", "MAIL_PASSWORD")
    )
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-change-for-production"),
        DATABASE=Path(os.environ.get("SHOP_DATABASE", BASE_DIR / "shop.db")),
        LOG_FILE=Path(os.environ.get("SHOP_LOG_FILE", BASE_DIR / "logs" / "shop.log")),
        PAYU_KEY=os.environ.get("PAYU_KEY", PAYU_TEST_KEY),
        PAYU_SALT=os.environ.get("PAYU_SALT", PAYU_TEST_SALT),
        PAYU_PAYMENT_URL=os.environ.get("PAYU_PAYMENT_URL", "https://test.payu.in/_payment"),
        PAYU_VERIFY_URL=os.environ.get(
            "PAYU_VERIFY_URL",
            "https://test.payu.in/merchant/postservice.php?form=2",
        ),
        PAYU_DEMO_PHONE=os.environ.get("PAYU_DEMO_PHONE", "9999999999"),
        MAIL_ENABLED=parse_bool(
            os.environ.get("MAIL_ENABLED", "true" if mail_configured else "false")
        ),
        MAIL_SERVER=os.environ.get("MAIL_SERVER", ""),
        MAIL_PORT=int(os.environ.get("MAIL_PORT", "587")),
        MAIL_USERNAME=os.environ.get("MAIL_USERNAME", ""),
        MAIL_PASSWORD=os.environ.get("MAIL_PASSWORD", ""),
        MAIL_FROM=os.environ.get("MAIL_FROM", os.environ.get("MAIL_USERNAME", "")),
        MAIL_USE_TLS=parse_bool(os.environ.get("MAIL_USE_TLS", "true")),
        MAIL_USE_SSL=parse_bool(os.environ.get("MAIL_USE_SSL", "false")),
        MAIL_TIMEOUT=int(os.environ.get("MAIL_TIMEOUT", "10")),
    )

    if test_config:
        app.config.update(test_config)

    configure_logging(app)
    app.teardown_appcontext(close_db)
    app.logger.info("ShopKart app started")

    @app.template_filter("currency")
    def currency(value):
        return f"Rs. {float(value):,.0f}"

    @app.context_processor                  
    def inject_globals():
        return {
            "current_user": get_current_user(),
            "cart_count": get_cart_count(),
            "categories": get_categories(),
        }

    @app.route("/")
    def index():
        q = request.args.get("q", "").strip()
        category = request.args.get("category", "").strip()
        sort = request.args.get("sort", "popular")

        clauses = []
        params = []
        if q:
            clauses.append("(name LIKE ? OR brand LIKE ? OR category LIKE ?)")
            params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
        if category:
            clauses.append("category = ?")
            params.append(category)

        order_by = {
            "price_low": "price ASC",
            "price_high": "price DESC",
            "rating": "rating DESC, reviews DESC",
            "new": "id DESC",
            "popular": "reviews DESC",
        }.get(sort, "reviews DESC")

        query = "SELECT * FROM products"
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += f" ORDER BY {order_by}"

        products = get_db().execute(query, params).fetchall()
        featured = get_db().execute(
            "SELECT * FROM products ORDER BY rating DESC, reviews DESC LIMIT 3"
        ).fetchall()
        return render_template(
            "index.html",
            products=products,
            featured=featured,
            selected_category=category,
            q=q,
            sort=sort,
        )

    @app.route("/product/<slug>")
    def product_detail(slug):
        product = get_db().execute("SELECT * FROM products WHERE slug = ?", (slug,)).fetchone()
        if product is None:
            abort(404)
        related = get_db().execute(
            """
            SELECT * FROM products
            WHERE category = ? AND id != ?
            ORDER BY reviews DESC
            LIMIT 4
            """,
            (product["category"], product["id"]),
        ).fetchall()
        return render_template("product_detail.html", product=product, related=related)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            if len(username) < 3 or len(password) < 6 or "@" not in email:
                flash("Use a valid email, a username of 3+ characters, and a 6+ character password.", "error")
                return render_template("register.html")

            try:
                cursor = get_db().execute(
                    """
                    INSERT INTO users (username, email, password_hash, role)
                    VALUES (?, ?, ?, 'user')
                    """,
                    (username, email, generate_password_hash(password)),
                )
                get_db().commit()
            except sqlite3.IntegrityError:
                current_app.logger.warning("Registration failed: duplicate username or email")
                flash("That username or email is already registered.", "error")
                return render_template("register.html")

            session.clear()
            session["user_id"] = cursor.lastrowid
            current_app.logger.info("New user registered: %s", username)
            flash("Welcome. Your account is ready.", "success")
            return redirect(url_for("index"))

        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            identity = request.form.get("identity", "").strip()
            password = request.form.get("password", "")
            user = get_db().execute(
                "SELECT * FROM users WHERE username = ? OR email = ?",
                (identity, identity.lower()),
            ).fetchone()

            if user is None or not check_password_hash(user["password_hash"], password):
                current_app.logger.warning("Failed login attempt for identity: %s", identity)
                flash("Invalid username/email or password.", "error")
                return render_template("login.html")

            session.clear()
            session["user_id"] = user["id"]
            current_app.logger.info("User logged in: %s (%s)", user["username"], user["role"])
            flash(f"Signed in as {user['username']}.", "success")
            next_url = request.args.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("index"))

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        user = get_current_user()
        if user:
            current_app.logger.info("User logged out: %s", user["username"])
        session.clear()
        flash("You have been signed out.", "success")
        return redirect(url_for("index"))

    @app.route("/add-to-cart/<int:product_id>", methods=["POST"])
    @login_required
    def add_to_cart(product_id):
        user = get_current_user()
        if user["role"] == "admin":
            current_app.logger.warning("Admin tried to add product to cart: %s", user["username"])
            flash("Admin accounts can inspect carts but do not shop from this dashboard.", "error")
            return redirect(url_for("admin_dashboard"))

        quantity = parse_quantity(request.form.get("quantity", "1"), default=1)
        product = get_db().execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if product is None:
            abort(404)

        existing = get_db().execute(
            "SELECT * FROM cart_items WHERE user_id = ? AND product_id = ?",
            (user["id"], product_id),
        ).fetchone()

        if existing:
            new_quantity = min(product["stock"], existing["quantity"] + quantity)
            get_db().execute(
                """
                UPDATE cart_items
                SET quantity = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (new_quantity, existing["id"]),
            )
        else:
            get_db().execute(
                """
                INSERT INTO cart_items (user_id, product_id, quantity)
                VALUES (?, ?, ?)
                """,
                (user["id"], product_id, min(product["stock"], quantity)),
            )
        get_db().commit()
        current_app.logger.info(
            "Cart add: user=%s product_id=%s quantity=%s",
            user["username"],
            product_id,
            quantity,
        )
        flash(f"{product['name']} was added to your cart.", "success")
        return redirect(request.referrer or url_for("cart"))

    @app.route("/cart")
    @login_required
    def cart():
        user = get_current_user()
        if user["role"] == "admin":
            return redirect(url_for("admin_dashboard"))
        items = get_cart_items(user["id"])
        subtotal = sum(item["price"] * item["quantity"] for item in items)
        savings = sum((item["mrp"] - item["price"]) * item["quantity"] for item in items)
        return render_template("cart.html", items=items, subtotal=subtotal, savings=savings)

    @app.route("/checkout", methods=["POST"])
    @login_required
    def checkout():
        user = get_current_user()
        if user["role"] == "admin":
            flash("Admin accounts cannot checkout.", "error")
            return redirect(url_for("admin_dashboard"))

        items = get_cart_items(user["id"])
        if not items:
            flash("Your cart is empty.", "error")
            return redirect(url_for("cart"))

        payu_key = current_app.config["PAYU_KEY"].strip()
        payu_salt = get_payu_salt_for_request(payu_key, current_app.config["PAYU_SALT"])
        if not payu_key or not payu_salt:
            current_app.logger.error("PayU checkout blocked because PAYU_KEY or PAYU_SALT is missing")
            flash("PayU is not configured. Add PAYU_KEY and PAYU_SALT first.", "error")
            return redirect(url_for("cart"))

        order = create_order_from_cart(user, items)
        productinfo = f"ShopKart Order {order['id']}"
        payu_params = {
            "key": payu_key,
            "txnid": order["txnid"],
            "amount": f"{order['amount']:.2f}",
            "productinfo": productinfo,
            "firstname": user["username"],
            "email": user["email"],
            "phone": current_app.config["PAYU_DEMO_PHONE"],
            "surl": url_for("payment_success", _external=True),
            "furl": url_for("payment_failure", _external=True),
            "curl": url_for("payment_failure", _external=True),
            "udf1": str(order["id"]),
            "udf2": "",
            "udf3": "",
            "udf4": "",
            "udf5": "",
        }
        payu_params["hash"] = generate_payu_request_hash(payu_params, payu_salt)

        get_db().execute(
            "UPDATE orders SET payu_request_hash = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (payu_params["hash"], order["id"]),
        )
        get_db().commit()

        current_app.logger.info(
            "PayU checkout started: user=%s order_id=%s txnid=%s amount=%s",
            user["username"],
            order["id"],
            order["txnid"],
            order["amount"],
        )
        return render_template(
            "payu_redirect.html",
            payu_url=current_app.config["PAYU_PAYMENT_URL"],
            params=payu_params,
            order=order,
        )

    @app.route("/checkout/cancel/<txnid>", methods=["POST"])
    @login_required
    def cancel_checkout(txnid):
        user = get_current_user()
        order = get_db().execute(
            "SELECT * FROM orders WHERE txnid = ? AND user_id = ?",
            (txnid, user["id"]),
        ).fetchone()

        if order is None:
            flash("Checkout could not be found.", "error")
            return redirect(url_for("cart"))

        if order["status"] == "pending":
            get_db().execute(
                """
                UPDATE orders
                SET status = 'cancelled',
                    payu_status = 'user_cancelled_before_redirect',
                    payu_error_message = 'User cancelled before opening PayU',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (order["id"],),
            )
            get_db().commit()
            current_app.logger.info("Checkout cancelled before PayU redirect: txnid=%s", txnid)

        flash("Checkout cancelled. Your cart is still available.", "success")
        return redirect(url_for("cart"))

    @app.route("/payment-success", methods=["GET", "POST"])
    def payment_success():
        return handle_payu_response(expected_status="success")

    @app.route("/payment-failure", methods=["GET", "POST"])
    def payment_failure():
        return handle_payu_response(expected_status="failure")

    @app.route("/cart/update/<int:item_id>", methods=["POST"])
    @login_required
    def update_cart(item_id):
        user = get_current_user()
        quantity = parse_quantity(request.form.get("quantity", "1"), default=1)
        item = get_db().execute(
            """
            SELECT ci.*, p.stock
            FROM cart_items ci
            JOIN products p ON p.id = ci.product_id
            WHERE ci.id = ? AND ci.user_id = ?
            """,
            (item_id, user["id"]),
        ).fetchone()
        if item is None:
            abort(404)

        if quantity <= 0:
            get_db().execute("DELETE FROM cart_items WHERE id = ?", (item_id,))
            current_app.logger.info("Cart item deleted: user=%s item_id=%s", user["username"], item_id)
        else:
            get_db().execute(
                """
                UPDATE cart_items
                SET quantity = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (min(quantity, item["stock"]), item_id),
            )
            current_app.logger.info(
                "Cart quantity updated: user=%s item_id=%s quantity=%s",
                user["username"],
                item_id,
                min(quantity, item["stock"]),
            )
        get_db().commit()
        flash("Cart updated.", "success")
        return redirect(url_for("cart"))

    @app.route("/cart/remove/<int:item_id>", methods=["POST"])
    @login_required
    def remove_from_cart(item_id):
        user = get_current_user()
        get_db().execute(
            "DELETE FROM cart_items WHERE id = ? AND user_id = ?",
            (item_id, user["id"]),
        )
        get_db().commit()
        current_app.logger.info("Cart item removed: user=%s item_id=%s", user["username"], item_id)
        flash("Item removed from your cart.", "success")
        return redirect(url_for("cart"))

    @app.route("/admin")
    @admin_required
    def admin_dashboard():
        db = get_db()
        stats = db.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM users WHERE role = 'user') AS users,
                (SELECT COUNT(*) FROM products) AS products,
                (SELECT COALESCE(SUM(quantity), 0) FROM cart_items) AS cart_units,
                (
                    SELECT COALESCE(SUM(ci.quantity * p.price), 0)
                    FROM cart_items ci
                    JOIN products p ON p.id = ci.product_id
                ) AS cart_value,
                (SELECT COUNT(*) FROM orders WHERE status = 'paid') AS paid_orders,
                (SELECT COUNT(*) FROM orders WHERE status = 'pending') AS pending_orders
            """
        ).fetchone()
        user_carts = db.execute(
            """
            SELECT
                u.id,
                u.username,
                u.email,
                u.created_at,
                COUNT(ci.id) AS distinct_items,
                COALESCE(SUM(ci.quantity), 0) AS total_quantity,
                COALESCE(SUM(ci.quantity * p.price), 0) AS cart_value
            FROM users u
            LEFT JOIN cart_items ci ON ci.user_id = u.id
            LEFT JOIN products p ON p.id = ci.product_id
            WHERE u.role = 'user'
            GROUP BY u.id
            ORDER BY cart_value DESC, u.created_at DESC
            """
        ).fetchall()
        cart_items = db.execute(
            """
            SELECT
                ci.id,
                ci.quantity,
                ci.updated_at,
                u.username,
                u.email,
                p.name,
                p.brand,
                p.price,
                p.image
            FROM cart_items ci
            JOIN users u ON u.id = ci.user_id
            JOIN products p ON p.id = ci.product_id
            ORDER BY ci.updated_at DESC, u.username ASC
            """
        ).fetchall() 
        orders = db.execute(
            """
            SELECT
                o.id,
                o.txnid,
                o.amount,
                o.status,
                o.payu_status,
                o.payu_mihpayid,
                o.payu_unmappedstatus,
                o.payu_error_message,
                o.payu_field9,
                o.payu_mode,
                o.payu_bank_ref_num,
                o.payu_verify_message,
                o.reconciled_at,
                o.payment_email_status,
                o.payment_email_sent_at,
                o.payment_email_error,
                o.created_at,
                o.updated_at,
                u.username,
                u.email,
                COUNT(oi.id) AS items
            FROM orders o
            JOIN users u ON u.id = o.user_id
            LEFT JOIN order_items oi ON oi.order_id = o.id
            GROUP BY o.id
            ORDER BY o.created_at DESC
            LIMIT 20
            """
        ).fetchall()
        current_app.logger.info("Admin dashboard viewed")
        return render_template(
            "admin_dashboard.html",
            stats=stats,
            user_carts=user_carts,
            cart_items=cart_items,
            orders=orders,
        )

    @app.route("/admin/orders/<int:order_id>/reconcile", methods=["POST"])
    @admin_required
    def reconcile_order(order_id):
        order = get_db().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if order is None:
            flash("Order could not be found.", "error")
            return redirect(url_for("admin_dashboard"))

        result = reconcile_order_with_payu(order)
        if not result["checked"]:
            flash(f"Order #{order_id} could not be rechecked. Try again or check the log file.", "error")
            return redirect(url_for("admin_dashboard"))

        get_db().commit()
        flash(
            f"Order #{order_id} reconciled. Current status: {result['status']}.",
            "success",
        )
        return redirect(url_for("admin_dashboard"))

    @app.route("/admin/orders/<int:order_id>/send-email", methods=["POST"])
    @admin_required
    def send_order_email(order_id):
        order = get_db().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if order is None:
            flash("Order could not be found.", "error")
            return redirect(url_for("admin_dashboard"))

        if order["status"] not in {"paid", "failed", "cancelled"}:
            get_db().execute(
                """
                UPDATE orders
                SET payment_email_error = 'Email can be sent only after payment is paid, failed, or cancelled.',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (order["id"],),
            )
            get_db().commit()
            flash("Email can be sent only after payment is paid, failed, or cancelled.", "error")
            return redirect(url_for("admin_dashboard"))

        reason = order["payu_error_message"] or order["payu_field9"] or order["payu_verify_message"] or order["payu_unmappedstatus"] or ""
        sent = notify_customer_about_order(order["id"], order["status"], reason)
        get_db().commit()
        if sent:
            flash(f"Email sent for order #{order_id}.", "success")
        else:
            flash(f"Email was not sent for order #{order_id}. Check the Email column for the reason.", "error")
        return redirect(url_for("admin_dashboard"))

    @app.errorhandler(404)
    def not_found(_error):
        current_app.logger.warning("Page not found: %s", request.path)
        return render_template("404.html"), 404

    with app.app_context():
        init_db()

    return app


def configure_logging(app):
    log_file = Path(app.config["LOG_FILE"])
    log_file.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(name)s] %(message)s"
    )

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=100000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    already_configured = any(
        isinstance(handler, RotatingFileHandler)
        and Path(handler.baseFilename) == log_file
        for handler in app.logger.handlers
    )
    if not already_configured:
        app.logger.addHandler(file_handler)

    app.logger.setLevel(logging.INFO)


def parse_bool(value):
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def get_db():
    if "db" not in g:
        db_path = Path(current_app.config["DATABASE"])
        db_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            brand TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            price REAL NOT NULL,
            mrp REAL NOT NULL,
            rating REAL NOT NULL,
            reviews INTEGER NOT NULL,
            stock INTEGER NOT NULL,
            badge TEXT NOT NULL,
            image TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL CHECK (quantity > 0),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (user_id, product_id),
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            txnid TEXT NOT NULL UNIQUE,
            amount REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            payment_provider TEXT NOT NULL DEFAULT 'payu',
            payu_mihpayid TEXT,
            payu_status TEXT,
            payu_request_hash TEXT,
            payu_response_hash TEXT,
            payu_unmappedstatus TEXT,
            payu_error TEXT,
            payu_error_message TEXT,
            payu_field9 TEXT,
            payu_mode TEXT,
            payu_bank_ref_num TEXT,
            payu_verify_message TEXT,
            reconciled_at TEXT,
            payment_email_status TEXT,
            payment_email_sent_at TEXT,
            payment_email_error TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            unit_price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            line_total REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products (id) ON DELETE CASCADE
        );
        """
    )
    ensure_order_columns(db)
    seed_users(db)
    seed_products(db)
    db.commit()


def ensure_order_columns(db):
    existing_columns = {
        row["name"]
        for row in db.execute("PRAGMA table_info(orders)").fetchall()
    }
    required_columns = {
        "payu_unmappedstatus": "TEXT",
        "payu_error": "TEXT",
        "payu_error_message": "TEXT",
        "payu_field9": "TEXT",
        "payu_mode": "TEXT",
        "payu_bank_ref_num": "TEXT",
        "payu_verify_message": "TEXT",
        "reconciled_at": "TEXT",
        "payment_email_status": "TEXT",
        "payment_email_sent_at": "TEXT",
        "payment_email_error": "TEXT",
    }

    for column, column_type in required_columns.items():
        if column not in existing_columns:
            db.execute(f"ALTER TABLE orders ADD COLUMN {column} {column_type}")


def seed_users(db):
    users = [
        ("admin", "admin@shop.local", "admin123", "admin"),
        ("user", "user@shop.local", "user123", "user"),
    ]
    for username, email, password, role in users:
        if db.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone() is None:
            db.execute(
                """
                INSERT INTO users (username, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                (username, email, generate_password_hash(password), role),
            )


def seed_products(db):
    for product in PRODUCTS:
        db.execute(
            """
            INSERT INTO products (
                slug, name, brand, category, description, price, mrp,
                rating, reviews, stock, badge, image
            )
            VALUES (
                :slug, :name, :brand, :category, :description, :price, :mrp,
                :rating, :reviews, :stock, :badge, :image
            )
            ON CONFLICT(slug) DO UPDATE SET
                name = excluded.name,
                brand = excluded.brand,
                category = excluded.category,
                description = excluded.description,
                price = excluded.price,
                mrp = excluded.mrp,
                rating = excluded.rating,
                reviews = excluded.reviews,
                stock = excluded.stock,
                badge = excluded.badge,
                image = excluded.image
            """,
            product,
        )


def get_current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def get_cart_count():
    user = get_current_user()
    if user is None or user["role"] != "user":
        return 0
    row = get_db().execute(
        "SELECT COALESCE(SUM(quantity), 0) AS total FROM cart_items WHERE user_id = ?",
        (user["id"],),
    ).fetchone()
    return row["total"] if row else 0


def get_categories():
    rows = get_db().execute("SELECT DISTINCT category FROM products ORDER BY category").fetchall()
    return [row["category"] for row in rows]


def get_cart_items(user_id):
    return get_db().execute(
        """
        SELECT
            ci.id,
            ci.quantity,
            ci.updated_at,
            p.id AS product_id,
            p.slug,
            p.name,
            p.brand,
            p.category,
            p.price,
            p.mrp,
            p.stock,
            p.image
        FROM cart_items ci
        JOIN products p ON p.id = ci.product_id
        WHERE ci.user_id = ?
        ORDER BY ci.updated_at DESC
        """,
        (user_id,),
    ).fetchall()


def create_order_from_cart(user, items):
    amount = sum(item["price"] * item["quantity"] for item in items)
    txnid = "SK" + uuid.uuid4().hex[:22].upper()
    cursor = get_db().execute(
        """
        INSERT INTO orders (user_id, txnid, amount, status)
        VALUES (?, ?, ?, 'pending')
        """,
        (user["id"], txnid, amount),
    )
    order_id = cursor.lastrowid

    for item in items:
        get_db().execute(
            """
            INSERT INTO order_items (
                order_id, product_id, product_name, unit_price, quantity, line_total
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                order_id,
                item["product_id"],
                item["name"],
                item["price"],
                item["quantity"],
                item["price"] * item["quantity"],
            ),
        )

    get_db().commit()
    return {"id": order_id, "txnid": txnid, "amount": amount}


def generate_payu_request_hash(params, salt):
    hash_string = (
        f"{params['key']}|{params['txnid']}|{params['amount']}|"
        f"{params['productinfo']}|{params['firstname']}|{params['email']}|"
        f"{params.get('udf1', '')}|{params.get('udf2', '')}|"
        f"{params.get('udf3', '')}|{params.get('udf4', '')}|"
        f"{params.get('udf5', '')}||||||{salt}"
    )
    return hashlib.sha512(hash_string.encode("utf-8")).hexdigest()


def get_payu_salt_for_request(key, configured_salt):
    key = (key or "").strip()
    salt = (configured_salt or "").strip()

    if key == PAYU_TEST_KEY:
        return PAYU_TEST_SALT

    return salt


def generate_payu_response_hash(data, salt):
    hash_string = (
        f"{salt}|{data.get('status', '')}||||||"
        f"{data.get('udf5', '')}|{data.get('udf4', '')}|"
        f"{data.get('udf3', '')}|{data.get('udf2', '')}|"
        f"{data.get('udf1', '')}|{data.get('email', '')}|"
        f"{data.get('firstname', '')}|{data.get('productinfo', '')}|"
        f"{data.get('amount', '')}|{data.get('txnid', '')}|"
        f"{data.get('key', '')}"
    )
    additional_charges = data.get("additionalCharges") or data.get("additional_charges")
    if additional_charges:
        hash_string = f"{additional_charges}|{hash_string}"
    return hashlib.sha512(hash_string.encode("utf-8")).hexdigest()


def generate_payu_command_hash(key, command, var1, salt):
    hash_string = f"{key}|{command}|{var1}|{salt}"
    return hashlib.sha512(hash_string.encode("utf-8")).hexdigest()


def verify_payu_transaction(txnid):
    key = current_app.config["PAYU_KEY"].strip()
    salt = get_payu_salt_for_request(key, current_app.config["PAYU_SALT"])
    command = "verify_payment"
    payload = urllib.parse.urlencode(
        {
            "key": key,
            "command": command,
            "var1": txnid,
            "hash": generate_payu_command_hash(key, command, txnid, salt),
        }
    ).encode("utf-8")
    request_object = urllib.request.Request(
        current_app.config["PAYU_VERIFY_URL"],
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request_object, timeout=10) as response:
            response_text = response.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        current_app.logger.warning("PayU verify_payment failed for txnid=%s: %s", txnid, error)
        return {}

    try:
        response_data = json.loads(response_text)
    except json.JSONDecodeError:
        current_app.logger.warning("PayU verify_payment returned non-JSON response for txnid=%s", txnid)
        return {"verify_message": response_text[:500]}

    return extract_payu_verify_details(response_data, txnid)


def extract_payu_verify_details(response_data, txnid):
    candidates = []

    if isinstance(response_data, dict):
        for key in ("transaction_details", "details", "msg", "result"):
            value = response_data.get(key)
            if isinstance(value, dict):
                if isinstance(value.get(txnid), dict):
                    candidates.append(value[txnid])
                candidates.append(value)

        if isinstance(response_data.get(txnid), dict):
            candidates.append(response_data[txnid])

        candidates.append(response_data)

    details = {
        "status": "",
        "error": "",
        "error_message": "",
        "field9": "",
        "unmappedstatus": "",
        "mode": "",
        "bank_ref_num": "",
        "mihpayid": "",
        "verify_message": "",
    }

    for candidate in candidates:
        details["status"] = details["status"] or first_present_value(candidate, "status")
        details["error"] = details["error"] or first_present_value(candidate, "error", "errorCode")
        details["error_message"] = details["error_message"] or first_present_value(
            candidate,
            "error_Message",
            "error_message",
            "errorMessage",
        )
        details["field9"] = details["field9"] or first_present_value(candidate, "field9")
        details["unmappedstatus"] = details["unmappedstatus"] or first_present_value(
            candidate,
            "unmappedstatus",
            "unmappedStatus",
        )
        details["mode"] = details["mode"] or first_present_value(candidate, "mode")
        details["bank_ref_num"] = details["bank_ref_num"] or first_present_value(
            candidate,
            "bank_ref_num",
            "bankRefNumber",
            "bank_ref_number",
        )
        details["mihpayid"] = details["mihpayid"] or first_present_value(
            candidate,
            "mihpayid",
            "payuid",
            "payuId",
        )

    details["verify_message"] = first_present_value(response_data, "message", "msg")
    return details


def safe_payu_response_fields(data):
    hidden_keys = {"hash", "key"}
    fields = []
    for key, value in sorted(data.items()):
        if key in hidden_keys or not value:
            continue
        fields.append({"key": key, "value": str(value)})
    return fields


def get_payu_failure_details(data):
    primary_reason = first_present_value(
        data,
        "error_Message",
        "error_message",
        "errorMessage",
        "field9",
        "error",
    )
    if not primary_reason:
        unmapped_status = data.get("unmappedstatus") or data.get("unmappedStatus")
        if unmapped_status:
            primary_reason = f"PayU internal status: {unmapped_status}"
        else:
            primary_reason = "PayU did not send a detailed failure reason."

    return {
        "reason": primary_reason,
        "error": data.get("error", ""),
        "error_message": first_present_value(
            data,
            "error_Message",
            "error_message",
            "errorMessage",
        ),
        "field9": data.get("field9", ""),
        "unmappedstatus": data.get("unmappedstatus") or data.get("unmappedStatus", ""),
        "mode": data.get("mode", ""),
        "bank_ref_num": data.get("bank_ref_num", ""),
        "mihpayid": data.get("mihpayid", ""),
    }


def merge_payu_failure_details(base_details, verify_details):
    if not verify_details:
        return base_details

    merged = dict(base_details)
    for key in (
        "error",
        "error_message",
        "field9",
        "unmappedstatus",
        "mode",
        "bank_ref_num",
        "mihpayid",
    ):
        if not merged.get(key) and verify_details.get(key):
            merged[key] = verify_details[key]

    better_reason = first_present_value(
        verify_details,
        "error_message",
        "field9",
        "error",
        "verify_message",
    )
    if better_reason and (
        not merged.get("reason")
        or merged["reason"] == "PayU did not send a detailed failure reason."
        or merged["reason"].startswith("PayU internal status:")
    ):
        merged["reason"] = better_reason

    return merged


def first_present_value(data, *keys):
    for key in keys:
        value = data.get(key)
        if value:
            if isinstance(value, (dict, list)):
                continue
            return str(value)
    return ""


def order_status_from_payu_details(verify_details, fallback_status="pending"):
    payu_status = (verify_details.get("status") or "").strip().lower()
    unmapped_status = (verify_details.get("unmappedstatus") or "").strip().lower()

    if payu_status == "success" or unmapped_status == "captured":
        return "paid"

    failed_statuses = {
        "bounced",
        "cancelled",
        "dropped",
        "failed",
        "failure",
        "usercancelled",
    }
    if payu_status in failed_statuses or unmapped_status in failed_statuses:
        return "failed"

    return fallback_status if fallback_status in {"paid", "failed", "cancelled"} else "pending"


def reconcile_order_with_payu(order):
    verify_details = verify_payu_transaction(order["txnid"])
    if not verify_details:
        current_app.logger.warning(
            "PayU reconciliation did not return details: order_id=%s txnid=%s",
            order["id"],
            order["txnid"],
        )
        return {"checked": False, "status": order["status"], "reason": ""}

    new_status = order_status_from_payu_details(verify_details, order["status"])
    reason = first_present_value(
        verify_details,
        "error_message",
        "field9",
        "error",
        "verify_message",
    )
    verify_message = verify_details.get("verify_message", "")

    get_db().execute(
        """
        UPDATE orders
        SET status = ?,
            payu_status = COALESCE(NULLIF(?, ''), payu_status),
            payu_mihpayid = COALESCE(NULLIF(?, ''), payu_mihpayid),
            payu_unmappedstatus = COALESCE(NULLIF(?, ''), payu_unmappedstatus),
            payu_error = COALESCE(NULLIF(?, ''), payu_error),
            payu_error_message = COALESCE(NULLIF(?, ''), payu_error_message),
            payu_field9 = COALESCE(NULLIF(?, ''), payu_field9),
            payu_mode = COALESCE(NULLIF(?, ''), payu_mode),
            payu_bank_ref_num = COALESCE(NULLIF(?, ''), payu_bank_ref_num),
            payu_verify_message = COALESCE(NULLIF(?, ''), payu_verify_message),
            reconciled_at = CURRENT_TIMESTAMP,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (
            new_status,
            verify_details.get("status", ""),
            verify_details.get("mihpayid", ""),
            verify_details.get("unmappedstatus", ""),
            verify_details.get("error", ""),
            verify_details.get("error_message", ""),
            verify_details.get("field9", ""),
            verify_details.get("mode", ""),
            verify_details.get("bank_ref_num", ""),
            verify_message,
            order["id"],
        ),
    )

    if new_status == "paid":
        get_db().execute("DELETE FROM cart_items WHERE user_id = ?", (order["user_id"],))
    notify_customer_about_order(order["id"], new_status, reason)

    current_app.logger.info(
        "PayU reconciliation: order_id=%s txnid=%s status=%s payu_status=%s unmapped=%s reason=%s",
        order["id"],
        order["txnid"],
        new_status,
        verify_details.get("status", ""),
        verify_details.get("unmappedstatus", ""),
        reason,
    )
    return {"checked": True, "status": new_status, "reason": reason}


def notify_customer_about_order(order_id, status, reason=""):
    if status not in {"paid", "failed", "cancelled"}:
        return False

    row = get_db().execute(
        """
        SELECT
            o.id,
            o.txnid,
            o.amount,
            o.payment_email_status,
            u.username,
            u.email
        FROM orders o
        JOIN users u ON u.id = o.user_id
        WHERE o.id = ?
        """,
        (order_id,),
    ).fetchone()
    if row is None:
        current_app.logger.warning("Email skipped because order was not found: order_id=%s", order_id)
        return False

    if row["payment_email_status"] == status:
        current_app.logger.info("Email already sent for order_id=%s status=%s", order_id, status)
        return False

    subject, body = build_order_email(row, status, reason)
    sent, error = send_email(row["email"], subject, body)
    if not sent:
        get_db().execute(
            """
            UPDATE orders
            SET payment_email_error = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (error, order_id),
        )
        return False

    get_db().execute(
        """
        UPDATE orders
        SET payment_email_status = ?,
            payment_email_sent_at = CURRENT_TIMESTAMP,
            payment_email_error = NULL,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (status, order_id),
    )
    current_app.logger.info(
        "Order email sent: order_id=%s status=%s recipient=%s",
        order_id,
        status,
        row["email"],
    )
    return True


def build_order_email(order, status, reason=""):
    amount = f"Rs. {float(order['amount']):,.0f}"
    if status == "paid":
        subject = f"Order #{order['id']} confirmed - ShopKart"
        status_line = "Your payment was successful and your order is confirmed."
    elif status == "failed":
        subject = f"Payment failed for Order #{order['id']} - ShopKart"
        status_line = "Your payment failed or was cancelled."
    else:
        subject = f"Order #{order['id']} cancelled - ShopKart"
        status_line = "Your order payment was cancelled."

    lines = [
        f"Hi {order['username']},",
        "",
        status_line,
        "",
        f"Order ID: #{order['id']}",
        f"Transaction ID: {order['txnid']}",
        f"Amount: {amount}",
    ]
    if reason:
        lines.extend(["", f"Reason/status from PayU: {reason}"])
    lines.extend(["", "Thank you,", "ShopKart"])
    return subject, "\n".join(lines)


def send_email(to_email, subject, body):
    if not current_app.config["MAIL_ENABLED"]:
        current_app.logger.info("Email skipped because MAIL_ENABLED is false")
        return False, "Email is disabled. Set MAIL_ENABLED=true in .env and restart Flask."

    required = {
        "MAIL_SERVER": current_app.config["MAIL_SERVER"],
        "MAIL_FROM": current_app.config["MAIL_FROM"],
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        error = "Missing email setting: " + ", ".join(missing)
        current_app.logger.warning(error)
        return False, error

    password = current_app.config["MAIL_PASSWORD"].strip()
    if password.startswith("your_") or password in {"paste_your_new_app_password_here", "your_new_app_password"}:
        error = "Replace MAIL_PASSWORD in .env with your real 16-character Gmail app password."
        current_app.logger.warning(error)
        return False, error

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = current_app.config["MAIL_FROM"]
    message["To"] = to_email
    message.set_content(body)

    try:
        if current_app.config["MAIL_USE_SSL"]:
            server = smtplib.SMTP_SSL(
                current_app.config["MAIL_SERVER"],
                current_app.config["MAIL_PORT"],
                timeout=current_app.config["MAIL_TIMEOUT"],
            )
        else:
            server = smtplib.SMTP(
                current_app.config["MAIL_SERVER"],
                current_app.config["MAIL_PORT"],
                timeout=current_app.config["MAIL_TIMEOUT"],
            )

        with server:
            if current_app.config["MAIL_USE_TLS"] and not current_app.config["MAIL_USE_SSL"]:
                server.starttls()
            if current_app.config["MAIL_USERNAME"] and current_app.config["MAIL_PASSWORD"]:
                server.login(
                    current_app.config["MAIL_USERNAME"],
                    current_app.config["MAIL_PASSWORD"],
                )
            server.send_message(message)
    except (OSError, smtplib.SMTPException) as error:
        current_app.logger.warning("Email sending failed to %s: %s", to_email, error)
        return False, str(error)

    return True, ""


def handle_payu_response(expected_status):
    data = request.values.to_dict()
    txnid = data.get("txnid", "")
    response_hash = data.get("hash", "")
    payu_status = data.get("status", expected_status)
    order = get_db().execute("SELECT * FROM orders WHERE txnid = ?", (txnid,)).fetchone()

    if order is None:
        current_app.logger.error("PayU response received for unknown txnid: %s", txnid)
        flash("Payment response could not be matched to an order.", "error")
        return redirect(url_for("cart"))

    payu_salt = get_payu_salt_for_request(
        data.get("key") or current_app.config["PAYU_KEY"],
        current_app.config["PAYU_SALT"],
    )
    expected_hash = generate_payu_response_hash(data, payu_salt)
    hash_ok = bool(response_hash) and response_hash == expected_hash
    new_status = "paid" if hash_ok and payu_status == "success" else "failed"
    failure_details = get_payu_failure_details(data)
    if new_status == "failed" and txnid:
        failure_details = merge_payu_failure_details(
            failure_details,
            verify_payu_transaction(txnid),
        )

    get_db().execute(
        """
        UPDATE orders
        SET status = ?,
            payu_status = ?,
            payu_mihpayid = ?,
            payu_response_hash = ?,
            payu_unmappedstatus = ?,
            payu_error = ?,
            payu_error_message = ?,
            payu_field9 = ?,
            payu_mode = ?,
            payu_bank_ref_num = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (
            new_status,
            payu_status,
            data.get("mihpayid", ""),
            response_hash,
            failure_details["unmappedstatus"],
            failure_details["error"],
            failure_details["error_message"],
            failure_details["field9"],
            failure_details["mode"],
            failure_details["bank_ref_num"],
            order["id"],
        ),
    )

    if new_status == "paid":
        get_db().execute("DELETE FROM cart_items WHERE user_id = ?", (order["user_id"],))
    notify_customer_about_order(order["id"], new_status, failure_details["reason"])
    get_db().commit()

    current_app.logger.info(
        "PayU response: order_id=%s txnid=%s payu_status=%s hash_ok=%s final_status=%s reason=%s",
        order["id"],
        txnid,
        payu_status,
        hash_ok,
        new_status,
        failure_details["reason"],
    )

    if not hash_ok:
        flash("Payment response hash verification failed.", "error")
        result_title = "Payment could not be verified"
    elif new_status == "paid":
        flash("Payment successful. Your order is paid.", "success")
        result_title = "Payment successful"
    else:
        flash("Payment failed or was cancelled.", "error")
        result_title = "Payment failed"

    return render_template(
        "payment_result.html",
        title=result_title,
        order=order,
        status=new_status,
        payu_status=payu_status,
        hash_ok=hash_ok,
        failure_reason=failure_details["reason"],
        failure_details=failure_details,
        response_fields=safe_payu_response_fields(data),
    )


def parse_quantity(raw_value, default=1):
    try:
        return max(int(raw_value), 0)
    except (TypeError, ValueError):
        return default


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if get_current_user() is None:
            flash("Please sign in first.", "error")
            return redirect(url_for("login", next=request.path))
        return view(**kwargs)

    return wrapped_view


def admin_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        user = get_current_user()
        if user is None:
            flash("Please sign in as admin.", "error")
            return redirect(url_for("login", next=request.path))
        if user["role"] != "admin":
            flash("Admin access is required for that page.", "error")
            return redirect(url_for("index"))
        return view(**kwargs)

    return wrapped_view


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
