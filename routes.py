from flask import render_template, redirect, url_for, request, flash, session, g, abort
from flask_login import login_user, logout_user, current_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from mongo_db import ObjectId
from datetime import datetime
import uuid
import logging

from mongo_db import (
    find_document, find_documents, insert_document, update_document,
    delete_document, count_documents, object_id
)
from forms import LoginForm, RegistrationForm, CheckoutForm, ReviewForm, SearchForm
import utils

# Home page
def index():
    # Get featured products (highest discount)
    featured_products = find_documents(
        'products', 
        sort=[('discount_percent', -1)], 
        limit=4
    )
    
    # Get latest products
    latest_products = find_documents(
        'products',
        sort=[('_id', -1)],
        limit=8
    )
    
    # Get categories for display
    categories = find_documents('categories')
    
    return render_template(
        'index.html',
        featured_products=featured_products,
        latest_products=latest_products,
        categories=categories
    )

# Products listing page
def products():
    page = request.args.get('page', 1, type=int)
    per_page = 12
    skip = (page - 1) * per_page
    
    # Filter by category if provided
    category_id = request.args.get('category_id')
    query = {}
    
    category_name = None
    if category_id:
        try:
            query['category_id'] = ObjectId(category_id)
            category = find_document('categories', {'_id': ObjectId(category_id)})
            if category:
                category_name = category.get('name')
        except:
            pass
    
    # Sort products
    sort_by = request.args.get('sort', 'name_asc')
    if sort_by == 'price_asc':
        sort = [('price', 1)]
    elif sort_by == 'price_desc':
        sort = [('price', -1)]
    elif sort_by == 'name_desc':
        sort = [('name', -1)]
    else:  # default name_asc
        sort = [('name', 1)]
    
    # Get products
    products = find_documents(
        'products',
        query=query,
        sort=sort,
        skip=skip,
        limit=per_page
    )
    
    # Count for pagination
    total_products = count_documents('products', query)
    total_pages = (total_products + per_page - 1) // per_page
    
    return render_template(
        'products.html',
        products=products,
        total_pages=total_pages,
        current_page=page,
        sort_by=sort_by,
        category_id=category_id,
        category_name=category_name
    )

# Product detail page
def product_detail(product_id):
    try:
        product = find_document('products', {'_id': ObjectId(product_id)})
        if not product:
            abort(404)
        
        # Get related products from same category
        related_products = find_documents(
            'products',
            {'category_id': product['category_id'], '_id': {'$ne': product['_id']}},
            limit=4
        )
        
        # Get product reviews
        reviews = find_documents('reviews', {'product_id': ObjectId(product_id)})
        
        # Check if user has purchased this product
        has_purchased = False
        if current_user.is_authenticated:
            # Check if user has any order with this product
            # In a real application, we would check order history
            has_purchased = True
        
        # Get category name
        category = find_document('categories', {'_id': product['category_id']})
        category_name = category.get('name') if category else 'Uncategorized'
        
        review_form = ReviewForm()
        
        return render_template(
            'product_detail.html',
            product=product,
            related_products=related_products,
            reviews=reviews,
            has_purchased=has_purchased,
            review_form=review_form,
            category_name=category_name
        )
    except Exception as e:
        logging.error(f"Error in product_detail: {e}")
        abort(404)

# Search products
def search():
    query = request.args.get('query', '')
    if not query:
        return redirect(url_for('products'))
    
    # Simple search implementation - in a real app we would use text indexes
    products = find_documents(
        'products',
        {'name': {'$regex': query, '$options': 'i'}}
    )
    
    return render_template(
        'search_results.html',
        products=products,
        query=query,
        total_results=len(products)
    )

