from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os
import random
import string
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret-key-123456'

# Настройки
PAYMENT_CONFIG = {
    'tax_rate': 0.1,
    'shipping_cost': 0
}

EMAIL_CONFIG = {
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587,
    'email': 'cosmetic.store.12345@gmail.com',
    'password': '0568575QW',
    'from_name': 'Smart Beauty Guide'
}

def init_db():
    conn = sqlite3.connect('cosmetic.db', check_same_thread=False)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  email TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL,
                  points INTEGER DEFAULT 0,
                  skin_type TEXT,
                  skin_problems TEXT,
                  budget TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS products
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  description TEXT,
                  price REAL NOT NULL,
                  category TEXT,
                  skin_type TEXT,
                  image_url TEXT,
                  full_description TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS cart
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  product_id INTEGER NOT NULL,
                  quantity INTEGER DEFAULT 1,
                  added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS orders
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER NOT NULL,
                  order_number TEXT UNIQUE NOT NULL,
                  total_amount REAL NOT NULL,
                  status TEXT DEFAULT 'pending',
                  payment_status TEXT DEFAULT 'unpaid',
                  shipping_address TEXT,
                  phone TEXT,
                  customer_name TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS order_items
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  order_id INTEGER NOT NULL,
                  product_id INTEGER NOT NULL,
                  product_name TEXT NOT NULL,
                  quantity INTEGER NOT NULL,
                  price REAL NOT NULL,
                  FOREIGN KEY (order_id) REFERENCES orders (id),
                  FOREIGN KEY (product_id) REFERENCES products (id))''')
    
    products = [
        ('Очищающий гель для лица', 'Нежный гель для ежедневного очищения', 850, 'Очищение', 'normal,oily,combination', 'https://www.letu.ru/common/img/pim/2025/01/EX_bcd7fa1c-4abd-4b27-ac53-5264b11f6cfb.jpg', 'Идеально подходит для ежедневного использования. Бережно очищает кожу, не нарушая ее природный баланс. Подходит для всех типов кожи.'),
        ('Увлажняющий крем', 'Интенсивное увлажнение на 24 часа', 1200, 'Увлажнение', 'normal,dry', 'https://shop.pharmamag.ru/18003-large_default/gidrafaz-na-uv-krem-spf-25-dlya-norm-sukh-40-ml-rennov.jpg', 'Глубоко увлажняет кожу, обеспечивая комфорт в течение всего дня. Содержит гиалуроновую кислоту и витамин E.'),
        ('Сыворотка с витамином C', 'Осветляет и выравнивает тон кожи', 1800, 'Осветление', 'all', 'https://skinphoria.ru/upload/iblock/79b/vsh81hpmqo7l1g24e8roqgkrxgwlxrp8.png', 'Мощная антиоксидантная сыворотка для сияния кожи. Уменьшает пигментацию и признаки старения.'),
        ('Крем против морщин', 'Антивозрастной уход', 2500, 'Антивозрастной', 'normal,dry', 'https://www.socolor.ru/files/socolor/reg_images/mb048800_002.jpeg', 'Инновационная формула с ретинолом и пептидами. Разглаживает морщины и улучшает упругость кожи.'),
        ('Маска для проблемной кожи', 'Успокаивает воспаления', 950, 'Лечение', 'oily,combination', 'https://ir.ozone.ru/s3/multimedia-1-i/7372458522.jpg', 'Глиняная маска с салициловой кислотой. Очищает поры и борется с воспалениями.'),
        ('Патчи под глаза', 'Уменьшают темные круги и отеки', 650, 'Уход за глазами', 'all', 'https://ir.ozone.ru/s3/multimedia-1-z/wc1000/7576444007.jpg', 'Гидрогелевые патчи с кофеином и гиалуроновой кислотой. Мгновенный эффект свежести.'),
        ('Тоник для лица', 'Восстанавливает pH баланс', 750, 'Очищение', 'all', 'https://ir.ozone.ru/s3/multimedia-1-1/wc1000/8033103181.jpg', 'Очищает и тонизирует кожу. Подготавливает кожу к нанесению последующих средств.'),
        ('Ночной крем', 'Интенсивное восстановление', 1600, 'Увлажнение', 'dry,normal', 'https://ir.ozone.ru/s3/multimedia-1-j/wc1000/8034475915.jpg', 'Богатая текстура для ночного ухода. Активно восстанавливает кожу во время сна.'),
        ('Солнцезащитный крем SPF 50', 'Защита от UV-лучей', 1100, 'Защита', 'all', 'https://ir.ozone.ru/s3/multimedia-1-k/wc1000/8157438272.jpg', 'Легкая формула с высокой степенью защиты. Не оставляет белых разводов.'),
        ('Пилинг-скатка', 'Глубокое очищение', 890, 'Очищение', 'oily,combination', 'https://ir.ozone.ru/s3/multimedia-v/w500/6842481331.jpg', 'Нежный пилинг для удаления омертвевших клеток. Подходит для чувствительной кожи.'),
        ('Бальзам для губ', 'Глубокое увлажнение', 450, 'Уход за губами', 'all', 'https://s.fstorage.cm.tdera.ru/img/f88b/ff/f43434f7e84d099a2a9066fa385d2678f5a8ae70.jpeg', 'Питательный бальзам с маслом ши и витамином E. Защищает губы от сухости.'),
        ('Мицеллярная вода', 'Бережное снятие макияжа', 680, 'Очищение', 'sensitive,normal', 'https://ir.ozone.ru/s3/multimedia-q/6542504366.jpg', 'Эффективно удаляет макияж и загрязнения. Не требует смывания водой.')
    ]
    
    c.execute('SELECT COUNT(*) FROM products')
    if c.fetchone()[0] == 0:
        c.executemany('INSERT INTO products (name, description, price, category, skin_type, image_url, full_description) VALUES (?, ?, ?, ?, ?, ?, ?)', products)
    
    conn.commit()
    conn.close()

init_db()

def get_db_connection():
    conn = sqlite3.connect('cosmetic.db', check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def generate_order_number():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f'ORDER-{timestamp}-{random_str}'

def send_order_email(user_email, order_data, order_items):
    """Тестовая функция - всегда сохраняет в файл"""
    try:
        body = f"""
Подтверждение заказа #{order_data['order_number']}

Уважаемый(ая) {order_data['customer_name']},

Ваш заказ успешно оформлен!

Детали заказа:
- Номер: {order_data['order_number']}
- Дата: {order_data['created_at']}
- Адрес: {order_data['shipping_address']}
- Телефон: {order_data['phone']}
- Сумма: {order_data['total_amount']} руб.

Товары:
"""
        
        for item in order_items:
            body += f"- {item['product_name']} x{item['quantity']} - {item['price'] * item['quantity']} руб.\n"
        
        body += f"""
Итого: {order_data['total_amount']} руб.

Статус: Ожидает обработки

Спасибо за покупку!
Beauty
"""

        filename = f"order_{order_data['order_number']}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(body)
        
        print(f"📄 Заказ сохранен в файл: {filename}")
        print(f"📧 Должен был отправиться на: {user_email}")
        print("=" * 50)
        print("СОДЕРЖИМОЕ ПИСЬМА:")
        print(body)
        print("=" * 50)
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

@app.route('/')
def index():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products LIMIT 6').fetchall()
    conn.close()
    return render_template('index.html', products=products)

@app.route('/products')
def products():
    conn = get_db_connection()
    products = conn.execute('SELECT * FROM products').fetchall()
    conn.close()
    return render_template('products.html', products=products)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    conn.close()
    
    if product is None:
        flash('Товар не найден')
        return redirect(url_for('index'))
    
    return render_template('product_detail.html', product=product)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        conn = get_db_connection()
        
        try:
            user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
            if user:
                flash('Пользователь с таким именем уже существует')
                return redirect(url_for('register'))
            
            user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
            if user:
                flash('Пользователь с таким email уже существует')
                return redirect(url_for('register'))
            
            hashed_password = generate_password_hash(password)
            conn.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
                        (username, email, hashed_password))
            conn.commit()
            flash('Регистрация успешна! Теперь войдите в систему.')
            return redirect(url_for('login'))
        finally:
            conn.close()
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        try:
            user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
            if user and check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['points'] = user['points']
                flash('Вход выполнен успешно!')
                return redirect(url_for('index'))
            else:
                flash('Неверное имя пользователя или пароль')
        finally:
            conn.close()
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли из системы')
    return redirect(url_for('index'))

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    try:
        user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        orders = conn.execute('SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC', 
                            (session['user_id'],)).fetchall()
        return render_template('profile.html', user=user, orders=orders)
    finally:
        conn.close()

@app.route('/save_quiz', methods=['POST'])
def save_quiz():
    if 'user_id' not in session:
        return jsonify({'error': 'Требуется авторизация'}), 401
    
    data = request.get_json()
    
    conn = get_db_connection()
    try:
        conn.execute('UPDATE users SET skin_type = ?, skin_problems = ?, budget = ?, points = points + 50 WHERE id = ?',
                    (data.get('skin_type'), data.get('skin_problems'), data.get('budget'), session['user_id']))
        
        user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        session['points'] = user['points']
        
        conn.commit()
        return jsonify({'success': True, 'points': session['points']})
    finally:
        conn.close()

@app.route('/recommendations')
def recommendations():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    try:
        user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        
        skin_type = user['skin_type'] or 'all'
        budget = user['budget'] or 'mid'
        
        query = 'SELECT * FROM products WHERE skin_type LIKE ?'
        params = [f'%{skin_type}%']
        
        if budget == 'budget':
            query += ' AND price <= 1000'
        elif budget == 'mid':
            query += ' AND price BETWEEN 1000 AND 3000'
        elif budget == 'premium':
            query += ' AND price > 3000'
        
        query += ' LIMIT 6'
        
        products = conn.execute(query, params).fetchall()
        return render_template('recommendations.html', products=products)
    finally:
        conn.close()

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    if 'user_id' not in session:
        return jsonify({'error': 'Требуется авторизация'}), 401
    
    data = request.get_json()
    product_id = data.get('product_id')
    quantity = data.get('quantity', 1)
    
    conn = get_db_connection()
    try:
        existing_item = conn.execute(
            'SELECT * FROM cart WHERE user_id = ? AND product_id = ?', 
            (session['user_id'], product_id)
        ).fetchone()
        
        if existing_item:
            conn.execute(
                'UPDATE cart SET quantity = quantity + ? WHERE user_id = ? AND product_id = ?',
                (quantity, session['user_id'], product_id)
            )
        else:
            conn.execute(
                'INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, ?)',
                (session['user_id'], product_id, quantity)
            )
        
        conn.commit()
        
        cart_count = conn.execute(
            'SELECT SUM(quantity) as total FROM cart WHERE user_id = ?', 
            (session['user_id'],)
        ).fetchone()['total'] or 0
        
        return jsonify({
            'success': True, 
            'message': 'Товар добавлен в корзину!',
            'cart_count': cart_count
        })
    finally:
        conn.close()

@app.route('/cart')
def cart():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    try:
        cart_items = conn.execute('''
            SELECT c.*, p.name, p.price, p.description, p.image_url 
            FROM cart c 
            JOIN products p ON c.product_id = p.id 
            WHERE c.user_id = ?
        ''', (session['user_id'],)).fetchall()
        
        total = sum(item['price'] * item['quantity'] for item in cart_items)
        return render_template('cart.html', cart_items=cart_items, total=total)
    finally:
        conn.close()

@app.route('/update_cart', methods=['POST'])
def update_cart():
    if 'user_id' not in session:
        return jsonify({'error': 'Требуется авторизация'}), 401
    
    data = request.get_json()
    item_id = data.get('item_id')
    quantity = data.get('quantity')
    
    conn = get_db_connection()
    try:
        if quantity <= 0:
            conn.execute('DELETE FROM cart WHERE id = ? AND user_id = ?', (item_id, session['user_id']))
        else:
            conn.execute('UPDATE cart SET quantity = ? WHERE id = ? AND user_id = ?', 
                        (quantity, item_id, session['user_id']))
        
        conn.commit()
        return jsonify({'success': True})
    finally:
        conn.close()

@app.route('/remove_from_cart/<int:item_id>')
def remove_from_cart(item_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    try:
        conn.execute('DELETE FROM cart WHERE id = ? AND user_id = ?', (item_id, session['user_id']))
        conn.commit()
        flash('Товар удален из корзины')
        return redirect(url_for('cart'))
    finally:
        conn.close()

@app.route('/remove_from_cart_ajax/<int:item_id>')
def remove_from_cart_ajax(item_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Требуется авторизация'}), 401
    
    conn = get_db_connection()
    try:
        conn.execute('DELETE FROM cart WHERE id = ? AND user_id = ?', (item_id, session['user_id']))
        
        cart_count = conn.execute(
            'SELECT SUM(quantity) as total FROM cart WHERE user_id = ?', 
            (session['user_id'],)
        ).fetchone()['total'] or 0
        
        conn.commit()
        return jsonify({'success': True, 'cart_count': cart_count})
    finally:
        conn.close()

@app.route('/get_cart_count')
def get_cart_count():
    if 'user_id' not in session:
        return jsonify({'cart_count': 0})
    
    conn = get_db_connection()
    try:
        cart_count = conn.execute(
            'SELECT SUM(quantity) as total FROM cart WHERE user_id = ?', 
            (session['user_id'],)
        ).fetchone()['total'] or 0
        return jsonify({'cart_count': cart_count})
    finally:
        conn.close()

@app.route('/add_points', methods=['POST'])
def add_points():
    if 'user_id' not in session:
        return jsonify({'error': 'Требуется авторизация'}), 401
    
    points_to_add = request.json.get('points', 10)
    
    conn = get_db_connection()
    try:
        conn.execute('UPDATE users SET points = points + ? WHERE id = ?', (points_to_add, session['user_id']))
        
        user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        session['points'] = user['points']
        
        conn.commit()
        return jsonify({'success': True, 'new_points': session['points']})
    finally:
        conn.close()

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    try:
        cart_items = conn.execute('''
            SELECT c.*, p.name, p.price, p.description, p.image_url 
            FROM cart c 
            JOIN products p ON c.product_id = p.id 
            WHERE c.user_id = ?
        ''', (session['user_id'],)).fetchall()
        
        if not cart_items:
            flash('Корзина пуста')
            return redirect(url_for('cart'))
        
        total = sum(item['price'] * item['quantity'] for item in cart_items)
        tax = total * PAYMENT_CONFIG['tax_rate']
        final_total = total + tax + PAYMENT_CONFIG['shipping_cost']
        
        if request.method == 'POST':
            customer_name = request.form['customer_name']
            shipping_address = request.form['shipping_address']
            phone = request.form['phone']
            
            order_number = generate_order_number()
            
            cursor = conn.execute('''
                INSERT INTO orders (user_id, order_number, total_amount, shipping_address, phone, customer_name)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (session['user_id'], order_number, final_total, shipping_address, phone, customer_name))

            order_id = cursor.lastrowid
            
            for item in cart_items:
                conn.execute('''
                    INSERT INTO order_items (order_id, product_id, product_name, quantity, price)
                    VALUES (?, ?, ?, ?, ?)
                ''', (order_id, item['product_id'], item['name'], item['quantity'], item['price']))
            
            
            conn.execute('DELETE FROM cart WHERE user_id = ?', (session['user_id'],))
            
            
            user = conn.execute('SELECT email FROM users WHERE id = ?', (session['user_id'],)).fetchone()
            
            
            order_data = {
                'order_number': order_number,
                'total_amount': final_total,
                'shipping_address': shipping_address,
                'phone': phone,
                'customer_name': customer_name,
                'status': 'Подтвержден',
                'created_at': datetime.now().strftime('%d.%m.%Y %H:%M')
            }

            order_items_data = []
            for item in cart_items:
                order_items_data.append({
                    'product_name': item['name'],
                    'quantity': item['quantity'],
                    'price': item['price']
                })
            
            conn.commit()
            
            
            email_sent = send_order_email(user['email'], order_data, order_items_data)
            
            if email_sent:
                flash(f'Заказ #{order_number} успешно оформлен! Письмо с подтверждением отправлено на вашу почту.')
            else:
                flash(f'Заказ #{order_number} успешно оформлен! Произошла ошибка при отправке email.')
            
            return redirect(url_for('order_success', order_number=order_number))
        
        return render_template('checkout.html', cart_items=cart_items, total=total, 
                             tax=tax, shipping_cost=PAYMENT_CONFIG['shipping_cost'], 
                             final_total=final_total)
    finally:
        conn.close()

