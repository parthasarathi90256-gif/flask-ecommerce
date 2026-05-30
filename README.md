# Flask Commerce Demo

A Flipkart-inspired ecommerce demo built with Python, Flask, and SQLite.

## Features

- User registration and login
- Product catalog with search, category filters, sorting, and product pages
- User cart stored in SQLite
- Cart quantity update and remove actions
- PayU test checkout flow with order tracking
- Payment success/failure email notifications with SMTP
- Admin dashboard that shows every user's cart contents, quantities, and cart value
- Admin can see recent PayU payment orders
- Admin can recheck PayU orders using payment reconciliation
- Seeded products and default demo accounts

## Run Locally

```powershell
.venv\Scripts\python.exe app.py
```

Open `http://127.0.0.1:5000`.

The app creates `shop.db` automatically on first run.

## Demo Accounts

- Admin: `admin` / `admin123`
- User: `user` / `user123`

You can also create new user accounts from the register page.

## Original Product Images

Place real product photos in:

```text
static/img/products
```

You can either replace the existing files with the same filenames, or update each product's `image` value in `app.py`.

## PayU Test Checkout

Set your PayU test credentials before starting Flask:

```powershell
$env:PAYU_KEY="your_test_key"
$env:PAYU_SALT="your_test_salt"
.\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1 --port 5001
```

Open `http://127.0.0.1:5001`, add items to cart, then click **Checkout with PayU**.

The default payment URL is PayU test mode:

```text
https://test.payu.in/_payment
```

For real payments, use your live PayU credentials and a public success/failure URL. Do not commit your PayU salt to code.

When a transaction fails, the app shows the failure fields PayU sends back, such as `error_Message`, `field9`, `error`, and `unmappedstatus`. It also calls PayU `verify_payment` after a failure to fetch extra details when available. PayU or the issuing bank may still return only a general failure message for some card, OTP, or UPI failures.

## Email Notifications

The app can send email when an order is paid, failed, or later confirmed by PayU reconciliation. Configure SMTP before starting Flask.

Recommended local setup: create a file named `.env` in this project folder. `.env` is ignored by git.

```text
MAIL_ENABLED=true
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USE_SSL=false
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_gmail_app_password
MAIL_FROM=your_email@gmail.com
```

Then start Flask:

```powershell
.\.venv\Scripts\python.exe app.py
```

You can also set the same values in PowerShell instead of `.env`:

```powershell
$env:MAIL_ENABLED="true"
$env:MAIL_SERVER="smtp.gmail.com"
$env:MAIL_PORT="587"
$env:MAIL_USE_TLS="true"
$env:MAIL_USERNAME="your_email@gmail.com"
$env:MAIL_PASSWORD="your_gmail_app_password"
$env:MAIL_FROM="your_email@gmail.com"
.\.venv\Scripts\python.exe app.py
```

Use a Gmail app password, not your normal Gmail password. If email settings are missing, checkout still works and the reason is saved in the order email status fields. After fixing SMTP settings, admin can click **Send email** on an order to retry the notification.
