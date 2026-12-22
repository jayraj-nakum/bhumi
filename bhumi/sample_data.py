"""Sample data for demos and team training.

Adds a small, realistic set of records to the default company so every screen in a
demo has something in it: customers, suppliers, products and raw materials with
stock, and about six weeks of quotations, orders, deliveries, invoices and payments.
Dates are counted back from the day it runs, so reports show recent numbers.

Run it once on a site:

	pilot frappe --site erpnext.localhost execute bhumi.sample_data.load

It does nothing if the sample products are already there.
"""

import frappe
from frappe.utils import add_days, today

CUSTOMERS = (
	"Shree Auto Components",
	"Patel Engineering Works",
	"Sunrise Pumps Pvt Ltd",
	"Metro Hydraulics",
	"Kaveri Machine Tools",
)
SUPPLIERS = ("Gujarat Steel Traders", "National Bronze Alloys", "Om Tooling Supplies")

# Products we make and sell: code, name, selling price, cost, opening stock
PRODUCTS = (
	("BP-SHAFT-40", "Precision Shaft 40mm", 1250, 700, 200),
	("BP-BUSH-25", "Bronze Bush 25mm", 320, 180, 500),
	("BP-FLANGE-100", "Machined Flange 100mm", 2400, 1400, 60),
	("BP-GEAR-20T", "Spur Gear 20 Teeth", 1850, 1000, 80),
)
# Raw materials we buy: code, name, unit, buying price
RAW_MATERIALS = (
	("RM-MS-BAR-40", "MS Round Bar 40mm", "Kg", 78),
	("RM-BRONZE-25", "Bronze Rod 25mm", "Kg", 620),
)
LEADS = (("Ravi", "Mehta", "Apex Valves"), ("Neha", "Shah", "Delta Compressors"))


def load():
	if frappe.db.exists("Item", PRODUCTS[0][0]):
		print("Sample data is already loaded.")
		return

	company = frappe.db.get_single_value("Global Defaults", "default_company")
	ctx = _context(company)
	_masters(ctx)
	_opening_stock(ctx)
	_purchases(ctx)
	_sales(ctx)
	_crm()
	frappe.db.commit()
	print(f"Sample data loaded into {company}.")


def _context(company):
	abbr = frappe.get_cached_value("Company", company, "abbr")
	stores = f"Stores - {abbr}"
	finished = f"Finished Goods - {abbr}"
	return frappe._dict(
		company=company,
		stores=stores,
		finished=finished if frappe.db.exists("Warehouse", finished) else stores,
		product_group=_leaf("Item Group", "Products"),
		material_group=_leaf("Item Group", "Raw Material"),
		customer_group=_leaf("Customer Group", "Commercial"),
		territory=_leaf("Territory", "India"),
		supplier_group=_leaf("Supplier Group", "Raw Material"),
		opening_account=frappe.db.get_value(
			"Account", {"company": company, "account_type": "Temporary", "is_group": 0}, "name"
		),
	)


def _leaf(doctype, preferred):
	"""The preferred group if the site has it, otherwise any group that can hold records."""
	if frappe.db.exists(doctype, {"name": preferred, "is_group": 0}):
		return preferred
	return frappe.db.get_value(doctype, {"is_group": 0}, "name")


def _day(days_ago):
	return add_days(today(), -days_ago)


def _masters(ctx):
	for code, name, price, cost, _qty in PRODUCTS:
		_item(ctx, code, name, ctx.product_group, "Nos", cost, ctx.finished)
		_price(code, "Standard Selling", price)
	for code, name, uom, price in RAW_MATERIALS:
		_item(ctx, code, name, ctx.material_group, uom, price, ctx.stores)
		_price(code, "Standard Buying", price)

	for name in CUSTOMERS:
		frappe.get_doc(
			{
				"doctype": "Customer",
				"customer_name": name,
				"customer_type": "Company",
				"customer_group": ctx.customer_group,
				"territory": ctx.territory,
			}
		).insert()
	for name in SUPPLIERS:
		frappe.get_doc(
			{
				"doctype": "Supplier",
				"supplier_name": name,
				"supplier_type": "Company",
				"supplier_group": ctx.supplier_group,
			}
		).insert()


def _item(ctx, code, name, group, uom, cost, warehouse):
	frappe.get_doc(
		{
			"doctype": "Item",
			"item_code": code,
			"item_name": name,
			"item_group": group,
			"stock_uom": uom,
			"is_stock_item": 1,
			"valuation_rate": cost,
			"item_defaults": [{"company": ctx.company, "default_warehouse": warehouse}],
		}
	).insert()


def _price(item_code, price_list, rate):
	if not frappe.db.exists("Item Price", {"item_code": item_code, "price_list": price_list}):
		frappe.get_doc(
			{"doctype": "Item Price", "item_code": item_code, "price_list": price_list, "price_list_rate": rate}
		).insert()


def _submit(doc, days_ago=None):
	if days_ago is not None:
		doc.posting_date = _day(days_ago)
		doc.set_posting_time = 1
	doc.insert()
	doc.submit()
	return doc


def _opening_stock(ctx):
	# An opening entry against Temporary Opening, so the stock's value lands on the balance sheet.
	# Against the default Stock Adjustment account it would show as income in Profit and Loss.
	entry = frappe.get_doc(
		{
			"doctype": "Stock Entry",
			"stock_entry_type": "Material Receipt",
			"company": ctx.company,
			"is_opening": "Yes",
			"remarks": "Opening stock of finished products",
			"items": [
				{
					"item_code": code,
					"qty": qty,
					"t_warehouse": ctx.finished,
					"basic_rate": cost,
					"expense_account": ctx.opening_account,
				}
				for code, _name, _price, cost, qty in PRODUCTS
			],
		}
	)
	_submit(entry, days_ago=45)


