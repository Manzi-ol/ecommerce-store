"""Kigali Market - A small storefront with a real cart and stock control"""
from flask import Response, flash, redirect, request, session, url_for
import kit
from kit import create_app as _create_app, execute, get_row, insert, money, one, page, query, rows, update_row

SPEC = {'title': 'Kigali Market', 'subtitle': 'A small storefront with a real cart and stock control', 'home_note': 'Start at the shop, add a few items, then check out.', 'tables': {'products': {'label': 'Products', 'display': 'name', 'columns': {'name': {'label': 'Product', 'type': 'text', 'required': True}, 'category': {'label': 'Category', 'type': 'select', 'options': ['Electronics', 'Home', 'Books', 'Fashion']}, 'price': {'label': 'Price (RWF)', 'type': 'money', 'required': True}, 'stock': {'label': 'Stock', 'type': 'integer', 'required': True}}}, 'orders': {'label': 'Orders', 'display': 'customer', 'columns': {'customer': {'label': 'Customer', 'type': 'text', 'required': True}, 'phone': {'label': 'Phone', 'type': 'text'}, 'total': {'label': 'Total', 'type': 'money'}, 'status': {'label': 'Status', 'type': 'select', 'options': ['paid', 'packed', 'shipped']}, 'created': {'label': 'Created', 'type': 'date'}}}, 'order_items': {'label': 'Order items', 'columns': {'order_id': {'label': 'Order', 'type': 'relation', 'relation': 'orders', 'display': 'customer'}, 'product_id': {'label': 'Product', 'type': 'relation', 'relation': 'products', 'display': 'name'}, 'qty': {'label': 'Qty', 'type': 'integer'}, 'price': {'label': 'Unit price', 'type': 'money'}}}}, 'stats': [{'label': 'Revenue', 'sql': 'SELECT COALESCE(SUM(total),0) FROM orders', 'money': True}, {'label': 'Orders', 'sql': 'SELECT COUNT(*) FROM orders'}, {'label': 'Low stock', 'sql': 'SELECT COUNT(*) FROM products WHERE stock <= 3'}], 'seed': {'products': [{'name': 'Wireless earbuds', 'category': 'Electronics', 'price': 45000, 'stock': 8}, {'name': 'Desk lamp', 'category': 'Home', 'price': 22000, 'stock': 1}, {'name': 'Clean Code', 'category': 'Books', 'price': 38000, 'stock': 5}, {'name': 'Laptop sleeve', 'category': 'Fashion', 'price': 15000, 'stock': 12}]}}

