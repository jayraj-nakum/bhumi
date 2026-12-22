### Bhumi

White-labels ERPNext as **Bhumi** and trims its menus to what the team uses. It changes settings
and what the desk shows; no ERPNext code is edited, so ERPNext can be updated as usual.

What it does:

- **Name**: "Bhumi" in the browser tab, on the apps screen (instead of "ERPNext"), on the login
  page, as the email sender name and in the Home checklist ("Get to know Bhumi").
- **Logo**: the square B mark on the side rail, desktop page, apps screen and email headers; the
  full "BHUMI PRECISION" logo on the login page and loading screen; a B favicon.
- **Colour**: brand blue `#2563EB` on primary buttons, checkboxes, radios and active tabs.
- **Help menu**: links to ERPNext's and Frappe's sites (Documentation, Forum, School, Report an
  Issue, About, Frappe Support) are hidden. System Health stays.
- **Modules**: Manufacturing, Projects, Assets, Quality, Support and Portal are off the side rail
  for everyone, with their steps removed from the Home checklist. Their data, permissions and
  links are untouched.

The settings are written on install and again after every `migrate`, so an ERPNext update that
brings its own names back is undone. Editing them by hand in the UI lasts only until the next
migrate: change them here instead.

#### Changing things

| To change | Edit |
| --- | --- |
| Logo | Replace the files in `bhumi/public/images/` (keep the names): `bhumi-logo.png` (wide), `bhumi-icon.png` (square), `bhumi-favicon.png` (64×64). |
| Colour | `--bhumi-blue` and `--bhumi-blue-hover` in `bhumi/public/css/bhumi.css`. |
| Name, hidden modules, hidden help links | The constants at the top of `bhumi/branding.py`. |

Then run a migrate on the site (`pilot frappe --site SITE migrate`) and reload the browser.

#### Sample data for demos

`bhumi/sample_data.py` adds a small, realistic data set to the default company for demos and
training: five customers, three suppliers, four products and two raw materials with stock, and
about six weeks of quotations, orders, deliveries, invoices and payments, dated back from the day
it runs. It does nothing if the sample products already exist.

```bash
pilot frappe --site SITE execute bhumi.sample_data.load
```

#### Installation

```bash
pilot get-app $URL_OF_THIS_REPO --branch develop
pilot install-app SITE bhumi
```

### License

mit
