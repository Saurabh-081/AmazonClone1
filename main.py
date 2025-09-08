import os
import logging
from flask import Flask, request, g
from flask_login import LoginManager
# Using our custom ObjectId implementation
from mongo_db import ObjectId
from forms import SearchForm
from mongo_db import find_document, find_documents, init_db

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Create Flask application
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SESSION_SECRET', 'your-secret-key')

# Initialize MongoDB
init_db()

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# Create a user class for Flask-Login
class User:
    def __init__(self, user_data):
        self.id = str(user_data['_id'])
        self.username = user_data.get('username', '')
        self.email = user_data.get('email', '')
        self.cart_items = []  # Will be populated in before_request

    def get_id(self):
        return self.id
    
    @property
    def is_authenticated(self):
        return True
    
    @property
    def is_active(self):
        return True
    
    @property
    def is_anonymous(self):
        return False

# User loader callback for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    user_data = find_document('users', {'_id': ObjectId(user_id)})
    if user_data:
        return User(user_data)
    return None

# Create context processor for global template variables
@app.context_processor
def inject_globals():
    from utils import get_cart_count, get_cart_total
    search_form = SearchForm()
    return dict(
        search_form=search_form,
        get_cart_count=get_cart_count,
        get_cart_total=get_cart_total
    )

# Set up before_request to preload some data
@app.before_request
def before_request():
    # Skip for static files
    if request.endpoint == 'static':
        return
    
    # Get categories for navbar
    g.categories = find_documents('categories')

# Import routes after app is created to avoid circular imports
from routes import (
    index, products, product_detail, search, cart, add_to_cart, update_cart, 
    remove_from_cart, checkout, confirmation, profile, login, register, logout, 
    add_review, about, customer_service, payment_methods, page_not_found, 
    internal_server_error
)

# Register route functions
app.add_url_rule('/', view_func=index)
app.add_url_rule('/products', view_func=products)
app.add_url_rule('/product/<product_id>', view_func=product_detail)
app.add_url_rule('/search', view_func=search)
app.add_url_rule('/cart', view_func=cart)
app.add_url_rule('/add-to-cart/<product_id>', view_func=add_to_cart, methods=['POST'])
app.add_url_rule('/update-cart', view_func=update_cart, methods=['POST'])
app.add_url_rule('/remove-from-cart/<product_id>', view_func=remove_from_cart)
app.add_url_rule('/checkout', view_func=checkout, methods=['GET', 'POST'])
app.add_url_rule('/confirmation/<order_id>', view_func=confirmation)
app.add_url_rule('/profile', view_func=profile)
app.add_url_rule('/login', view_func=login, methods=['GET', 'POST'])
app.add_url_rule('/register', view_func=register, methods=['GET', 'POST'])
app.add_url_rule('/logout', view_func=logout)
app.add_url_rule('/add-review/<product_id>', view_func=add_review, methods=['POST'])
app.add_url_rule('/about', view_func=about)
app.add_url_rule('/customer-service', view_func=customer_service)
app.add_url_rule('/payment-methods', view_func=payment_methods)

# Register error handlers
app.register_error_handler(404, page_not_found)
app.register_error_handler(500, internal_server_error)

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))  # Use Render’s PORT if available, otherwise 5000
    app.run(host="0.0.0.0", port=port)
