import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from extensions import db
from models import Order, OrderItem, Cart, CartItem, Product, Coupon, Address, User

orders_bp = Blueprint('orders', __name__)


def generate_order_number():
    return f"ORD-{uuid.uuid4().hex[:10].upper()}"


def admin_required():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    return user and user.role == 'admin'


@orders_bp.route('', methods=['POST'])
@jwt_required()
def create_order():
    """Create order from cart."""
    user_id = get_jwt_identity()
    data = request.get_json()

    cart = Cart.query.filter_by(user_id=user_id).first()
    if not cart or not cart.items:
        return jsonify({'error': 'Cart is empty'}), 400

    # Validate shipping address
    address_id = data.get('address_id')
    if address_id:
        address = Address.query.filter_by(id=address_id, user_id=user_id).first()
        if not address:
            return jsonify({'error': 'Address not found'}), 404
        shipping_address = address.to_dict()
    elif data.get('shipping_address'):
        shipping_address = data['shipping_address']
    else:
        return jsonify({'error': 'Shipping address required'}), 400

    # Check stock and calculate subtotal
    subtotal = 0
    for item in cart.items:
        product = Product.query.get(item.product_id)
        if product.stock_quantity < item.quantity:
            return jsonify({'error': f'Insufficient stock for {product.name}'}), 400
        subtotal += float(product.price) * item.quantity

    # Apply coupon
    discount_amount = 0
    coupon_code = data.get('coupon_code')
    if coupon_code:
        coupon = Coupon.query.filter_by(code=coupon_code, is_active=True).first()
        if not coupon:
            return jsonify({'error': 'Invalid coupon code'}), 400
        if coupon.expires_at and coupon.expires_at < datetime.utcnow():
            return jsonify({'error': 'Coupon has expired'}), 400
        if coupon.max_uses and coupon.used_count >= coupon.max_uses:
            return jsonify({'error': 'Coupon usage limit reached'}), 400
        if subtotal < float(coupon.min_order_amount):
            return jsonify({'error': f'Minimum order amount is {coupon.min_order_amount}'}), 400

        if coupon.type == 'percentage':
            discount_amount = subtotal * (float(coupon.value) / 100)
        else:
            discount_amount = min(float(coupon.value), subtotal)

        coupon.used_count += 1

    shipping_cost = data.get('shipping_cost', 0)
    tax_rate = data.get('tax_rate', 0)
    tax_amount = subtotal * (tax_rate / 100)
    total = subtotal + shipping_cost + tax_amount - discount_amount

    # Create order
    order = Order(
        user_id=user_id,
        order_number=generate_order_number(),
        status='pending',
        subtotal=subtotal,
        shipping_cost=shipping_cost,
        tax_amount=tax_amount,
        discount_amount=discount_amount,
        total=total,
        shipping_address=shipping_address,
        shipping_method=data.get('shipping_method'),
        payment_method=data.get('payment_method'),
        notes=data.get('notes'),
        coupon_code=coupon_code
    )
    db.session.add(order)
    db.session.flush()

    # Create order items and deduct stock
    for item in cart.items:
        product = Product.query.get(item.product_id)
        order_item = OrderItem(
            order_id=order.id,
            product_id=product.id,
            product_name=product.name,
            product_sku=product.sku,
            quantity=item.quantity,
            unit_price=product.price,
            total_price=float(product.price) * item.quantity
        )
        product.stock_quantity -= item.quantity
        db.session.add(order_item)

    # Clear cart
    CartItem.query.filter_by(cart_id=cart.id).delete()
    db.session.commit()

    return jsonify({'message': 'Order created successfully', 'order': order.to_dict()}), 201


@orders_bp.route('', methods=['GET'])
@jwt_required()
def list_orders():
    """List current user's orders."""
    user_id = get_jwt_identity()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    status = request.args.get('status')

    query = Order.query.filter_by(user_id=user_id)
    if status:
        query = query.filter_by(status=status)

    paginated = query.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'orders': [o.to_dict(include_items=False) for o in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages,
        'page': page
    })


@orders_bp.route('/<int:order_id>', methods=['GET'])
@jwt_required()
def get_order(order_id):
    """Get order details."""
    user_id = get_jwt_identity()
    order = Order.query.get_or_404(order_id)

    user = User.query.get(user_id)
    if order.user_id != user_id and user.role != 'admin':
        return jsonify({'error': 'Access denied'}), 403

    return jsonify(order.to_dict())


@orders_bp.route('/<int:order_id>/cancel', methods=['POST'])
@jwt_required()
def cancel_order(order_id):
    """Cancel an order."""
    user_id = get_jwt_identity()
    order = Order.query.get_or_404(order_id)

    if order.user_id != user_id:
        return jsonify({'error': 'Access denied'}), 403

    if order.status not in ['pending', 'confirmed']:
        return jsonify({'error': f'Cannot cancel order with status: {order.status}'}), 400

    # Restore stock
    for item in order.items:
        product = Product.query.get(item.product_id)
        if product:
            product.stock_quantity += item.quantity

    order.status = 'cancelled'
    db.session.commit()
    return jsonify({'message': 'Order cancelled', 'order': order.to_dict()})


@orders_bp.route('/<int:order_id>/status', methods=['PUT'])
@jwt_required()
def update_order_status(order_id):
    """Update order status (admin only)."""
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403

    order = Order.query.get_or_404(order_id)
    data = request.get_json()

    valid_statuses = ['pending', 'confirmed', 'processing', 'shipped', 'delivered', 'cancelled', 'refunded']
    new_status = data.get('status')
    if new_status not in valid_statuses:
        return jsonify({'error': f'Invalid status. Must be one of: {valid_statuses}'}), 400

    order.status = new_status
    if data.get('tracking_number'):
        order.tracking_number = data['tracking_number']
    if data.get('payment_status'):
        order.payment_status = data['payment_status']

    db.session.commit()
    return jsonify({'message': 'Order updated', 'order': order.to_dict()})


@orders_bp.route('/admin/all', methods=['GET'])
@jwt_required()
def list_all_orders():
    """List all orders (admin only)."""
    if not admin_required():
        return jsonify({'error': 'Admin access required'}), 403

    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    user_id = request.args.get('user_id', type=int)

    query = Order.query
    if status:
        query = query.filter_by(status=status)
    if user_id:
        query = query.filter_by(user_id=user_id)

    paginated = query.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        'orders': [o.to_dict(include_items=False) for o in paginated.items],
        'total': paginated.total,
        'pages': paginated.pages
    })
