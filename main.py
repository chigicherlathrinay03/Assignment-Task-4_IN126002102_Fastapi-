from fastapi import FastAPI, Query, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List

app = FastAPI()

# -------------------------
# Data storage (in-memory)
# -------------------------
products = [
    {"id": 1, "name": "Wireless Mouse", "price": 499, "category": "Electronics", "in_stock": True},
    {"id": 2, "name": "Notebook", "price": 99, "category": "Stationery", "in_stock": True},
    {"id": 3, "name": "USB Hub", "price": 799, "category": "Electronics", "in_stock": False},
    {"id": 4, "name": "Pen Set", "price": 49, "category": "Stationery", "in_stock": True},
]

feedback_list = []
orders = []
cart = []

# -------------------------
# Models
# -------------------------
from pydantic import BaseModel

class CheckoutRequest(BaseModel):
    customer_name: str
    delivery_address: str

class Product(BaseModel):
    name: str
    price: int
    category: str
    in_stock: bool = True


class CustomerFeedback(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=100)
    product_id: int = Field(..., gt=0)
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=300)


class OrderItem(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0, le=50)


class BulkOrder(BaseModel):
    company_name: str = Field(..., min_length=2)
    contact_email: str = Field(..., min_length=5)
    items: List[OrderItem] = Field(..., min_items=1)


# -------------------------
# Basic routes
# -------------------------
@app.get("/")
def home():
    return {"message": "Welcome to Product API"}


# -------------------------
# GET all products
# -------------------------
@app.get("/products")
def get_products():
    return products


# -------------------------
# GET product by id
# -------------------------
@app.get("/products/{product_id}")
def get_product(product_id: int):
    for p in products:
        if p["id"] == product_id:
            return p
    return {"error": "Product not found"}


# -------------------------
# Filter products
# -------------------------
@app.get("/products/filter")
def filter_products(
    category: Optional[str] = Query(None),
    max_price: Optional[int] = Query(None),
    min_price: Optional[int] = Query(None)
):
    result = products

    if category:
        result = [p for p in result if p["category"] == category]

    if max_price:
        result = [p for p in result if p["price"] <= max_price]

    if min_price:
        result = [p for p in result if p["price"] >= min_price]

    return result


# -------------------------
# Get only name and price
# -------------------------
@app.get("/products/{product_id}/price")
def get_product_price(product_id: int):
    for p in products:
        if p["id"] == product_id:
            return {"name": p["name"], "price": p["price"]}
    return {"error": "Product not found"}


# -------------------------
# Add product (duplicate check)
# -------------------------
@app.post("/products")
def add_product(product: Product):

    for p in products:
        if p["name"].lower() == product.name.lower():
            raise HTTPException(status_code=400, detail="Product with this name already exists")

    new_product = {
        "id": len(products) + 1,
        "name": product.name,
        "price": product.price,
        "category": product.category,
        "in_stock": product.in_stock
    }

    products.append(new_product)

    return {"message": "Product added", "product": new_product}


# -------------------------
# Feedback system
# -------------------------
@app.post("/feedback")
def submit_feedback(data: CustomerFeedback):
    feedback_list.append(data.dict())

    return {
        "message": "Feedback submitted successfully",
        "feedback": data.dict(),
        "total_feedback": len(feedback_list)
    }



# -------------------------
# Products summary
# -------------------------
@app.get("/products/summary")
def product_summary():

    in_stock = [p for p in products if p["in_stock"]]
    out_stock = [p for p in products if not p["in_stock"]]

    expensive = max(products, key=lambda p: p["price"])
    cheapest = min(products, key=lambda p: p["price"])

    categories = list(set(p["category"] for p in products))

    return {
        "total_products": len(products),
        "in_stock_count": len(in_stock),
        "out_of_stock_count": len(out_stock),
        "most_expensive": {"name": expensive["name"], "price": expensive["price"]},
        "cheapest": {"name": cheapest["name"], "price": cheapest["price"]},
        "categories": categories
    }


# -------------------------
# Bulk order
# -------------------------
@app.post("/orders/bulk")
def place_bulk_order(order: BulkOrder):

    confirmed = []
    failed = []
    grand_total = 0

    for item in order.items:

        product = next((p for p in products if p["id"] == item.product_id), None)

        if not product:
            failed.append({
                "product_id": item.product_id,
                "reason": "Product not found"
            })

        elif not product["in_stock"]:
            failed.append({
                "product_id": item.product_id,
                "reason": f"{product['name']} is out of stock"
            })

        else:
            subtotal = product["price"] * item.quantity
            grand_total += subtotal

            confirmed.append({
                "product": product["name"],
                "qty": item.quantity,
                "subtotal": subtotal
            })

    return {
        "company": order.company_name,
        "confirmed": confirmed,
        "failed": failed,
        "grand_total": grand_total
    }


@app.post("/orders")
def place_order(product_id: int, quantity: int):

    product = next((p for p in products if p["id"] == product_id), None)

    if not product:
        return {"error": "Product not found"}

    order_id = len(orders) + 1

    order = {
        "order_id": order_id,
        "product_id": product_id,
        "quantity": quantity,
        "status": "pending"
    }

    orders.append(order)

    return {"message": "Order placed", "order": order}


# -------------------------
# Get order by id
# -------------------------
@app.get("/orders/{order_id}")
def get_order(order_id: int):

    for order in orders:
        if order["order_id"] == order_id:
            return {"order": order}

    return {"error": "Order not found"}


