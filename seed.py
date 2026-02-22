"""
Seed script to populate database with sample data.
Run: python seed.py
"""
from app import create_app
from extensions import db, bcrypt
from models import User, Category, Product


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        # Create admin user
        if not User.query.filter_by(email='admin@shop.com').first():
            admin = User(
                email='admin@shop.com',
                password_hash=bcrypt.generate_password_hash('admin123').decode('utf-8'),
                first_name='Admin',
                last_name='User',
                role='admin'
            )
            db.session.add(admin)

        # Create sample customer
        if not User.query.filter_by(email='customer@shop.com').first():
            customer = User(
                email='customer@shop.com',
                password_hash=bcrypt.generate_password_hash('customer123').decode('utf-8'),
                first_name='John',
                last_name='Doe',
                phone='+1234567890',
                role='customer'
            )
            db.session.add(customer)

        # Create categories
        categories_data = [
            {'name': 'Electronics', 'slug': 'electronics', 'description': 'Electronic devices and gadgets'},
            {'name': 'Clothing', 'slug': 'clothing', 'description': 'Fashion and apparel'},
            {'name': 'Home & Garden', 'slug': 'home-garden', 'description': 'Home and garden products'},
            {'name': 'Books', 'slug': 'books', 'description': 'Books and literature'},
            {'name': 'Sports', 'slug': 'sports', 'description': 'Sports and outdoors'},
        ]
        for cat_data in categories_data:
            if not Category.query.filter_by(slug=cat_data['slug']).first():
                db.session.add(Category(**cat_data))

        db.session.commit()

        # Create sample products
        electronics = Category.query.filter_by(slug='electronics').first()
        clothing = Category.query.filter_by(slug='clothing').first()

        products_data = [
            {
                'name': 'Wireless Headphones', 'slug': 'wireless-headphones',
                'description': 'Premium wireless noise-canceling headphones with 30hr battery life.',
                'price': 199.99, 'compare_price': 249.99, 'sku': 'ELEC-001',
                'stock_quantity': 50, 'category_id': electronics.id,
                'is_featured': True, 'tags': ['audio', 'wireless', 'bluetooth'],
                'images': ['https://example.com/headphones.jpg']
            },
            {
                'name': 'Smartphone Pro', 'slug': 'smartphone-pro',
                'description': 'Latest flagship smartphone with 5G and 128GB storage.',
                'price': 899.99, 'sku': 'ELEC-002',
                'stock_quantity': 30, 'category_id': electronics.id,
                'is_featured': True, 'tags': ['phone', '5G', 'flagship'],
                'images': ['https://example.com/phone.jpg']
            },
            {
                'name': 'Classic T-Shirt', 'slug': 'classic-t-shirt',
                'description': '100% organic cotton t-shirt in various colors.',
                'price': 29.99, 'sku': 'CLO-001',
                'stock_quantity': 200, 'category_id': clothing.id,
                'tags': ['cotton', 'casual', 'organic'],
                'attributes': {'sizes': ['XS', 'S', 'M', 'L', 'XL'], 'colors': ['white', 'black', 'navy']},
                'images': ['https://example.com/tshirt.jpg']
            },
        ]

        for prod_data in products_data:
            if not Product.query.filter_by(sku=prod_data['sku']).first():
                db.session.add(Product(**prod_data))

        db.session.commit()
        print("✅ Seed data created successfully!")
        print("   Admin: admin@shop.com / admin123")
        print("   Customer: customer@shop.com / customer123")


if __name__ == '__main__':
    seed()
