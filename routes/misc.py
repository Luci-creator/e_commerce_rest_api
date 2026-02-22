from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import Category, Coupon, Wishlist, Address, User

categories_bp = Blueprint('categories', __name__)
coupons_bp = Blueprint('coupons', __name__)
wishlist_bp = Blueprint('wishlist', __name__)
addresses_bp = Blueprint('addresses', __name__)


def admin_required():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    return user and user.role == 'admin'


# ---- CATEGORIES ----

@categories_bp.route('', methods=['GET'])
def list_categories():
    """List all active categories."""
    categories = Category.query.filter_by(is_active=True).all()
    return jsonify({'categories': [c.to_dict() for c in categories]})


@categories_bp.route('/<int:category_id>', methods=['GET'])
def get_category(category_id):
    category = Category.query.get_or_404(category_id)
    return jsonify(category.to_dict())


@categories_bp.route('', methods=['POST'])
@jwt_required()
def create_category():
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403

    data = request.get_json()
    if not data.get('name') or not data.get('slug'):
        return jsonify({'error': 'Name and slug are required'}), 400

    category = Category(
        name=data['name'],
        slug=data['slug'],
        description=data.get('description'),
        parent_id=data.get('parent_id'),
        image_url=data.get('image_url')
    )
    db.session.add(category)
    db.session.commit()
    return jsonify({'message': 'Category created', 'category': category.to_dict()}), 201


@categories_bp.route('/<int:category_id>', methods=['PUT'])
@jwt_required()
def update_category(category_id):
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403

    category = Category.query.get_or_404(category_id)
    data = request.get_json()

    for field in ['name', 'slug', 'description', 'parent_id', 'image_url', 'is_active']:
        if field in data:
            setattr(category, field, data[field])

    db.session.commit()
    return jsonify({'message': 'Category updated', 'category': category.to_dict()})


@categories_bp.route('/<int:category_id>', methods=['DELETE'])
@jwt_required()
def delete_category(category_id):
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403

    category = Category.query.get_or_404(category_id)
    category.is_active = False
    db.session.commit()
    return jsonify({'message': 'Category deactivated'})


# ---- COUPONS ----

@coupons_bp.route('/validate', methods=['POST'])
@jwt_required()
def validate_coupon():
    """Validate a coupon code."""
    from datetime import datetime
    data = request.get_json()
    code = data.get('code')

    coupon = Coupon.query.filter_by(code=code, is_active=True).first()
    if not coupon:
        return jsonify({'valid': False, 'error': 'Invalid coupon code'}), 400

    if coupon.expires_at and coupon.expires_at < datetime.utcnow():
        return jsonify({'valid': False, 'error': 'Coupon has expired'}), 400

    if coupon.max_uses and coupon.used_count >= coupon.max_uses:
        return jsonify({'valid': False, 'error': 'Coupon usage limit reached'}), 400

    return jsonify({'valid': True, 'coupon': coupon.to_dict()})


@coupons_bp.route('', methods=['GET'])
@jwt_required()
def list_coupons():
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403

    coupons = Coupon.query.all()
    return jsonify({'coupons': [c.to_dict() for c in coupons]})


@coupons_bp.route('', methods=['POST'])
@jwt_required()
def create_coupon():
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403

    data = request.get_json()
    required = ['code', 'type', 'value']
    if not all(k in data for k in required):
        return jsonify({'error': 'Missing required fields'}), 400

    if data['type'] not in ['percentage', 'fixed']:
        return jsonify({'error': 'Type must be percentage or fixed'}), 400

    from datetime import datetime
    expires_at = None
    if data.get('expires_at'):
        expires_at = datetime.fromisoformat(data['expires_at'])

    coupon = Coupon(
        code=data['code'].upper(),
        type=data['type'],
        value=data['value'],
        min_order_amount=data.get('min_order_amount', 0),
        max_uses=data.get('max_uses'),
        expires_at=expires_at
    )
    db.session.add(coupon)
    db.session.commit()
    return jsonify({'message': 'Coupon created', 'coupon': coupon.to_dict()}), 201