# -------------------------
# Confirm order
# -------------------------
@app.patch("/orders/{order_id}/confirm")
def confirm_order(order_id: int):

    for order in orders:
        if order["order_id"] == order_id:
            order["status"] = "confirmed"

            return {
                "message": "Order confirmed",
                "order": order
            }

    return {"error": "Order not found"}
def find_product(product_id: int):
    for product in products:
        if product["id"] == product_id:
            return product
    return None

from fastapi import Response, status

@app.delete("/products/{product_id}")
def delete_product(product_id: int, response: Response):
    product = find_product(product_id)

    if not product:
        response.status_code = status.HTTP_404_NOT_FOUND
        return {"error": "Product not found"}

    products.remove(product)

    return {"message": f"Product '{product['name']}' deleted"}


@app.get("/products")
def get_products():
    return {"products": products}


@app.get("/products-audit")
def product_audit():
    in_stock_list = [p for p in products if p["in_stock"]]
    out_stock_list = [p for p in products if not p["in_stock"]]

    stock_value = sum(p["price"] * 10 for p in in_stock_list)

    priciest = max(products, key=lambda p: p["price"])

    return {
        "total_products": len(products),
        "in_stock_count": len(in_stock_list),
        "out_of_stock_names": [p["name"] for p in out_stock_list],
        "total_stock_value": stock_value,
        "most_expensive": {
            "name": priciest["name"],
            "price": priciest["price"]
        }
    }
@app.put("/products/discount")
def bulk_discount(
    category: str = Query(..., description="Category to discount"),
    discount_percent: int = Query(..., ge=1, le=99, description="Discount percent")
):

    updated = []

    for p in products:
        if p["category"] == category:
            new_price = int(p["price"] * (1 - discount_percent / 100))
            p["price"] = new_price
            updated.append(p)

    if not updated:
        return {"message": f"No products found in category: {category}"}

    return {
        "message": f"{discount_percent}% discount applied to {category}",
        "updated_count": len(updated),
        "updated_products": updated
    }
@app.put("/products/{product_id}")
def update_product(
    product_id: int,
    price: int | None = None,
    in_stock: bool | None = None
):
    for product in products:
        if product["id"] == product_id:

            if price is not None:
                product["price"] = price

            if in_stock is not None:
                product["in_stock"] = in_stock

            return product

    return {"error": "Product not found"}

@app.get("/products/{product_id}")
def get_product(product_id: int):
    for product in products:
        if product["id"] == product_id:
            return product
    return {"error": "Product not found"}

from fastapi import Query

from fastapi import HTTPException, Query

from fastapi import HTTPException, Query

@app.post("/cart/add")
def add_to_cart(
    product_id: int = Query(...),
    quantity: int = Query(...)
):

    # find product
    product = None
    for p in products:
        if p["id"] == product_id:
            product = p
            break

    # product not found
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # out of stock
    if not product["in_stock"]:
        raise HTTPException(
            status_code=400,
            detail=f"{product['name']} is out of stock"
        )

    # check if product already in cart
    for item in cart:
        if item["product_id"] == product_id:

            item["quantity"] += quantity
            item["subtotal"] = item["quantity"] * product["price"]

            return {
                "message": "Cart updated",
                "cart_item": item
            }

    # if product not already in cart
    subtotal = product["price"] * quantity

    cart_item = {
        "product_id": product_id,
        "product_name": product["name"],
        "quantity": quantity,
        "unit_price": product["price"],
        "subtotal": subtotal
    }

    cart.append(cart_item)

    return {
        "message": "Added to cart",
        "cart_item": cart_item
    }

@app.get("/cart")
def view_cart():

    grand_total = 0

    for item in cart:
        grand_total += item["subtotal"]

    return {
        "items": cart,
        "item_count": len(cart),
        "grand_total": grand_total
    }
from fastapi import HTTPException, Query
from fastapi import HTTPException

@app.delete("/cart/{product_id}")
def remove_from_cart(product_id: int):

    for item in cart:
        if item["product_id"] == product_id:
            cart.remove(item)
            return {"message": "Item removed from cart"}

    raise HTTPException(status_code=404, detail="Item not found in cart")

orders = []

@app.post("/cart/checkout")
def checkout(order: CheckoutRequest):

    if not cart:
        raise HTTPException(status_code=400, detail="Cart is empty")

    grand_total = 0
    for item in cart:
        grand_total += item["subtotal"]

    order_data = {
        "customer_name": order.customer_name,
        "delivery_address": order.delivery_address,
        "items": cart.copy(),
        "total_price": grand_total
    }

    orders.append(order_data)

    cart.clear()

    return {
        "message": "Order placed successfully",
        "orders_placed": len(orders),
        "grand_total": grand_total
    }
@app.get("/orders")
def get_orders():
    return {"orders": orders}
from fastapi import HTTPException

order_id_counter = 1

from fastapi import HTTPException

@app.post("/cart/checkout")
def checkout(order: CheckoutRequest):

    global order_id_counter

    # ✅ Bonus Task Fix
    if not cart:
        raise HTTPException(
            status_code=400,
            detail="Cart is empty — add items first"
        )

    new_orders = []

    for item in cart:
        order_data = {
            "order_id": order_id_counter,
            "customer_name": order.customer_name,
            "product": item["product_name"],
            "quantity": item["quantity"],
            "total_price": item["subtotal"]
        }

        orders.append(order_data)
        new_orders.append(order_data)

        order_id_counter += 1

    cart.clear()

    return {
        "message": "Checkout successful",
        "orders_created": len(new_orders)
    }
@app.get("/orders")
def get_orders():
    return {
        "orders": orders,
        "total_orders": len(orders)
    }
