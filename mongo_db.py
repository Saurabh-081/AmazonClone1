# Removed external dependencies
# Custom ObjectId implementation for mock MongoDB
import uuid

# Custom ObjectId class to replace the one from bson
class ObjectId:
    def __init__(self, id_str=None):
        if id_str is None:
            self.id = str(uuid.uuid4())
        else:
            self.id = id_str
    
    def __str__(self):
        return self.id
    
    def __repr__(self):
        return f"ObjectId('{self.id}')"
    
    def __eq__(self, other):
        if isinstance(other, ObjectId):
            return self.id == other.id
        return False
import logging
import os
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Mock MongoDB implementation for development without an actual MongoDB server
class MockMongoDB:
    def __init__(self):
        self.collections = {
            "users": [],
            "products": [],
            "categories": [],
            "reviews": [],
            "cart_items": [],
            "orders": []
        }
        self._id_counter = 1000

    def _get_collection(self, collection_name):
        if collection_name not in self.collections:
            self.collections[collection_name] = []
        return self.collections[collection_name]

    def _generate_id(self):
        self._id_counter += 1
        return ObjectId(str(uuid.uuid4()))  # Create a unique ObjectId
        
    def __getitem__(self, collection_name):
        return MockCollection(self, collection_name)
    
    def __getattr__(self, name):
        if name in self.collections:
            return MockCollection(self, name)
        raise AttributeError(f"'MockMongoDB' object has no attribute '{name}'")
        
    def list_collection_names(self):
        return list(self.collections.keys())

class MockCollection:
    def __init__(self, db, collection_name):
        self.db = db
        self.collection_name = collection_name
        
    def find_one(self, query):
        collection = self.db._get_collection(self.collection_name)
        for doc in collection:
            match = True
            for key, value in query.items():
                if key not in doc or doc[key] != value:
                    match = False
                    break
            if match:
                return doc
        return None
        
    def find(self, query=None):
        if query is None:
            query = {}
        collection = self.db._get_collection(self.collection_name)
        results = []
        for doc in collection:
            match = True
            for key, value in query.items():
                if key not in doc or doc[key] != value:
                    match = False
                    break
            if match:
                results.append(doc)
        return MockCursor(results)
        
    def insert_one(self, document):
        collection = self.db._get_collection(self.collection_name)
        if '_id' not in document:
            document['_id'] = self.db._generate_id()
        collection.append(document)
        return MockInsertResult(document['_id'])
        
    def update_one(self, query, update):
        collection = self.db._get_collection(self.collection_name)
        modified_count = 0
        for i, doc in enumerate(collection):
            match = True
            for key, value in query.items():
                if key not in doc or doc[key] != value:
                    match = False
                    break
            if match:
                for key, value in update.get('$set', {}).items():
                    collection[i][key] = value
                modified_count = 1
                break
        return MockUpdateResult(modified_count)
        
    def delete_one(self, query):
        collection = self.db._get_collection(self.collection_name)
        deleted_count = 0
        for i, doc in enumerate(collection):
            match = True
            for key, value in query.items():
                if key not in doc or doc[key] != value:
                    match = False
                    break
            if match:
                collection.pop(i)
                deleted_count = 1
                break
        return MockDeleteResult(deleted_count)
        
    def count_documents(self, query=None):
        if query is None:
            query = {}
        collection = self.db._get_collection(self.collection_name)
        count = 0
        for doc in collection:
            match = True
            for key, value in query.items():
                if key not in doc or doc[key] != value:
                    match = False
                    break
            if match:
                count += 1
        return count
        
    def aggregate(self, pipeline):
        # Basic implementation, doesn't support real aggregation
        collection = self.db._get_collection(self.collection_name)
        return collection

class MockCursor:
    def __init__(self, results):
        self.results = results
        
    def sort(self, sort_params):
        # We don't actually sort, just return self
        return self
        
    def skip(self, skip_count):
        if skip_count > 0:
            self.results = self.results[skip_count:]
        return self
        
    def limit(self, limit_count):
        if limit_count > 0:
            self.results = self.results[:limit_count]
        return self
        
    def __iter__(self):
        return iter(self.results)

class MockInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id

class MockUpdateResult:
    def __init__(self, modified_count):
        self.modified_count = modified_count

class MockDeleteResult:
    def __init__(self, deleted_count):
        self.deleted_count = deleted_count

# Initialize a global mock MongoDB instance
mock_db = MockMongoDB()

def get_db():
    """Get MongoDB connection (mock implementation)"""
    # We're using a mock implementation here
    return mock_db

def init_db():
    """Initialize database with collections and sample data"""
    # We'll return True as our mock DB is always initialized
    try:
        init_sample_data()
        return True
    except Exception as e:
        logging.error(f"Error initializing mock MongoDB: {e}")
        return False

