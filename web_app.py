import sys
import uuid
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, session, url_for

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from Bookshop import BookshopSystem, StorageManager

app = Flask(__name__)
app.secret_key = 'change-this-secret-key-before-public-deployment'


def get_system():
    # Always reload the shared JSON file so website requests see desktop changes
    # after the desktop app saves its data.
    return BookshopSystem(StorageManager(str(BASE_DIR / 'bookshop_catalog.json')))


@app.context_processor
def inject_cart_count():
    cart = session.get('cart', {})
    return {'cart_count': sum(int(v) for v in cart.values())}


@app.route('/')
def index():
    system = get_system()
    q = request.args.get('q', '').strip()
    category = request.args.get('category', 'All')
    books = system.search_books(q, category)
    categories = system.get_categories()
    return render_template('index.html', books=books, categories=categories, q=q, category=category)


@app.route('/book/<isbn>')
def book_detail(isbn):
    system = get_system()
    try:
        book = next(b for b in system.search_books() if b.isbn == isbn)
    except StopIteration:
        flash('الكتاب غير موجود.', 'error')
        return redirect(url_for('index'))
    return render_template('book.html', book=book)


@app.post('/cart/add/<isbn>')
def add_to_cart(isbn):
    system = get_system()
    try:
        book = next(b for b in system.search_books() if b.isbn == isbn)
    except StopIteration:
        flash('الكتاب غير موجود.', 'error')
        return redirect(url_for('index'))
    qty = max(1, int(request.form.get('quantity', 1)))
    cart = session.get('cart', {})
    current = int(cart.get(isbn, 0))
    if current + qty > book.quantity:
        flash(f'المتاح من هذا الكتاب {book.quantity} نسخة فقط.', 'error')
    else:
        cart[isbn] = current + qty
        session['cart'] = cart
        flash('تمت إضافة الكتاب إلى السلة.', 'success')
    return redirect(request.referrer or url_for('index'))


@app.route('/cart')
def cart():
    system = get_system()
    cart_data = []
    total = 0.0
    for isbn, qty in session.get('cart', {}).items():
        try:
            book = next(b for b in system.search_books() if b.isbn == isbn)
        except StopIteration:
            continue
        subtotal = book.price * int(qty)
        cart_data.append({'book': book, 'quantity': int(qty), 'subtotal': subtotal})
        total += subtotal
    return render_template('cart.html', items=cart_data, total=total)


@app.post('/cart/update')
def update_cart():
    system = get_system()
    new_cart = {}
    for isbn, value in request.form.items():
        if not isbn.startswith('qty_'):
            continue
        book_id = isbn[4:]
        try:
            qty = max(0, int(value))
            book = next(b for b in system.search_books() if b.isbn == book_id)
            if qty > 0:
                new_cart[book_id] = min(qty, book.quantity)
        except (ValueError, StopIteration):
            continue
    session['cart'] = new_cart
    flash('تم تحديث السلة.', 'success')
    return redirect(url_for('cart'))


@app.post('/cart/clear')
def clear_cart():
    session['cart'] = {}
    return redirect(url_for('cart'))


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if request.method == 'GET':
        return render_template('checkout.html')
    name = request.form.get('name', '').strip()
    phone = request.form.get('phone', '').strip()
    address = request.form.get('address', '').strip()
    cart_items = [(isbn, int(qty)) for isbn, qty in session.get('cart', {}).items() if int(qty) > 0]
    if not name or not phone or not address or not cart_items:
        flash('اكتبي الاسم ورقم الهاتف والعنوان وتأكدي أن السلة بها كتب.', 'error')
        return redirect(url_for('checkout'))
    system = get_system()
    customer_id = 'WEB-' + uuid.uuid4().hex[:8].upper()
    try:
        system.register_customer(customer_id, name, f'{phone} | {address}')
        system.switch_role('Cashier', 'Website')
        order = system.checkout(customer_id, cart_items)
    except (ValueError, KeyError, PermissionError) as exc:
        flash(str(exc), 'error')
        return redirect(url_for('cart'))
    session['cart'] = {}
    return render_template('success.html', order=order)


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