@coupons_bp.route('/<int:coupon_id>', methods=['DELETE'])
@jwt_required()
def delete_coupon(coupon_id):
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403

    coupon = Coupon.query.get_or_404(coupon_id)
    coupon.is_active = False
    db.session.commit()
    return jsonify({'message': 'Coupon deactivated'})


# ---- WISHLIST ----

@wishlist_bp.route('', methods=['GET'])
@jwt_required()
def get_wishlist():
    user_id = get_jwt_identity()
    items = Wishlist.query.filter_by(user_id=user_id).all()
    return jsonify({'wishlist': [i.to_dict() for i in items]})


@wishlist_bp.route('', methods=['POST'])
@jwt_required()
def add_to_wishlist():
    user_id = get_jwt_identity()
    data = request.get_json()
    product_id = data.get('product_id')

    if not product_id:
        return jsonify({'error': 'Product ID required'}), 400

    existing = Wishlist.query.filter_by(user_id=user_id, product_id=product_id).first()
    if existing:
        return jsonify({'error': 'Product already in wishlist'}), 409

    item = Wishlist(user_id=user_id, product_id=product_id)
    db.session.add(item)
    db.session.commit()
    return jsonify({'message': 'Added to wishlist', 'item': item.to_dict()}), 201


@wishlist_bp.route('/<int:item_id>', methods=['DELETE'])
@jwt_required()
def remove_from_wishlist(item_id):
    user_id = get_jwt_identity()
    item = Wishlist.query.filter_by(id=item_id, user_id=user_id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    return jsonify({'message': 'Removed from wishlist'})


# ---- ADDRESSES ----

@addresses_bp.route('', methods=['GET'])
@jwt_required()
def list_addresses():
    user_id = get_jwt_identity()
    addresses = Address.query.filter_by(user_id=user_id).all()
    return jsonify({'addresses': [a.to_dict() for a in addresses]})


@addresses_bp.route('', methods=['POST'])
@jwt_required()
def add_address():
    user_id = get_jwt_identity()
    data = request.get_json()

    required = ['street', 'city', 'state', 'country', 'postal_code']
    if not all(k in data for k in required):
        return jsonify({'error': 'Missing required address fields'}), 400

    # If set as default, unset others
    if data.get('is_default'):
        Address.query.filter_by(user_id=user_id).update({'is_default': False})

    address = Address(
        user_id=user_id,
        label=data.get('label', 'home'),
        street=data['street'],
        city=data['city'],
        state=data['state'],
        country=data['country'],
        postal_code=data['postal_code'],
        is_default=data.get('is_default', False)
    )
    db.session.add(address)
    db.session.commit()
    return jsonify({'message': 'Address added', 'address': address.to_dict()}), 201


@addresses_bp.route('/<int:address_id>', methods=['PUT'])
@jwt_required()
def update_address(address_id):
    user_id = get_jwt_identity()
    address = Address.query.filter_by(id=address_id, user_id=user_id).first_or_404()
    data = request.get_json()

    if data.get('is_default'):
        Address.query.filter_by(user_id=user_id).update({'is_default': False})

    for field in ['label', 'street', 'city', 'state', 'country', 'postal_code', 'is_default']:
        if field in data:
            setattr(address, field, data[field])

    db.session.commit()
    return jsonify({'message': 'Address updated', 'address': address.to_dict()})


@addresses_bp.route('/<int:address_id>', methods=['DELETE'])
@jwt_required()
def delete_address(address_id):
    user_id = get_jwt_identity()
    address = Address.query.filter_by(id=address_id, user_id=user_id).first_or_404()
    db.session.delete(address)
    db.session.commit()
    return jsonify({'message': 'Address deleted'})
