BOOKNEST WEBSITE - SETUP

1) Keep these files in the same folder:
   - web_app.py
   - Bookshop_updated.py
   - books_catalog_2000.csv
   - requirements.txt
   - START_WEBSITE.bat
   - templates folder
   - static folder (includes BookNest logo)

2) Double-click START_WEBSITE.bat.
3) Open http://127.0.0.1:5000 in your browser.

SHARED DATA
The website and desktop program use the same bookshop_catalog.json file in this folder.
Website orders reduce the stock quantity and are saved in the shared file.
If the desktop program is already open, close and reopen it to load website changes.
Do not run two copies of the desktop program and website against the same data file at the same time while editing stock, because simultaneous writes can overwrite one another.

IMPORTANT
This is a local demo website, not a public hosted store. Checkout records an order only; it does not process online payments or arrange delivery. Before public deployment, set a strong Flask secret key, add authentication/CSRF protection, use a production server and HTTPS, and configure a proper database and payment/delivery providers.

LOGO
The BookNest logo is used in the website header, browser tab icon, and desktop app. Keep booknest_logo.png beside Bookshop_updated.py.