# Shopping cart page
def cart():
    cart_items = []
    total = 0
    
    if current_user.is_authenticated:
        # Get cart items from MongoDB for logged in user
        items = find_documents('cart_items', {'user_id': current_user.id})
        
        for item in items:
            product = find_document('products', {'_id': item['product_id']})
            if product:
                cart_items.append({
                    'id': str(item['_id']),
                    'product_id': str(product['_id']),
                    'name': product['name'],
                    'price': product['price'],
                    'quantity': item['quantity'],
                    'image_url': product['image_url'],
                    'subtotal': product['price'] * item['quantity']
                })
                total += product['price'] * item['quantity']
    
    elif 'cart' in session:
        # Get cart items from session for guest users
        for item_id, quantity in session['cart'].items():
            product = find_document('products', {'_id': object_id(item_id)})
            if product:
                cart_items.append({
                    'id': item_id,
                    'product_id': item_id,
                    'name': product['name'],
                    'price': product['price'],
                    'quantity': quantity,
                    'image_url': product['image_url'],
                    'subtotal': product['price'] * quantity
                })
                total += product['price'] * quantity
    
    return render_template('cart.html', cart_items=cart_items, total=total)

# Add product to cart
def add_to_cart(product_id):
    try:
        product = find_document('products', {'_id': ObjectId(product_id)})
        if not product:
            flash('Product not found.', 'danger')
            return redirect(url_for('products'))
        
        quantity = int(request.form.get('quantity', 1))
        if quantity <= 0:
            quantity = 1
        
        if current_user.is_authenticated:
            # Add to MongoDB cart for logged in user
            existing_item = find_document(
                'cart_items', 
                {'user_id': current_user.id, 'product_id': ObjectId(product_id)}
            )
            
            if existing_item:
                # Update quantity if already in cart
                update_document(
                    'cart_items',
                    {'_id': existing_item['_id']},
                    {'quantity': existing_item['quantity'] + quantity}
                )
            else:
                # Add new item to cart
                insert_document('cart_items', {
                    'user_id': current_user.id,
                    'product_id': ObjectId(product_id),
                    'quantity': quantity,
                    'added_at': datetime.now()
                })
        else:
            # Add to session cart for guest users
            if 'cart' not in session:
                session['cart'] = {}
            
            # Update quantity if already in cart
            if product_id in session['cart']:
                session['cart'][product_id] += quantity
            else:
                session['cart'][product_id] = quantity
            
            session.modified = True
        
        flash(f'{product["name"]} added to your cart.', 'success')
        return redirect(url_for('cart'))
    
    except Exception as e:
        logging.error(f"Error in add_to_cart: {e}")
        flash('An error occurred while adding the product to cart.', 'danger')
        return redirect(url_for('products'))

# Update cart quantities
def update_cart():
    try:
        item_id = request.form.get('item_id')
        quantity = int(request.form.get('quantity', 1))
        
        if quantity <= 0:
            flash('Quantity must be at least 1.', 'warning')
            return redirect(url_for('cart'))
        
        if current_user.is_authenticated:
            # Update MongoDB cart for logged in user
            update_document(
                'cart_items',
                {'_id': ObjectId(item_id), 'user_id': current_user.id},
                {'quantity': quantity}
            )
        else:
            # Update session cart for guest users
            if 'cart' in session and item_id in session['cart']:
                session['cart'][item_id] = quantity
                session.modified = True
        
        return redirect(url_for('cart'))
    
    except Exception as e:
        logging.error(f"Error in update_cart: {e}")
        flash('An error occurred while updating the cart.', 'danger')
        return redirect(url_for('cart'))

# Remove item from cart
def remove_from_cart(product_id):
    try:
        if current_user.is_authenticated:
            # Remove from MongoDB cart for logged in user
            delete_document(
                'cart_items',
                {'user_id': current_user.id, 'product_id': ObjectId(product_id)}
            )
        else:
            # Remove from session cart for guest users
            if 'cart' in session and product_id in session['cart']:
                del session['cart'][product_id]
                session.modified = True
        
        flash('Item removed from cart.', 'success')
        return redirect(url_for('cart'))
    
    except Exception as e:
        logging.error(f"Error in remove_from_cart: {e}")
        flash('An error occurred while removing the item from cart.', 'danger')
        return redirect(url_for('cart'))