@app.route('/order/success/<order_number>')
def order_success(order_number):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    try:
        order = conn.execute('''
            SELECT o.*, oi.product_name, oi.quantity, oi.price 
            FROM orders o 
            LEFT JOIN order_items oi ON o.id = oi.order_id 
            WHERE o.order_number = ? AND o.user_id = ?
        ''', (order_number, session['user_id'])).fetchall()
        
        if not order:
            flash('Заказ не найден')
            return redirect(url_for('index'))
        
        return render_template('order_success.html', order=order, order_number=order_number)
    finally:
        conn.close()

@app.route('/orders')
def orders():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    try:
        orders = conn.execute('''
            SELECT o.*, 
                   GROUP_CONCAT(oi.product_name) as product_names,
                   SUM(oi.quantity) as total_items
            FROM orders o 
            LEFT JOIN order_items oi ON o.id = oi.order_id 
            WHERE o.user_id = ?
            GROUP BY o.id
            ORDER BY o.created_at DESC
        ''', (session['user_id'],)).fetchall()
        
        return render_template('orders.html', orders=orders)
    finally:
        conn.close()

@app.route('/order/<order_number>')
def order_detail(order_number):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    try:
        order = conn.execute('''
            SELECT * FROM orders 
            WHERE order_number = ? AND user_id = ?
        ''', (order_number, session['user_id'])).fetchone()
        
        if not order:
            flash('Заказ не найден')
            return redirect(url_for('orders'))
        
        order_items = conn.execute('''
            SELECT oi.*, p.image_url 
            FROM order_items oi 
            LEFT JOIN products p ON oi.product_id = p.id 
            WHERE oi.order_id = ?
        ''', (order['id'],)).fetchall()
        
        return render_template('order_detail.html', order=order, order_items=order_items)
    finally:
        conn.close()

@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/terms')
def terms():
    return render_template('terms.html')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)