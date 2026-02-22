from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import Product, Category, Review, User
from sqlalchemy import or_

products_bp = Blueprint('products', __name__)


def admin_required():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    return user and user.role == 'admin'


@products_bp.route('', methods=['GET'])
def list_products():
    """List products with filtering, search, and pagination."""
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)
    category_id = request.args.get('category_id', type=int)
    search = request.args.get('search')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    featured = request.args.get('featured', type=bool)
    sort_by = request.args.get('sort_by', 'created_at')  # price, name, created_at
    order = request.args.get('order', 'desc')

    query = Product.query.filter_by(is_active=True)

    if category_id:
        query = query.filter_by(category_id=category_id)
    if search:
        query = query.filter(or_(
            Product.name.ilike(f'%{search}%'),
            Product.description.ilike(f'%{search}%'),
            Product.sku.ilike(f'%{search}%')
        ))
    if min_price is not None:
        query = query.filter(Product.price >= min_price)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)
    if featured:
        query = query.filter_by(is_featured=True)

    sort_col = getattr(Product, sort_by, Product.created_at)
    query = query.order_by(sort_col.desc() if order == 'desc' else sort_col.asc())

    paginated = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        'products': [p.to_dict() for p in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
        'page': page,
        'per_page': per_page
    })


@products_bp.route('/<int:product_id>', methods=['GET'])
def get_product(product_id):
    """Get single product with reviews."""
    product = Product.query.get_or_404(product_id)
    return jsonify(product.to_dict(include_reviews=True))


@products_bp.route('/<slug>', methods=['GET'])
def get_product_by_slug(slug):
    """Get product by slug."""
    product = Product.query.filter_by(slug=slug, is_active=True).first_or_404()
    return jsonify(product.to_dict(include_reviews=True))


@products_bp.route('', methods=['POST'])
@jwt_required()
def create_product():
    """Create a new product (admin only)."""
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403

    data = request.get_json()
    required = ['name', 'slug', 'price', 'sku', 'category_id']
    if not all(k in data for k in required):
        return jsonify({'error': 'Missing required fields'}), 400

    if Product.query.filter_by(sku=data['sku']).first():
        return jsonify({'error': 'SKU already exists'}), 409

    product = Product(
        name=data['name'],
        slug=data['slug'],
        description=data.get('description'),
        price=data['price'],
        compare_price=data.get('compare_price'),
        sku=data['sku'],
        category_id=data['category_id'],
        stock_quantity=data.get('stock_quantity', 0),
        weight=data.get('weight'),
        is_featured=data.get('is_featured', False),
        images=data.get('images', []),
        tags=data.get('tags', []),
        attributes=data.get('attributes', {})
    )
    db.session.add(product)
    db.session.commit()
    return jsonify({'message': 'Product created', 'product': product.to_dict()}), 201


@products_bp.route('/<int:product_id>', methods=['PUT'])
@jwt_required()
def update_product(product_id):
    """Update a product (admin only)."""
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403

    product = Product.query.get_or_404(product_id)
    data = request.get_json()

    updatable = ['name', 'slug', 'description', 'price', 'compare_price',
                 'stock_quantity', 'weight', 'is_active', 'is_featured',
                 'images', 'tags', 'attributes', 'category_id']
    for field in updatable:
        if field in data:
            setattr(product, field, data[field])

    db.session.commit()
    return jsonify({'message': 'Product updated', 'product': product.to_dict()})


@products_bp.route('/<int:product_id>', methods=['DELETE'])
@jwt_required()
def delete_product(product_id):
    """Soft delete a product (admin only)."""
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403

    product = Product.query.get_or_404(product_id)
    product.is_active = False
    db.session.commit()
    return jsonify({'message': 'Product deactivated'})


@products_bp.route('/<int:product_id>/reviews', methods=['POST'])
@jwt_required()
def add_review(product_id):
    """Add a review to a product."""
    user_id = get_jwt_identity()
    data = request.get_json()

    if not data.get('rating') or not (1 <= int(data['rating']) <= 5):
        return jsonify({'error': 'Rating must be between 1 and 5'}), 400

    existing = Review.query.filter_by(user_id=user_id, product_id=product_id).first()
    if existing:
        return jsonify({'error': 'You have already reviewed this product'}), 409

    review = Review(
        user_id=user_id,
        product_id=product_id,
        rating=data['rating'],
        title=data.get('title'),
        body=data.get('body')
    )
    db.session.add(review)
    db.session.commit()
    return jsonify({'message': 'Review added', 'review': review.to_dict()}), 201


@products_bp.route('/<int:product_id>/reviews', methods=['GET'])
def get_reviews(product_id):
    """Get reviews for a product."""
    reviews = Review.query.filter_by(product_id=product_id).all()
    return jsonify({'reviews': [r.to_dict() for r in reviews]})