# Checkout page
def checkout():
    # Check if we have a direct product purchase (Buy Now)
    direct_product_id = request.args.get('product_id')
    direct_quantity = request.args.get('quantity', 1, type=int)
    
    if direct_product_id:
        # Buy Now functionality - process a single product
        product = find_document('products', {'_id': ObjectId(direct_product_id)})
        if not product:
            flash('Product not found.', 'danger')
            return redirect(url_for('products'))
    else:
        # Regular checkout from cart
        cart_count = utils.get_cart_count()
        if cart_count == 0:
            flash('Your cart is empty. Add some products before checkout.', 'info')
            return redirect(url_for('products'))
    
    form = CheckoutForm()
    
    if form.validate_on_submit():
        try:
            # Get cart items
            cart_items = []
            total = 0
            
            # Handle direct product purchase (Buy Now)
            if direct_product_id:
                product = find_document('products', {'_id': ObjectId(direct_product_id)})
                if product:
                    cart_items.append({
                        'product_id': str(product['_id']),
                        'name': product['name'],
                        'price': product['price'],
                        'quantity': direct_quantity,
                        'subtotal': product['price'] * direct_quantity
                    })
                    total = product['price'] * direct_quantity
            elif current_user.is_authenticated:
                items = find_documents('cart_items', {'user_id': current_user.id})
                for item in items:
                    product = find_document('products', {'_id': item['product_id']})
                    if product:
                        cart_items.append({
                            'product_id': str(product['_id']),
                            'name': product['name'],
                            'price': product['price'],
                            'quantity': item['quantity'],
                            'subtotal': product['price'] * item['quantity']
                        })
                        total += product['price'] * item['quantity']
            
            elif 'cart' in session:
                for item_id, quantity in session['cart'].items():
                    product = find_document('products', {'_id': object_id(item_id)})
                    if product:
                        cart_items.append({
                            'product_id': item_id,
                            'name': product['name'],
                            'price': product['price'],
                            'quantity': quantity,
                            'subtotal': product['price'] * quantity
                        })
                        total += product['price'] * quantity
            
            # Create order
            order = {
                'order_number': str(uuid.uuid4())[:8].upper(),
                'user_id': current_user.id if current_user.is_authenticated else None,
                'items': cart_items,
                'total': total,
                'status': 'pending',
                'shipping_address': {
                    'first_name': form.first_name.data,
                    'last_name': form.last_name.data,
                    'address': form.address.data,
                    'city': form.city.data,
                    'state': form.state.data,
                    'zip_code': form.zip_code.data
                },
                'payment_method': form.payment_method.data,
                'created_at': datetime.now()
            }
            
            order_id = insert_document('orders', order)
            
            # Clear cart after successful order
            if current_user.is_authenticated:
                delete_document('cart_items', {'user_id': current_user.id})
            else:
                session.pop('cart', None)
            
            flash('Your order has been placed successfully!', 'success')
            return redirect(url_for('confirmation', order_id=order_id))
        
        except Exception as e:
            logging.error(f"Error in checkout: {e}")
            flash('An error occurred during checkout. Please try again.', 'danger')
    
    # Calculate the total for the checkout page
    if direct_product_id:
        product = find_document('products', {'_id': ObjectId(direct_product_id)})
        if product:
            total = product['price'] * direct_quantity
        else:
            total = 0
            product = None
    else:
        total = utils.get_cart_total()
        product = None
        
    # Get cart items (only needed for regular checkout, not Buy Now)
    cart_items = []
    if not direct_product_id and current_user.is_authenticated:
        items = find_documents('cart_items', {'user_id': current_user.id})
        for item in items:
            product_data = find_document('products', {'_id': item['product_id']})
            if product_data:
                cart_items.append({
                    'product': product_data,
                    'quantity': item['quantity']
                })
    elif not direct_product_id and 'cart' in session:
        for item_id, quantity in session['cart'].items():
            product_data = find_document('products', {'_id': object_id(item_id)})
            if product_data:
                cart_items.append({
                    'product': product_data,
                    'quantity': quantity
                })
        
    return render_template('checkout.html', 
                          form=form, 
                          total=total, 
                          direct_purchase=direct_product_id is not None,
                          product=product,
                          direct_quantity=direct_quantity,
                          cart_items=cart_items)

# Order confirmation page
def confirmation(order_id):
    order = find_document('orders', {'_id': ObjectId(order_id)})
    if not order:
        abort(404)
    
    # Check if order belongs to current user (for authenticated users)
    if current_user.is_authenticated and order.get('user_id') != current_user.id:
        abort(403)
    
    return render_template('confirmation.html', order=order)

