app_name = "bhumi"
app_title = "Bhumi"
app_publisher = "Bhumi Precision"
app_description = "Bhumi branding and simplified menus for ERPNext"
app_email = "admin@bhumi.local"
app_license = "mit"

# Send non-GET requests for this app's endpoints as native `application/json`
# bodies instead of form-encoded, per-key JSON-stringified values.
use_json_request_body = True
export_python_type_annotations = True
require_type_annotated_api_methods = True

# This app only rebrands ERPNext and tidies its menus, so it needs ERPNext installed first.
required_apps = ["erpnext"]

# Branding
# --------
# The brand colour, on the desk and on website pages (the login page included).
app_include_css = "/assets/bhumi/css/bhumi.css"
web_include_css = "/assets/bhumi/css/bhumi.css"

# Website pages take the last app's value, and this app is installed after ERPNext.
website_context = {
	"favicon": "/assets/bhumi/images/bhumi-favicon.png",
	"splash_image": "/assets/bhumi/images/bhumi-logo.png",
}

# Renames the ERPNext tile and swaps the side-rail logo for every user at login.
boot_session = "bhumi.branding.boot_session"

# Writes the brand into the site's settings and hides the modules nobody uses. Run again on every
# migrate, so an ERPNext update that brings its own names or menu entries back is undone.
after_install = "bhumi.branding.apply"
after_migrate = "bhumi.branding.apply"
