from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import Cart, CartItem, Product

cart_bp = Blueprint('cart', __name__)


def get_or_create_cart(user_id):
    cart = Cart.query.filter_by(user_id=user_id).first()
    if not cart:
        cart = Cart(user_id=user_id)
        db.session.add(cart)
        db.session.commit()
    return cart


@cart_bp.route('', methods=['GET'])
@jwt_required()
def get_cart():
    """Get current user's cart."""
    user_id = get_jwt_identity()
    cart = get_or_create_cart(user_id)
    return jsonify(cart.to_dict())


@cart_bp.route('/items', methods=['POST'])
@jwt_required()
def add_to_cart():
    """Add item to cart."""
    user_id = get_jwt_identity()
    data = request.get_json()

    product_id = data.get('product_id')
    quantity = data.get('quantity', 1)

    if not product_id:
        return jsonify({'error': 'Product ID required'}), 400

    product = Product.query.get_or_404(product_id)
    if not product.is_active:
        return jsonify({'error': 'Product is not available'}), 400

    if product.stock_quantity < quantity:
        return jsonify({'error': f'Only {product.stock_quantity} items in stock'}), 400

    cart = get_or_create_cart(user_id)
    existing_item = CartItem.query.filter_by(cart_id=cart.id, product_id=product_id).first()

    if existing_item:
        new_qty = existing_item.quantity + quantity
        if product.stock_quantity < new_qty:
            return jsonify({'error': f'Only {product.stock_quantity} items in stock'}), 400
        existing_item.quantity = new_qty
    else:
        item = CartItem(cart_id=cart.id, product_id=product_id, quantity=quantity)
        db.session.add(item)

    db.session.commit()
    return jsonify({'message': 'Item added to cart', 'cart': cart.to_dict()})


@cart_bp.route('/items/<int:item_id>', methods=['PUT'])
@jwt_required()
def update_cart_item(item_id):
    """Update cart item quantity."""
    user_id = get_jwt_identity()
    cart = get_or_create_cart(user_id)
    item = CartItem.query.filter_by(id=item_id, cart_id=cart.id).first_or_404()

    data = request.get_json()
    quantity = data.get('quantity')

    if quantity is None or quantity < 1:
        return jsonify({'error': 'Quantity must be at least 1'}), 400

    if item.product.stock_quantity < quantity:
        return jsonify({'error': f'Only {item.product.stock_quantity} items in stock'}), 400

    item.quantity = quantity
    db.session.commit()
    return jsonify({'message': 'Cart updated', 'cart': cart.to_dict()})


@cart_bp.route('/items/<int:item_id>', methods=['DELETE'])
@jwt_required()
def remove_from_cart(item_id):
    """Remove item from cart."""
    user_id = get_jwt_identity()
    cart = get_or_create_cart(user_id)
    item = CartItem.query.filter_by(id=item_id, cart_id=cart.id).first_or_404()

    db.session.delete(item)
    db.session.commit()
    return jsonify({'message': 'Item removed', 'cart': cart.to_dict()})


@cart_bp.route('/clear', methods=['DELETE'])
@jwt_required()
def clear_cart():
    """Clear all items from cart."""
    user_id = get_jwt_identity()
    cart = get_or_create_cart(user_id)

    CartItem.query.filter_by(cart_id=cart.id).delete()
    db.session.commit()
    return jsonify({'message': 'Cart cleared'})
