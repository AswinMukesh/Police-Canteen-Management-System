from database import Database
from datetime import datetime

class Product:
    def __init__(self):
        self.db = Database()
    
    def add_product(self, code, name, category, price, gst):
        query = '''INSERT INTO products (product_code, product_name, category, unit_price, gst_rate)
                   VALUES (?, ?, ?, ?, ?)'''
        self.db.execute_query(query, (code, name, category, price, gst))
        
        # Add to stock
        product = self.db.fetch_one("SELECT product_id FROM products WHERE product_code=?", (code,))
        if product:
            stock_query = "INSERT INTO stock (product_id, quantity) VALUES (?, ?)"
            self.db.execute_query(stock_query, (product[0], 0))
        
        return True
    
    def get_all_products(self):
        query = '''SELECT p.*, s.quantity, s.reorder_level 
                   FROM products p
                   LEFT JOIN stock s ON p.product_id = s.product_id'''
        return self.db.fetch_all(query)
    
    def update_product(self, product_id, name, category, price, gst):
        query = '''UPDATE products 
                   SET product_name=?, category=?, unit_price=?, gst_rate=?
                   WHERE product_id=?'''
        self.db.execute_query(query, (name, category, price, gst, product_id))
        return True
    
    def delete_product(self, product_id):
        # Delete from stock first (foreign key constraint)
        self.db.execute_query("DELETE FROM stock WHERE product_id=?", (product_id,))
        self.db.execute_query("DELETE FROM products WHERE product_id=?", (product_id,))
        return True

class Stock:
    def __init__(self):
        self.db = Database()
    
    def update_stock(self, product_id, quantity, operation='add'):
        stock = self.db.fetch_one("SELECT quantity FROM stock WHERE product_id=?", (product_id,))
        if stock:
            if operation == 'add':
                new_qty = stock[0] + quantity
            else:
                new_qty = stock[0] - quantity
            
            query = "UPDATE stock SET quantity=?, last_updated=CURRENT_TIMESTAMP WHERE product_id=?"
            self.db.execute_query(query, (new_qty, product_id))
        return True
    
    def get_low_stock_products(self):
        query = '''SELECT p.product_name, s.quantity, s.reorder_level
                   FROM stock s
                   JOIN products p ON s.product_id = p.product_id
                   WHERE s.quantity <= s.reorder_level'''
        return self.db.fetch_all(query)
    
    def get_stock_status(self):
        query = '''SELECT p.product_name, p.category, s.quantity, s.reorder_level
                   FROM stock s
                   JOIN products p ON s.product_id = p.product_id
                   ORDER BY s.quantity ASC'''
        return self.db.fetch_all(query)

class Billing:
    def __init__(self):
        self.db = Database()
        self.stock = Stock()
    
    def create_bill(self, customer_name, customer_phone, items, payment_method='cash'):
        subtotal = 0
        gst_total = 0
        
        # Calculate totals
        for item in items:
            product = self.db.fetch_one("SELECT unit_price, gst_rate FROM products WHERE product_id=?", (item['product_id'],))
            if product:
                price = product[0]
                gst = product[1]
                item_total = price * item['quantity']
                gst_amount = (item_total * gst) / 100
                
                subtotal += item_total
                gst_total += gst_amount
        
        grand_total = subtotal + gst_total
        
        # Insert bill
        bill_query = '''INSERT INTO bills (customer_name, customer_phone, subtotal, gst_total, grand_total, payment_method)
                        VALUES (?, ?, ?, ?, ?, ?)'''
        self.db.execute_query(bill_query, (customer_name, customer_phone, subtotal, gst_total, grand_total, payment_method))
        
        bill_no = self.db.cursor.lastrowid
        
        # Insert bill items and update stock
        for item in items:
            product = self.db.fetch_one("SELECT unit_price, gst_rate FROM products WHERE product_id=?", (item['product_id'],))
            if product:
                price = product[0]
                gst = product[1]
                item_total = price * item['quantity']
                gst_amount = (item_total * gst) / 100
                
                item_query = '''INSERT INTO bill_items (bill_no, product_id, quantity, unit_price, gst_amount, total_price)
                                VALUES (?, ?, ?, ?, ?, ?)'''
                self.db.execute_query(item_query, (bill_no, item['product_id'], item['quantity'], price, gst_amount, item_total + gst_amount))
                
                # Update stock
                self.stock.update_stock(item['product_id'], item['quantity'], 'subtract')
        
        return bill_no
    
    def get_all_bills(self):
        query = '''SELECT * FROM bills ORDER BY bill_date DESC'''
        return self.db.fetch_all(query)
    
    def get_bill_details(self, bill_no):
        bill = self.db.fetch_one("SELECT * FROM bills WHERE bill_no=?", (bill_no,))
        items = self.db.fetch_all('''SELECT p.product_name, bi.quantity, bi.unit_price, bi.gst_amount, bi.total_price
                                     FROM bill_items bi
                                     JOIN products p ON bi.product_id = p.product_id
                                     WHERE bi.bill_no=?''', (bill_no,))
        return bill, items

class Reports:
    def __init__(self):
        self.db = Database()
    
    def get_sales_report(self, start_date=None, end_date=None):
        if start_date and end_date:
            query = '''SELECT DATE(bill_date) as date, COUNT(*) as transactions, 
                              SUM(grand_total) as total_sales
                       FROM bills
                       WHERE DATE(bill_date) BETWEEN ? AND ?
                       GROUP BY DATE(bill_date)
                       ORDER BY date DESC'''
            return self.db.fetch_all(query, (start_date, end_date))
        else:
            query = '''SELECT DATE(bill_date) as date, COUNT(*) as transactions, 
                              SUM(grand_total) as total_sales
                       FROM bills
                       GROUP BY DATE(bill_date)
                       ORDER BY date DESC
                       LIMIT 30'''
            return self.db.fetch_all(query)
    
    def get_product_sales_report(self):
        query = '''SELECT p.product_name, SUM(bi.quantity) as total_qty, 
                          SUM(bi.total_price) as total_revenue
                   FROM bill_items bi
                   JOIN products p ON bi.product_id = p.product_id
                   GROUP BY p.product_name
                   ORDER BY total_revenue DESC'''
        return self.db.fetch_all(query)
    
    def get_category_report(self):
        query = '''SELECT p.category, COUNT(DISTINCT p.product_id) as products,
                          SUM(bi.quantity) as items_sold,
                          SUM(bi.total_price) as revenue
                   FROM bill_items bi
                   JOIN products p ON bi.product_id = p.product_id
                   GROUP BY p.category'''
        return self.db.fetch_all(query)