# User profile page
@login_required
def profile():
    # Get user's orders
    orders = find_documents(
        'orders',
        {'user_id': current_user.id},
        sort=[('created_at', -1)]
    )
    
    return render_template('profile.html', orders=orders)

# Login page
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = LoginForm()
    
    if form.validate_on_submit():
        user = find_document('users', {'email': form.email.data})
        
        if user and check_password_hash(user['password_hash'], form.password.data):
            # Create a user object for Flask-Login
            class UserObj:
                def __init__(self, id):
                    self.id = id
                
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
            
            user_obj = UserObj(str(user['_id']))
            login_user(user_obj, remember=form.remember.data)
            
            # Transfer session cart to user's cart if exists
            if 'cart' in session:
                for item_id, quantity in session['cart'].items():
                    try:
                        product = find_document('products', {'_id': object_id(item_id)})
                        if product:
                            existing_item = find_document(
                                'cart_items', 
                                {'user_id': current_user.id, 'product_id': object_id(item_id)}
                            )
                            
                            if existing_item:
                                # Update quantity if already in cart
                                update_document(
                                    'cart_items',
                                    {'_id': existing_item['_id']},
                                    {'quantity': existing_item['quantity'] + quantity}
                                )
                            else:
                                # Add new item to cart
                                insert_document('cart_items', {
                                    'user_id': current_user.id,
                                    'product_id': object_id(item_id),
                                    'quantity': quantity,
                                    'added_at': datetime.now()
                                })
                    except:
                        pass
                
                # Clear session cart
                session.pop('cart', None)
            
            # Redirect to next page or home
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            flash('Login successful!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Login failed. Please check your email and password.', 'danger')
    
    return render_template('login.html', form=form)

# Registration page
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = RegistrationForm()
    
    if form.validate_on_submit():
        # Check if username or email already exists
        if find_document('users', {'username': form.username.data}):
            flash('Username already exists. Please choose a different one.', 'danger')
            return render_template('register.html', form=form)
        
        if find_document('users', {'email': form.email.data}):
            flash('Email already registered. Please use a different one.', 'danger')
            return render_template('register.html', form=form)
        
        # Create new user
        user = {
            'username': form.username.data,
            'email': form.email.data,
            'password_hash': generate_password_hash(form.password.data),
            'created_at': datetime.now()
        }
        
        insert_document('users', user)
        
        flash('Registration successful! You can now log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html', form=form)

# Logout route
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# Add review to product
@login_required
def add_review(product_id):
    form = ReviewForm()
    
    if form.validate_on_submit():
        try:
            # Check if product exists
            product = find_document('products', {'_id': ObjectId(product_id)})
            if not product:
                flash('Product not found.', 'danger')
                return redirect(url_for('products'))
            
            # Check if user has already reviewed this product
            existing_review = find_document(
                'reviews',
                {'product_id': ObjectId(product_id), 'user_id': current_user.id}
            )
            
            if existing_review:
                # Update existing review
                update_document(
                    'reviews',
                    {'_id': existing_review['_id']},
                    {
                        'rating': int(form.rating.data),
                        'content': form.content.data,
                        'updated_at': datetime.now()
                    }
                )
                flash('Your review has been updated.', 'success')
            else:
                # Add new review
                review = {
                    'product_id': ObjectId(product_id),
                    'user_id': current_user.id,
                    'username': current_user.username,
                    'rating': int(form.rating.data),
                    'content': form.content.data,
                    'created_at': datetime.now()
                }
                
                insert_document('reviews', review)
                flash('Your review has been added.', 'success')
            
            return redirect(url_for('product_detail', product_id=product_id))
        
        except Exception as e:
            logging.error(f"Error in add_review: {e}")
            flash('An error occurred while adding your review.', 'danger')
    
    return redirect(url_for('product_detail', product_id=product_id))

# About Us page
def about():
    return render_template('about.html')

# Customer Service page
def customer_service():
    return render_template('customer_service.html')

# Payment Methods page
def payment_methods():
    return render_template('payment_methods.html')

# 404 error handler
def page_not_found(e):
    return render_template('404.html'), 404

# 500 error handler
def internal_server_error(e):
    return render_template('500.html', error=str(e)), 500