def create(db_path=None):
    app = _create_app(SPEC, db_path=db_path)
    @app.route("/shop")
    def shop():
        category = request.args.get("category", "")
        items = rows("products")
        if category:
            items = [p for p in items if p["category"] == category]
        categories = sorted({p["category"] for p in rows("products")})
        nav = "".join("<a class='badge' href='/shop?category=%s'>%s</a> " % (kit.esc(c), kit.esc(c)) for c in categories)
        body = "<div class='toolbar'><div>%s</div><a class='btn ghost' href='/cart'>Cart (%d)</a></div>" % (nav, sum(session.get("cart", {}).values()))
        body += "<div class='grid'>"
        for p in items:
            body += ("<div class='card'><h2>%s</h2><p class='muted'>%s</p>"
                     "<p><strong>%s RWF</strong> - %s in stock</p>"
                     "<form method='post' action='/cart/add/%s'><input type='hidden' name='qty' value='1'>"
                     "<button class='btn' type='submit'%s>Add to cart</button></form></div>") % (
                kit.esc(p["name"]), kit.esc(p["category"]), kit.money(p["price"]), p["stock"], p["id"],
                "" if p["stock"] > 0 else " disabled")
        body += "</div>"
        return page("Shop", body, "Prices in Rwandan francs.")


    @app.route("/cart/add/<int:pid>", methods=["POST"])
    def cart_add(pid):
        product = get_row("products", pid)
        if not product:
            return page("Not found", "<p>Product not found.</p>"), 404
        try:
            qty = max(1, int(request.form.get("qty", "1")))
        except ValueError:
            qty = 1
        cart = session.get("cart", {})
        new_qty = cart.get(str(pid), 0) + qty
        if new_qty > product["stock"]:
            flash("Only %d left in stock." % product["stock"], "error")
        else:
            cart[str(pid)] = new_qty
            session["cart"] = cart
            flash("Added %s to the cart." % product["name"], "success")
        return redirect("/shop")


    @app.route("/cart")
    def cart():
        cart = session.get("cart", {})
        lines, total = [], 0
        for pid, qty in cart.items():
            p = get_row("products", int(pid))
            if not p:
                continue
            subtotal = p["price"] * qty
            total += subtotal
            lines.append((p, qty, subtotal))
        if not lines:
            body = "<p class='muted'>Your cart is empty.</p><a class='btn' href='/shop'>Go shopping</a>"
        else:
            table = ["<table><thead><tr><th>Product</th><th>Qty</th><th>Subtotal</th></tr></thead><tbody>"]
            for p, qty, subtotal in lines:
                table.append("<tr><td>%s</td><td>%d</td><td>%s RWF</td></tr>" % (kit.esc(p["name"]), qty, kit.money(subtotal)))
            table.append("</tbody></table>")
            body = ("%s<h2 style='margin-top:20px'>Total: %s RWF</h2>"
                    "<form method='post' action='/checkout'><div class='card'><label>Name</label>"
                    "<input name='customer' required><label>Phone</label><input name='phone'>"
                    "<button class='btn' type='submit' style='margin-top:14px'>Place order</button></div></form>"
                    % ("".join(table), kit.money(total)))
        return page("Cart", body, "Checkout validates stock again on the server.")


    @app.route("/checkout", methods=["POST"])
    def checkout():
        cart = session.get("cart", {})
        customer = request.form.get("customer", "").strip()
        if not cart:
            flash("Your cart is empty.", "error")
            return redirect("/shop")
        if not customer:
            flash("Please enter your name.", "error")
            return redirect("/cart")
        total = 0
        for pid, qty in cart.items():
            p = get_row("products", int(pid))
            if not p or p["stock"] < qty:
                flash("Stock changed for %s. Please review the cart." % (p["name"] if p else "an item"), "error")
                return redirect("/cart")
            total += p["price"] * qty
        insert("orders", {"customer": customer, "phone": request.form.get("phone", ""),
                          "total": total, "status": "paid", "created": kit.today_iso()})
        order_id = one("SELECT id FROM orders ORDER BY id DESC LIMIT 1")["id"]
        for pid, qty in cart.items():
            p = get_row("products", int(pid))
            insert("order_items", {"order_id": order_id, "product_id": p["id"], "qty": qty, "price": p["price"]})
            execute("UPDATE products SET stock = stock - ? WHERE id = ?", (qty, p["id"]))
        session["cart"] = {}
        flash("Order placed.", "success")
        return redirect("/orders/%s" % order_id)


    @app.route("/orders/<int:rid>")
    def order_detail(rid):
        order = get_row("orders", rid)
        if not order:
            return page("Not found", "<p>Order not found.</p>"), 404
        items = query("SELECT * FROM order_items WHERE order_id = ?", (rid,))
        body = "<div class='card'><p><strong>%s</strong> - %s</p><p>Total: %s RWF</p></div>" % (
            kit.esc(order["customer"]), kit.esc(order["created"] or ""), kit.money(order["total"]))
        body += "<table><thead><tr><th>Product</th><th>Qty</th><th>Price</th></tr></thead><tbody>"
        for it in items:
            p = get_row("products", it["product_id"])
            body += "<tr><td>%s</td><td>%d</td><td>%s</td></tr>" % (kit.esc(p["name"] if p else "-"), it["qty"], kit.money(it["price"]))
        body += "</tbody></table>"
        return page("Order #%d" % rid, body, "Order confirmed.")
    return app

app = create()

if __name__ == "__main__":
    app.run(debug=True)
