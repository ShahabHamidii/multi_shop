🛒 Django Multi‑Shop

Enterprise-Ready Multi-Vendor E-Commerce Platform built with Django
A scalable, modular e-commerce system designed for multiple independent vendors. Seamlessly manage products, orders, inventory, and vendor dashboards — all in one platform. Built with clean Django code and best practices for real-world deployment.

🚀 Features

🏪 Multi-Vendor Architecture — Each vendor gets a separate storefront.

📦 Product Management — Categories, attributes, variations, images, stock.

🛒 Cart & Checkout — Session-based cart, orders, and invoices.

🔑 User & Vendor Authentication — Secure login and role-based access.

📊 Analytics — Basic sales reports and performance statistics.

🧩 Modular & Extendable Code — Clean, maintainable, ready for new features.

🛠 Tech Stack

Backend: Django, Django ORM

Database: SQLite / MySQL 

Frontend: HTML, CSS, JavaScript

Other: Django Admin, Modular Apps


⚡ Installation

Clone the repo:

git clone https://github.com/yourusername/django-multi-shop.git
cd django-multi-shop


Create a virtual environment:

python3 -m venv venv
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows


Install dependencies:

pip install -r requirements.txt


Apply migrations:

python manage.py migrate


Create superuser:

python manage.py createsuperuser


Run server:

python manage.py runserver

🎯 Usage

Homepage: http://127.0.0.1:8000/

Admin panel: http://127.0.0.1:8000/admin

Vendors register and manage shops.

Customers browse products, add to cart, and checkout.
