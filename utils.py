from flask_login import current_user
from flask import session
from mongo_db import find_document, find_documents, object_id

def get_cart_total():
    """Calculate the total cost of items in the cart"""
    total = 0
    
    if current_user.is_authenticated:
        # Get cart items from MongoDB for logged in user
        items = find_documents('cart_items', {'user_id': current_user.id})
        
        for item in items:
            product = find_document('products', {'_id': item['product_id']})
            if product:
                total += product['price'] * item['quantity']
    
    elif 'cart' in session:
        # Get cart items from session for guest users
        for item_id, quantity in session['cart'].items():
            product = find_document('products', {'_id': object_id(item_id)})
            if product:
                total += product['price'] * quantity
    
    return total

def get_cart_count():
    """Get the total number of items in the cart"""
    count = 0
    
    if current_user.is_authenticated:
        # Get cart items from MongoDB for logged in user
        items = find_documents('cart_items', {'user_id': current_user.id})
        
        for item in items:
            count += item['quantity']
    
    elif 'cart' in session:
        # Get cart items from session for guest users
        for quantity in session['cart'].values():
            count += quantity
    
    return count