def _purchases(ctx):
	from erpnext.buying.doctype.purchase_order.mapper import make_purchase_receipt
	from erpnext.stock.doctype.purchase_receipt.mapper import make_purchase_invoice

	# Steel bought, received, billed and paid
	order = _purchase_order(ctx, "Gujarat Steel Traders", [("RM-MS-BAR-40", 500, 78)], days_ago=41)
	receipt = _submit(make_purchase_receipt(order.name), days_ago=38)
	invoice = _bill(make_purchase_invoice(receipt.name), days_ago=38, bill_no="GST/2231")
	_pay("Purchase Invoice", invoice.name, days_ago=24)

	# Bronze bought, received and billed, not paid yet
	order = _purchase_order(ctx, "National Bronze Alloys", [("RM-BRONZE-25", 100, 620)], days_ago=34)
	receipt = _submit(make_purchase_receipt(order.name), days_ago=30)
	_bill(make_purchase_invoice(receipt.name), days_ago=30, bill_no="NBA-0918")

	# Steel ordered, still waiting for the delivery
	_purchase_order(ctx, "Gujarat Steel Traders", [("RM-MS-BAR-40", 300, 80)], days_ago=4)


def _purchase_order(ctx, supplier, lines, days_ago):
	date = _day(days_ago)
	order = frappe.get_doc(
		{
			"doctype": "Purchase Order",
			"supplier": supplier,
			"company": ctx.company,
			"transaction_date": date,
			"schedule_date": add_days(date, 5),
			"set_warehouse": ctx.stores,
			"items": [
				{
					"item_code": code,
					"qty": qty,
					"rate": rate,
					"schedule_date": add_days(date, 5),
					"warehouse": ctx.stores,
				}
				for code, qty, rate in lines
			],
		}
	)
	order.insert()
	order.submit()
	return order


def _sales(ctx):
	from erpnext.selling.doctype.sales_order.mapper import make_delivery_note
	from erpnext.stock.doctype.delivery_note.mapper import make_sales_invoice

	# Ordered, delivered, invoiced and paid
	order = _sales_order(ctx, "Shree Auto Components", [("BP-SHAFT-40", 100, 1250)], days_ago=32)
	delivery = _submit(make_delivery_note(order.name), days_ago=29)
	invoice = _bill(make_sales_invoice(delivery.name), days_ago=29)
	_pay("Sales Invoice", invoice.name, days_ago=14)

	# Ordered, delivered and invoiced: the customer still owes us
	order = _sales_order(
		ctx, "Patel Engineering Works", [("BP-FLANGE-100", 20, 2400), ("BP-BUSH-25", 200, 320)], days_ago=24
	)
	delivery = _submit(make_delivery_note(order.name), days_ago=20)
	_bill(make_sales_invoice(delivery.name), days_ago=20)

	# Ordered, not delivered yet
	_sales_order(ctx, "Metro Hydraulics", [("BP-GEAR-20T", 30, 1850)], days_ago=9)

	# Quotes sent, waiting for the customer to say yes
	_quotation(ctx, "Sunrise Pumps Pvt Ltd", [("BP-SHAFT-40", 50, 1250), ("BP-BUSH-25", 100, 320)], days_ago=6)
	_quotation(ctx, "Kaveri Machine Tools", [("BP-GEAR-20T", 40, 1800)], days_ago=2)


def _sales_order(ctx, customer, lines, days_ago):
	date = _day(days_ago)
	order = frappe.get_doc(
		{
			"doctype": "Sales Order",
			"customer": customer,
			"company": ctx.company,
			"transaction_date": date,
			"delivery_date": add_days(date, 14),
			"set_warehouse": ctx.finished,
			"items": [
				{
					"item_code": code,
					"qty": qty,
					"rate": rate,
					"delivery_date": add_days(date, 14),
					"warehouse": ctx.finished,
				}
				for code, qty, rate in lines
			],
		}
	)
	order.insert()
	order.submit()
	return order


def _quotation(ctx, customer, lines, days_ago):
	date = _day(days_ago)
	quote = frappe.get_doc(
		{
			"doctype": "Quotation",
			"quotation_to": "Customer",
			"party_name": customer,
			"company": ctx.company,
			"transaction_date": date,
			"valid_till": add_days(date, 30),
			"items": [{"item_code": code, "qty": qty, "rate": rate} for code, qty, rate in lines],
		}
	)
	quote.insert()
	quote.submit()


def _bill(invoice, days_ago, bill_no=None):
	"""Submit an invoice dated in the past, due 30 days after it."""
	invoice.posting_date = _day(days_ago)
	invoice.set_posting_time = 1
	invoice.due_date = add_days(invoice.posting_date, 30)
	invoice.payment_schedule = []
	invoice.payment_terms_template = None
	if bill_no:
		invoice.bill_no = bill_no
		invoice.bill_date = invoice.posting_date
	invoice.insert()
	invoice.submit()
	return invoice


def _pay(doctype, name, days_ago):
	from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

	payment = get_payment_entry(doctype, name)
	payment.posting_date = _day(days_ago)
	payment.reference_no = f"NEFT-{name}"
	payment.reference_date = payment.posting_date
	payment.insert()
	payment.submit()


def _crm():
	for first, last, company in LEADS:
		frappe.get_doc(
			{"doctype": "Lead", "first_name": first, "last_name": last, "company_name": company}
		).insert()