def insert_document(collection, document):
    """Insert a document into a collection"""
    try:
        db = get_db()
        if db:
            result = db[collection].insert_one(document)
            return str(result.inserted_id)
    except Exception as e:
        logging.error(f"Error inserting document: {e}")
    return None

def find_document(collection, query):
    """Find a document in a collection"""
    try:
        db = get_db()
        if db:
            result = db[collection].find_one(query)
            return result
    except Exception as e:
        logging.error(f"Error finding document: {e}")
    return None

def find_documents(collection, query=None, sort=None, limit=0, skip=0):
    """Find documents in a collection"""
    try:
        db = get_db()
        if db:
            cursor = db[collection].find(query or {})
            if sort:
                cursor = cursor.sort(sort)
            if skip:
                cursor = cursor.skip(skip)
            if limit:
                cursor = cursor.limit(limit)
            return list(cursor)
    except Exception as e:
        logging.error(f"Error finding documents: {e}")
    return []

def update_document(collection, query, update):
    """Update a document in a collection"""
    try:
        db = get_db()
        if db:
            result = db[collection].update_one(query, {"$set": update})
            return result.modified_count
    except Exception as e:
        logging.error(f"Error updating document: {e}")
    return 0

def delete_document(collection, query):
    """Delete a document from a collection"""
    try:
        db = get_db()
        if db:
            result = db[collection].delete_one(query)
            return result.deleted_count
    except Exception as e:
        logging.error(f"Error deleting document: {e}")
    return 0

def object_id(id_str):
    """Convert string ID to ObjectId"""
    try:
        return ObjectId(id_str)
    except Exception as e:
        logging.error(f"Error converting to ObjectId: {e}")
    return None

def count_documents(collection, query=None):
    """Count documents in a collection"""
    try:
        db = get_db()
        if db:
            return db[collection].count_documents(query or {})
    except Exception as e:
        logging.error(f"Error counting documents: {e}")
    return 0

def aggregate(collection, pipeline):
    """Perform aggregation on a collection"""
    try:
        db = get_db()
        if db:
            return list(db[collection].aggregate(pipeline))
    except Exception as e:
        logging.error(f"Error performing aggregation: {e}")
    return []

