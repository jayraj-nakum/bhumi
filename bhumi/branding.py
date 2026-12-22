"""White-label ERPNext as Bhumi and keep the menus to what the team uses.

Everything here changes settings or what the desk shows. No ERPNext code is edited, so ERPNext can
be updated as usual; `apply` runs again after every migrate.
"""

import frappe
from frappe.installer import update_site_config

BRAND_NAME = "Bhumi"
COMPANY_NAME = "Bhumi Precision"

# Served from bhumi/public/images. Replace these files to change the logo; keep the names.
LOGO = "/assets/bhumi/images/bhumi-logo.png"  # wide logo: loading screen (and login, see bhumi.css)
ICON = "/assets/bhumi/images/bhumi-icon.png"  # square mark: side rail, desktop, apps screen, emails
FAVICON = "/assets/bhumi/images/bhumi-favicon.png"  # browser tab

# ERPNext modules to take off the side rail for everyone. Their data, permissions and links are
# untouched, so a form that links to one (a Sales Order's Project, say) still works. To bring one
# back, delete it from this list and run a migrate.
HIDDEN_MODULES = ("Manufacturing", "Projects", "Assets", "Quality", "Support", "Portal")

# The "Get to know Bhumi" checklist on Home, minus the steps for the hidden modules.
ORGANIZATION_ONBOARDING = "Organization Onboarding"
HIDDEN_ONBOARDING_STEPS = (
	"Complete Manufacturing Onboarding",
	"Complete Projects Onboarding",
	"Complete Asset Onboarding",
	"Complete Quality Onboarding",
)

# Help menu entries that send users to ERPNext's and Frappe's own sites.
HIDDEN_HELP_ITEMS = (
	"Documentation",
	"User Forum",
	"Frappe School",
	"Report an Issue",
	"About",
	"Frappe Support",
)


def boot_session(bootinfo):
	"""Show the ERPNext tile on the apps screen as Bhumi, with the square mark."""
	for app in bootinfo.get("app_data") or []:
		if app.get("app_name") == "erpnext":
			app["app_title"] = BRAND_NAME
			app["app_logo_url"] = ICON


def apply():
	set_names_and_logos()
	update_navbar()
	hide_unused_modules()
	tidy_onboarding()
	frappe.clear_cache()


def set_names_and_logos():
	frappe.db.set_single_value("System Settings", "app_name", BRAND_NAME)
	frappe.db.set_single_value(
		"Website Settings",
		{
			"app_name": BRAND_NAME,
			# One logo serves the side rail, the login page and email headers, and the rail's slot
			# is square, so this is the mark. bhumi.css puts the wide logo on the login page.
			"app_logo": ICON,
			"splash_image": LOGO,
			"favicon": FAVICON,
			# Left blank, the website footer says "Built on Frappe".
			"footer_powered": COMPANY_NAME,
		},
	)
	# The "From" name on outgoing email. Only the ERPNext default is replaced, so a name someone
	# chose for this site is kept.
	if (frappe.conf.get("email_sender_name") or "").lower() in ("", "erpnext"):
		update_site_config("email_sender_name", BRAND_NAME)


def update_navbar():
	"""Put the mark on the desktop page and hide the help links to ERPNext's and Frappe's sites."""
	navbar = frappe.get_single("Navbar Settings")
	changed = navbar.app_logo != ICON
	navbar.app_logo = ICON
	for item in navbar.help_dropdown:
		if item.item_label in HIDDEN_HELP_ITEMS and not item.hidden:
			item.hidden = 1
			changed = True
	if changed:
		navbar.flags.ignore_validate = True
		navbar.save(ignore_permissions=True)


def hide_unused_modules():
	"""Hide the modules on the site's arrangement of ERPNext's dock, the one Manage Dock edits.

	The desk draws exactly the rows of an arrangement, so it has to list every entry, not only the
	hidden ones: the rows it already has first (someone may have reordered them), then the rest of
	ERPNext's own dock in its usual order.
	"""
	from frappe.desk.doctype.dock.dock import get_app_entry_set, get_site_dock, save_site_dock

	def key(row):
		return (row.get("link_type"), row.get("link_to"), row.get("url"))

	rows = [dict(row) for row in get_site_dock("erpnext")]
	listed = {key(row) for row in rows}
	rows += [
		{"link_type": entry.get("link_type"), "link_to": entry.get("link_to"), "url": entry.get("url")}
		for entry in get_app_entry_set("erpnext")
		if key(entry) not in listed
	]
	for row in rows:
		if row.get("link_type") == "Sidebar" and row.get("link_to") in HIDDEN_MODULES:
			row["hidden"] = 1
	save_site_dock("erpnext", rows)


def tidy_onboarding():
	if not frappe.db.exists("Module Onboarding", ORGANIZATION_ONBOARDING):
		return
	# update_modified=False keeps ERPNext's timestamp, so its own copy still loads when ERPNext
	# ships a newer one, and this runs after it.
	frappe.db.set_value(
		"Module Onboarding",
		ORGANIZATION_ONBOARDING,
		"title",
		f"Get to know {BRAND_NAME}",
		update_modified=False,
	)
	frappe.db.delete(
		"Onboarding Step Map",
		{
			"parenttype": "Module Onboarding",
			"parent": ORGANIZATION_ONBOARDING,
			"step": ("in", HIDDEN_ONBOARDING_STEPS),
		},
	)
