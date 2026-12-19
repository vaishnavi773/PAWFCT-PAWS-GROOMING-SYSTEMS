# 🐾 Pawfect Paws Grooming System

A web application built with **Python Django** that lets pet owners book grooming services for their dogs and cats online and pay securely with **Razorpay** (UPI, cards, net banking, wallets). The shop owner manages services, prices, bookings, payments and the website's content from an admin panel.

---

## ✨ Features

### For customers
- Register and log in with email and password
- Browse grooming services with photos and prices in ₹
- Book a service: enter pet details (type, breed, gender, age), pick a date and a free time slot
- Slots update live: taken slots are blocked, and a slot is **held for 15 minutes** while the customer pays
- Pay online with Razorpay; the payment is verified on the server before the booking is confirmed
- Printable receipt, and a **My Bookings** page to pay, cancel or review appointments
- Contact page with call, WhatsApp, email and a map of the shop

### For the shop owner (admin panel at `/adminstration/home/`)
- Add, edit and delete services (name, description, price, photo)
- **Bookings** page: every booking with customer, pet, slot, amount, payment status and Razorpay payment ID, plus total collected
- **Website Details**: business name, owner name, phone, WhatsApp, email, address, opening hours, social links, home page banner and About section text and photos
- **Gallery**: upload, caption, order and remove home page photos

---

## 💻 Tech Stack

| Category | Technology |
|---|---|
| Backend | Python 3.11, Django 4.2 |
| Frontend | Django templates, HTML, CSS, JavaScript, Bootstrap 4 |
| Database | SQLite |
| Payments | Razorpay Checkout + server-side signature verification |
| Images | Pillow |
| Configuration | `.env` file loaded with python-dotenv |

---

## ⚙️ Setup

### Prerequisites
- Python 3.10 or newer
- Git
- A Razorpay account (free) for test API keys

### Steps
```bash
# 1. Clone the repository and switch to the main working branch
git clone https://github.com/vaishnavi773/PAWFCT-PAWS-GROOMING-SYSTEMS.git
cd PAWFCT-PAWS-GROOMING-SYSTEMS
git checkout VAISH

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your .env file with secret keys (never commit it)
copy .env.example .env          # Windows
# cp .env.example .env          # macOS / Linux
#    then open .env and fill in DJANGO_SECRET_KEY, RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET

# 5. Create the database tables
python manage.py migrate

# 6. (Optional) create a superuser for Django's built-in admin at /admin/
python manage.py createsuperuser

# 7. Run the development server
python manage.py runserver
```

Then open **http://127.0.0.1:8000/**. The admin panel is at **http://127.0.0.1:8000/adminstration/home/**.

To generate a value for `DJANGO_SECRET_KEY`:
```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

### Testing payments
With `rzp_test_` keys no real money is charged. At checkout choose **Netbanking**, pick any bank and click **Success** on the test page that opens (allow pop-ups for `127.0.0.1`).

### Going live
Replace the test keys in `.env` with your live Razorpay keys (available after Razorpay verifies your business), set `DEBUG = False`, fill in `ALLOWED_HOSTS` and serve the site over HTTPS.

---

## 🔄 Booking & payment flow

1. Customer picks a service, fills in pet details and chooses a slot. A booking is created as **Pending Payment** and the slot is held for 15 minutes.
2. The checkout page creates a Razorpay order for that booking.
3. After payment, the server verifies Razorpay's signature and marks the booking **Confirmed**, storing the payment ID and time.
4. If the customer cancels, or the hold expires unpaid, the slot is released for others.
5. If the browser closes after paying, the payment is picked up automatically the next time the booking is opened.

---

## 🗂️ Project Structure

```
├── pawfect_paws_grooming_system/   # Project settings and root URLs
├── Frontendcore/                   # Customer website: accounts, booking, payment
│   ├── models.py                   #   CustomUser, Booking
│   ├── views.py
│   ├── templates/                  #   pages + partials (header, footer, ...)
│   └── static/                     #   theme CSS, images, JS libraries
├── adminstration/                  # Shop admin panel
│   ├── models.py                   #   serviceDB, SiteSettings, GalleryImage
│   ├── views.py
│   ├── context_processors.py       #   makes website details available to every page
│   └── templates/
├── media/                          # Uploaded photos (services, gallery, banner)
├── manage.py
├── requirements.txt
└── .env.example                    # Template for the secret keys file
```

---

## 🚀 Future Enhancements
- Email / SMS / WhatsApp booking confirmations and reminders
- Refunds and cancellations of paid bookings from the admin panel
- Customer reviews and ratings
- Mobile app version

---

## 👩‍💻 Author

**Vaishnavi K.** – Developer & Project Author

---

🐾 *"Because every pet deserves a Pawfect Groom!"*