# Initialize sample data for the e-commerce store
def init_sample_data():
    """Initialize sample data for the e-commerce store"""
    db = get_db()
    if not db:
        return False
        
    # Check if data already exists
    if db.categories.count_documents({}) > 0:
        return True  # Data already exists
        
    # Create categories
    categories = [
        {"name": "Electronics", "description": "Latest gadgets and electronic devices"},
        {"name": "Clothing", "description": "Fashion and apparel for all occasions"},
        {"name": "Home & Kitchen", "description": "Everything for your home and kitchen"},
        {"name": "Books", "description": "Books across all genres and formats"},
        {"name": "Toys & Games", "description": "Fun toys and games for all ages"},
        {"name": "Health & Beauty", "description": "Products for your health and beauty needs"},
        {"name": "Sports & Outdoors", "description": "Gear for sports and outdoor activities"},
        {"name": "Automotive", "description": "Parts and accessories for your vehicle"}
    ]
    
    category_ids = {}
    for category in categories:
        result = db.categories.insert_one(category)
        category_ids[category["name"]] = result.inserted_id
    
    # Create products based on reference image
    products = [
        {
            "name": "Premium Wireless Bluetooth Earbuds",
            "description": "High-quality wireless earbuds with noise cancellation and premium sound quality",
            "price": 89.99,
            "original_price": 129.99,
            "stock": 100,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2021/06/04/15/51/tws-6310234_960_720.jpg",
            "discount_percent": 30,
            "rating": 4.5,
            "review_count": 128,
            "featured": True
        },
        {
            "name": "Smart Watch with Heart Rate Monitor",
            "description": "Advanced smartwatch with health tracking features and fitness monitoring",
            "price": 129.99,
            "original_price": 159.99,
            "stock": 75,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2015/06/25/17/21/smart-watch-821557_960_720.jpg",
            "discount_percent": 15,
            "rating": 4.3,
            "review_count": 95,
            "featured": True
        },
        {
            "name": "Ultra HD 4K Smart TV (55-inch)",
            "description": "Crystal clear 4K resolution with smart features and streaming apps built-in",
            "price": 499.99,
            "original_price": 599.99,
            "stock": 30,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2015/02/07/20/58/tv-627876_960_720.jpg",
            "discount_percent": 16,
            "rating": 4.7,
            "review_count": 185,
            "featured": True
        },
        {
            "name": "Wireless Gaming Mouse",
            "description": "Precision gaming mouse with customizable buttons and RGB lighting",
            "price": 45.99,
            "original_price": 59.99,
            "stock": 120,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2013/07/12/18/20/computer-mouse-153280_960_720.png",
            "discount_percent": 25,
            "rating": 4.6,
            "review_count": 212,
            "featured": True
        },
        {
            "name": "Premium Smartphone with 108MP Camera",
            "description": "Latest smartphone with high-resolution camera and powerful processor",
            "price": 899.99,
            "original_price": 999.99,
            "stock": 50,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2016/11/29/12/30/android-1869510_960_720.jpg",
            "discount_percent": 10,
            "rating": 4.4,
            "review_count": 158,
            "featured": True
        },
        {
            "name": "Air Purifier for Home",
            "description": "HEPA filter air purifier for cleaner indoor air and allergy relief",
            "price": 179.99,
            "original_price": 229.99,
            "stock": 60,
            "category_id": category_ids["Home & Kitchen"],
            "image_url": "https://cdn.pixabay.com/photo/2017/04/04/17/26/air-purifier-2202016_960_720.jpg",
            "discount_percent": 20,
            "rating": 4.5,
            "review_count": 92,
            "featured": True
        },
        {
            "name": "Men's Casual Denim Jacket",
            "description": "Stylish denim jacket for casual wear with comfortable fit",
            "price": 59.99,
            "original_price": 69.99,
            "stock": 85,
            "category_id": category_ids["Clothing"],
            "image_url": "https://cdn.pixabay.com/photo/2017/08/06/12/52/man-2592524_960_720.jpg",
            "discount_percent": 12,
            "rating": 4.2,
            "review_count": 75,
            "featured": False
        },
        {
            "name": "Professional Chef's Knife Set",
            "description": "High-quality knife set for cooking enthusiasts with premium steel blades",
            "price": 149.99,
            "original_price": 179.99,
            "stock": 45,
            "category_id": category_ids["Home & Kitchen"],
            "image_url": "https://cdn.pixabay.com/photo/2016/11/19/15/03/cook-1839797_960_720.jpg",
            "discount_percent": 18,
            "rating": 4.8,
            "review_count": 116,
            "featured": False
        },
        {
            "name": "RGB Gaming Keyboard Mechanical",
            "description": "Professional gaming keyboard with customizable RGB lighting and mechanical keys",
            "price": 79.99,
            "original_price": 99.99,
            "stock": 65,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2016/03/27/19/43/keyboard-1283938_960_720.jpg",
            "discount_percent": 20,
            "rating": 4.6,
            "review_count": 142,
            "featured": True
        },
        {
            "name": "Professional Gaming Laptop",
            "description": "High-performance gaming laptop with RTX graphics and fast refresh rate display",
            "price": 1299.99,
            "original_price": 1499.99,
            "stock": 25,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2016/03/27/07/12/apple-1282241_960_720.jpg",
            "discount_percent": 15,
            "rating": 4.7,
            "review_count": 87,
            "featured": True
        },
        {
            "name": "Smart Home Security Camera",
            "description": "HD security camera with motion detection and night vision for home safety",
            "price": 59.99,
            "original_price": 79.99,
            "stock": 90,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2016/06/13/22/12/flash-1455285_960_720.jpg",
            "discount_percent": 25,
            "rating": 4.5,
            "review_count": 134,
            "featured": False
        },
        {
            "name": "Wireless Noise-Cancelling Headphones",
            "description": "Premium over-ear headphones with active noise cancellation and long battery life",
            "price": 199.99,
            "original_price": 249.99,
            "stock": 70,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2014/05/21/15/18/musician-349790_960_720.jpg",
            "discount_percent": 20,
            "rating": 4.8,
            "review_count": 201,
            "featured": True
        },
        {
            "name": "Modern Coffee Table",
            "description": "Elegant coffee table with modern design perfect for any living room",
            "price": 149.99,
            "original_price": 179.99,
            "stock": 35,
            "category_id": category_ids["Home & Kitchen"],
            "image_url": "https://cdn.pixabay.com/photo/2017/08/06/11/08/white-2591357_960_720.jpg",
            "discount_percent": 15,
            "rating": 4.3,
            "review_count": 67,
            "featured": False
        },
        {
            "name": "Digital Camera with 4K Video",
            "description": "High-resolution digital camera with 4K video recording capabilities",
            "price": 599.99,
            "original_price": 699.99,
            "stock": 40,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2014/08/29/14/53/camera-430006_960_720.jpg",
            "discount_percent": 15,
            "rating": 4.6,
            "review_count": 93,
            "featured": False
        },
        {
            "name": "Smart Home Assistant Speaker",
            "description": "Voice-controlled smart speaker with integrated virtual assistant",
            "price": 89.99,
            "original_price": 119.99,
            "stock": 85,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2019/01/11/03/58/voice-3925810_960_720.jpg",
            "discount_percent": 25,
            "rating": 4.5,
            "review_count": 176,
            "featured": True
        },
        {
            "name": "Fitness Tracker with Heart Rate Monitor",
            "description": "Sleek fitness band with activity tracking and heart rate monitoring",
            "price": 69.99,
            "original_price": 89.99,
            "stock": 110,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2020/08/05/13/03/eco-5465432_960_720.jpg",
            "discount_percent": 20,
            "rating": 4.4,
            "review_count": 152,
            "featured": False
        },
        {
            "name": "iPhone 15 Pro Max",
            "description": "Latest flagship smartphone with advanced camera system and A17 Pro chip",
            "price": 1099.99,
            "original_price": 1299.99,
            "stock": 50,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2016/12/09/11/33/smartphone-1894723_960_720.jpg",
            "discount_percent": 15,
            "rating": 4.9,
            "review_count": 342,
            "featured": True
        },
        {
            "name": "Samsung Galaxy S24 Ultra",
            "description": "Premium Android smartphone with S Pen support and 200MP camera",
            "price": 1199.99,
            "original_price": 1399.99,
            "stock": 45,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2017/08/11/14/19/mobile-phone-2631746_960_720.jpg",
            "discount_percent": 14,
            "rating": 4.8,
            "review_count": 287,
            "featured": True
        },
        {
            "name": "Sony WH-1000XM5 Headphones",
            "description": "Industry-leading noise cancelling headphones with crystal clear audio",
            "price": 349.99,
            "original_price": 399.99,
            "stock": 80,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2016/03/27/19/43/headphones-1283856_960_720.jpg",
            "discount_percent": 13,
            "rating": 4.8,
            "review_count": 312,
            "featured": True
        },
        {
            "name": "MacBook Pro 16-inch",
            "description": "Powerful laptop with M3 Pro chip and stunning Liquid Retina XDR display",
            "price": 2499.99,
            "original_price": 2699.99,
            "stock": 35,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2016/11/19/15/32/laptop-1839876_960_720.jpg",
            "discount_percent": 7,
            "rating": 4.9,
            "review_count": 176,
            "featured": True
        },
        {
            "name": "Nike Air Jordan Retro",
            "description": "Iconic basketball shoes with premium materials and signature style",
            "price": 189.99,
            "original_price": 219.99,
            "stock": 60,
            "category_id": category_ids["Clothing"],
            "image_url": "https://cdn.pixabay.com/photo/2016/11/19/18/06/feet-1840619_960_720.jpg",
            "discount_percent": 14,
            "rating": 4.7,
            "review_count": 245,
            "featured": True
        },
        {
            "name": "PlayStation 5 Console",
            "description": "Next-gen gaming console with ultra-high-speed SSD and 3D audio",
            "price": 499.99,
            "original_price": 549.99,
            "stock": 25,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2015/01/23/12/43/controller-609659_960_720.jpg",
            "discount_percent": 9,
            "rating": 4.8,
            "review_count": 387,
            "featured": True
        },
        {
            "name": "Dyson V12 Detect Slim",
            "description": "Powerful cordless vacuum with laser dust detection technology",
            "price": 649.99,
            "original_price": 749.99,
            "stock": 40,
            "category_id": category_ids["Home & Kitchen"],
            "image_url": "https://cdn.pixabay.com/photo/2023/01/23/13/37/vacuum-cleaner-7738636_960_720.jpg",
            "discount_percent": 13,
            "rating": 4.8,
            "review_count": 126,
            "featured": True
        },
        {
            "name": "LEGO Star Wars Millennium Falcon",
            "description": "Detailed building set with over 7,500 pieces and minifigures",
            "price": 849.99,
            "original_price": 899.99,
            "stock": 15,
            "category_id": category_ids["Toys & Games"],
            "image_url": "https://cdn.pixabay.com/photo/2017/11/29/16/32/star-wars-2986431_960_720.jpg",
            "discount_percent": 6,
            "rating": 4.9,
            "review_count": 105,
            "featured": False
        },
        {
            "name": "Kindle Paperwhite",
            "description": "Waterproof e-reader with a 6.8\" display and adjustable warm light",
            "price": 139.99,
            "original_price": 159.99,
            "stock": 85,
            "category_id": category_ids["Electronics"],
            "image_url": "https://cdn.pixabay.com/photo/2015/02/05/15/57/kindle-625072_960_720.jpg",
            "discount_percent": 13,
            "rating": 4.7,
            "review_count": 285,
            "featured": False
        }
    ]
    
    for product in products:
        db.products.insert_one(product)
    
    # Create a test user
    test_user = {
        "username": "testuser",
        "email": "test@example.com",
        "password_hash": "$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW",  # password123
        "first_name": "Test",
        "last_name": "User",
        "created_at": {"$date": {"$numberLong": "1649289600000"}}
    }
    
    db.users.insert_one(test_user)
    
    return True