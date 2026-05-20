from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from models import Product, Stock, Billing, Reports
from database import Database
import sqlite3
import webbrowser
import threading
import time
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'police_canteen_secret_key_2026'
app.config['DEBUG'] = False  # Set to False to ensure browser opens properly

# Initialize models
product_model = Product()
stock_model = Stock()
billing_model = Billing()
reports_model = Reports()

# Function to initialize database with sample data
def init_database():
    try:
        db = Database()
        # Check if products table is empty
        products = db.fetch_all("SELECT * FROM products")
        if not products:
            print("Adding sample products...")
            sample_products = [
                ('P001', 'Biscuit Packet', 'Snacks', 20.00, 5),
                ('P002', 'Mineral Water 1L', 'Beverages', 25.00, 5),
                ('P003', 'Samosa', 'Snacks', 15.00, 5),
                ('P004', 'Tea Powder 500g', 'Groceries', 120.00, 5),
                ('P005', 'Notebook', 'Stationery', 45.00, 5)
            ]
            for prod in sample_products:
                db.execute_query('''
                    INSERT INTO products (product_code, product_name, category, unit_price, gst_rate)
                    VALUES (?, ?, ?, ?, ?)
                ''', prod)
                
                # Add to stock
                product = db.fetch_one("SELECT product_id FROM products WHERE product_code=?", (prod[0],))
                if product:
                    db.execute_query("INSERT INTO stock (product_id, quantity, reorder_level) VALUES (?, ?, ?)", 
                                   (product[0], 50, 10))
            print("Sample products added successfully!")
        db.close()
    except Exception as e:
        print(f"Database initialization error: {e}")

# Initialize database
init_database()

# Function to open browser after a short delay
def open_browser():
    """Open browser after a short delay to ensure server is running"""
    time.sleep(2)  # Wait 2 seconds for server to start
    url = "http://127.0.0.1:5000"
    try:
        webbrowser.open(url)
        print(f"Browser opened to {url}")
    except Exception as e:
        print(f"Failed to open browser: {e}")
        print(f"Please manually open {url} in your browser")

# Login Route
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    
    db = Database()
    user = db.fetch_one("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    db.close()
    
    if user:
        session['user_id'] = user[0]
        session['username'] = user[1]
        session['role'] = user[4]
        return redirect(url_for('dashboard'))
    else:
        return render_template('index.html', error="Invalid credentials")

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    db = Database()
    # Get dashboard statistics
    total_products = db.fetch_one("SELECT COUNT(*) FROM products")[0]
    total_bills = db.fetch_one("SELECT COUNT(*) FROM bills")[0]
    total_sales = db.fetch_one("SELECT SUM(grand_total) FROM bills")[0] or 0
    low_stock = len(stock_model.get_low_stock_products())
    
    recent_bills = db.fetch_all("SELECT * FROM bills ORDER BY bill_date DESC LIMIT 5")
    db.close()
    
    return render_template('dashboard.html', 
                         total_products=total_products,
                         total_bills=total_bills,
                         total_sales=total_sales,
                         low_stock=low_stock,
                         recent_bills=recent_bills)

# Product Routes
@app.route('/products')
def products():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    products = product_model.get_all_products()
    return render_template('products.html', products=products)

@app.route('/add_product', methods=['GET', 'POST'])
def add_product():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        code = request.form['product_code']
        name = request.form['product_name']
        category = request.form['category']
        price = float(request.form['unit_price'])
        gst = float(request.form['gst_rate'])
        
        product_model.add_product(code, name, category, price, gst)
        return redirect(url_for('products'))
    
    return render_template('add_product.html')

@app.route('/edit_product/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    db = Database()
    if request.method == 'POST':
        name = request.form['product_name']
        category = request.form['category']
        price = float(request.form['unit_price'])
        gst = float(request.form['gst_rate'])
        
        product_model.update_product(product_id, name, category, price, gst)
        db.close()
        return redirect(url_for('products'))
    
    product = db.fetch_one("SELECT * FROM products WHERE product_id=?", (product_id,))
    db.close()
    return render_template('edit_product.html', product=product)

@app.route('/delete_product/<int:product_id>')
def delete_product(product_id):
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    product_model.delete_product(product_id)
    return redirect(url_for('products'))

# Stock Routes
@app.route('/stock')
def stock():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    stock_status = stock_model.get_stock_status()
    return render_template('stock.html', stock_status=stock_status)

@app.route('/update_stock', methods=['POST'])
def update_stock():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    product_id = request.form['product_id']
    quantity = int(request.form['quantity'])
    operation = request.form['operation']
    
    stock_model.update_stock(product_id, quantity, operation)
    return redirect(url_for('stock'))

# Billing Routes
@app.route('/billing')
def billing():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    products = product_model.get_all_products()
    return render_template('billing.html', products=products)

@app.route('/generate_bill', methods=['POST'])
def generate_bill():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    customer_name = request.form['customer_name']
    customer_phone = request.form.get('customer_phone', '')
    payment_method = request.form['payment_method']
    
    items = []
    product_ids = request.form.getlist('product_id[]')
    quantities = request.form.getlist('quantity[]')
    
    for i in range(len(product_ids)):
        if product_ids[i] and int(quantities[i]) > 0:
            items.append({
                'product_id': int(product_ids[i]),
                'quantity': int(quantities[i])
            })
    
    if items:
        bill_no = billing_model.create_bill(customer_name, customer_phone, items, payment_method)
        return redirect(url_for('view_bill', bill_no=bill_no))
    
    return redirect(url_for('billing'))

@app.route('/bills')
def bills():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    all_bills = billing_model.get_all_bills()
    return render_template('bills.html', bills=all_bills)

@app.route('/view_bill/<int:bill_no>')
def view_bill(bill_no):
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    bill, items = billing_model.get_bill_details(bill_no)
    return render_template('view_bill.html', bill=bill, items=items)

# Reports Routes
@app.route('/reports')
def reports():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    sales_report = reports_model.get_sales_report()
    product_sales = reports_model.get_product_sales_report()
    category_report = reports_model.get_category_report()
    low_stock = stock_model.get_low_stock_products()
    stock_status = stock_model.get_stock_status()
    
    return render_template('reports.html', 
                         sales_report=sales_report,
                         product_sales=product_sales,
                         category_report=category_report,
                         low_stock=low_stock,
                         stock_status=stock_status)

@app.route('/filter_sales_report')
def filter_sales_report():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    sales_report = reports_model.get_sales_report(start_date, end_date)
    return jsonify(sales_report)

# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    print("=" * 50)
    print("POLICE CANTEEN MANAGEMENT SYSTEM")
    print("=" * 50)
    print("Starting server...")
    print("Server will open automatically in your browser")
    print("If browser doesn't open, manually visit: http://127.0.0.1:5000")
    print("=" * 50)
    print("Default Login:")
    print("Username: admin")
    print("Password: admin123")
    print("=" * 50)
    
    # Start browser in a separate thread
    threading.Thread(target=open_browser).start()
    
    # Run the app
    app.run(host='127.0.0.1', port=5000, debug=False)