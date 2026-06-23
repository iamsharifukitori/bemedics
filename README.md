# Be Medics

A Django-based **Pharmacy POS & Inventory Management System** designed for multi-branch pharmacy operations. Be Medics handles sales, purchasing, inventory tracking, supplier/customer management, and reporting — all from a single, responsive dashboard with light/dark mode support.

---

## Features

### Point of Sale (POS)
- Fast product search and cart management
- Support for Cash, M-Pesa, and Card payments
- Receipt printing (80mm thermal) and invoice printing (A4)

### Inventory Management
- Stock tracking with batch/lot number support
- Low-stock and expiry alerts
- Stock transfer between branches
- Barcode scanning support
- Inventory receive and adjustment workflows

### Purchasing
- Purchase order (PO) creation, approval, and receipt
- Proforma invoice generation
- Supplier management with payment tracking

### Sales & Customers
- Full sales history with invoice/receipt printing
- Customer management with credit balance tracking
- Customer payment and invoice management

### Products & Catalog
- Product catalog with brand, category, and manufacturer management
- Product import functionality
- Barcode generation (QR codes)

### Multi-Branch Management
- Branch-level inventory and user management
- Cross-branch stock transfers
- Per-branch reporting

### Reports & Analytics
- Daily, Weekly, and Monthly sales reports
- Profit & Loss statements
- Best-selling products
- Expiring stock alerts
- Inventory valuation

### User Management
- Role-based access control via Django admin
- Custom user model with profiles
- Branch-assigned users

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Django 5.x (Python) |
| **Database** | SQLite (dev) / PostgreSQL (production) |
| **Frontend** | Django Templates, Bootstrap 5, Vanilla CSS |
| **Theme** | Light/Dark mode via CSS custom properties |
| **Images/QR** | Pillow, QRcode |
| **PDFs** | ReportLab |
| **Forms** | django-crispy-forms + crispy-bootstrap5 |
| **Backups** | django-dbbackup |
| **Static** | Whitenoise |

---

## Getting Started

### Prerequisites

- Python 3.10+
- pip

### Installation

1. **Clone the repository**

```bash
git clone <repository-url>
cd be-medics
```

2. **Create and activate a virtual environment**

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python -m venv venv
source venv/bin/activate
```

3. **Install dependencies**

```bash
pip install -r requirements.txt
```

4. **Configure environment variables**

Create a `.env` file in the project root:

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

5. **Run migrations**

```bash
python manage.py migrate
```

6. **Create a superuser**

```bash
python manage.py createsuperuser
```

7. **Collect static files** (only needed for production)

```bash
python manage.py collectstatic
```

8. **Start the development server**

```bash
python manage.py runserver
```

Visit [http://localhost:8000](http://localhost:8000) to access the application.

---

## Project Structure

```
be-medics/
├── apps/                    # Django application modules
│   ├── accounts/            # User authentication & profiles
│   ├── branches/            # Multi-branch management
│   ├── core/                # Dashboard and shared views
│   ├── customers/           # Customer management
│   ├── inventory/           # Stock & inventory control
│   ├── products/            # Product catalog & categories
│   ├── purchases/           # Purchase orders & suppliers
│   ├── reports/             # Analytics & reporting
│   ├── sales/               # POS & sales history
│   └── suppliers/           # Supplier management
├── config/                  # Django project settings
│   ├── settings.py          # Project configuration
│   ├── urls.py              # Root URL routing
│   └── wsgi.py / asgi.py    # WSGI/ASGI application
├── static/                  # Static assets
│   ├── css/                 # Stylesheets
│   ├── img/                 # Images & logos
│   └── js/                  # JavaScript
├── templates/               # Django templates
│   ├── components/          # Reusable template partials
│   ├── core/                # Base template & dashboard
│   ├── accounts/            # Auth templates
│   ├── ...                  # Per-app template directories
│   ├── generic_list.html    # List page blueprint
│   └── generic_form.html    # Form page blueprint
├── manage.py                # Django management script
├── requirements.txt         # Python dependencies
└── .env                     # Environment variables (not committed)
```

---

## Configuration

### Database

By default, the project uses **SQLite** for development. To switch to **PostgreSQL** in production, uncomment the PostgreSQL configuration in `config/settings.py` and set the corresponding environment variables:

```env
DB_NAME=be_medics
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432
```

### Backups

Database backups are managed via `django-dbbackup`. Backups are stored in the `backups/` directory by default.

```bash
# Create a backup
python manage.py dbbackup

# Restore from backup
python manage.py dbrestore
```

### Media & Static Files

- **Media** (user uploads): served from `/media/`, stored in `media/` directory
- **Static** (CSS, JS, images): served from `/static/`, stored in `static/` directory
- **Production**: use `python manage.py collectstatic` to gather static files into `staticfiles/`

---

## Development

### Code Style

- Follow PEP 8 conventions
- Black-compatible formatting is preferred
- Use type hints on function signatures

### Adding a New App

```bash
python manage.py startapp <app_name> apps/<app_name>
```

Then add it to `INSTALLED_APPS` in `config/settings.py`.

### Creating Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

---

## Deployment

### Quick Checklist

1. Set `DEBUG=False` in `.env`
2. Set a strong, unique `SECRET_KEY`
3. Set `ALLOWED_HOSTS` to your domain(s)
4. Configure a production-ready database (PostgreSQL recommended)
5. Run `python manage.py collectstatic`
6. Set up a production web server (Gunicorn + Nginx, or similar)
7. Use HTTPS in production

### Gunicorn (example)

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4
```

---

## License

Proprietary — internal business use.
