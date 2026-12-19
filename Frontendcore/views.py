import json
from datetime import date, datetime as dt
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.urls import reverse
from django.db import transaction
from django.utils import timezone
from django.conf import settings

import razorpay
from adminstration.models import serviceDB, GalleryImage
from .models import Booking, CustomUser, registrationdb


# Razorpay Client
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
User = get_user_model()

# 🏠 Home
# Shown in the home page gallery until photos are uploaded from the admin panel
DEFAULT_GALLERY = [
    "images/bg_3.jpg", "images/gallery-1.jpg", "images/gallery-5.jpg",
    "img/about-1.jpg", "images/gallery-6.jpg", "images/image_1.jpg",
]


def indexpage(request):
    services = serviceDB.objects.all()
    return render(request, "indexfront.html", {
        "services": services,
        "gallery": GalleryImage.objects.all()[:9],
        "default_gallery": DEFAULT_GALLERY,
    })


# 🟢 Register
def register_view(request):
    if request.method == "POST":
        name = request.POST.get("name")
        email = request.POST.get("email")
        password = request.POST.get("password")
        re_password = request.POST.get("re_password")

        if not (name and email and password):
            messages.error(request, "Please fill in your name, email and password")
            return redirect("register")

        if password != re_password:
            messages.error(request, "Passwords do not match")
            return redirect("register")

        if CustomUser.objects.filter(email=email).exists():
            messages.error(request, "Email already registered")
            return redirect("register")

        user = CustomUser.objects.create_user(email=email, name=name, password=password)
        messages.success(request, "Registration successful! Please login.")
        return redirect("user_login_page")

    return render(request, "register.html")


# 🟢 Login
def user_login_page(request):
    if request.method == "POST":
        email = request.POST.get('email')
        password = request.POST.get('password')

        if not email or not password:
            messages.error(request, "Please provide both email and password")
            return redirect('user_login_page')

        user = authenticate(request, email=email, password=password)
        if user:
            login(request, user)
            messages.success(request, f"Welcome, {user.name}!")
            return redirect('indexpage')
        else:
            messages.error(request, "Invalid email or password")
            return redirect('user_login_page')

    return render(request, "login.html")


# 🟢 Logout
def userlogout(request):
    logout(request)
    messages.success(request, "Logged out successfully")
    return redirect("indexpage")


# ---------------------------------------------------------------------------
# Booking & payment flow
#   1. save_booking   -> creates a "Pending Payment" booking that holds the slot
#                        for Booking.HOLD_MINUTES, returns the checkout URL
#   2. checkout       -> creates a Razorpay order for that booking
#   3. verify_payment -> verifies Razorpay's signature, marks booking Confirmed
#   4. payment_success / payment_failed -> receipt / retry pages
#   cancel_booking releases a pending slot; sync_payment() recovers payments
#   whose browser closed before step 3 (asks Razorpay about the order).
# ---------------------------------------------------------------------------

def sync_payment(booking):
    """If a pending booking's Razorpay order has a captured payment, confirm it. Returns True if confirmed."""
    if not (booking.is_pending and booking.razorpay_order_id):
        return False
    try:
        payments = razorpay_client.order.payments(booking.razorpay_order_id).get("items", [])
    except Exception:
        return False  # offline / Razorpay unreachable: try again later
    for p in payments:
        if p.get("status") == "captured" and p.get("amount") == booking.amount_paise:
            booking.status = Booking.CONFIRMED
            booking.razorpay_payment_id = p["id"]
            booking.paid_at = timezone.now()
            booking.save(update_fields=["status", "razorpay_payment_id", "paid_at"])
            return True
    return False


@login_required(login_url='user_login_page')
@require_POST
def save_booking(request, service_id):
    """Hold a slot for the customer while they pay (called from the pet form)."""
    try:
        data = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({"success": False, "error": "Invalid request"}, status=400)

    service = get_object_or_404(serviceDB, id=service_id)
    if not service.price:
        return JsonResponse({"success": False, "error": "This service has no price yet. Please contact us to book."}, status=400)

    pet_name = (data.get("pet_name") or "").strip()
    date_str = data.get("date")
    time_slot = (data.get("time_slot") or "").strip().upper()
    if not (pet_name and date_str and time_slot):
        return JsonResponse({"success": False, "error": "Missing required fields"}, status=400)

    try:
        date_obj = dt.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return JsonResponse({"success": False, "error": "Invalid date format"}, status=400)
    if date_obj < timezone.localdate():
        return JsonResponse({"success": False, "error": "Please choose today or a future date"}, status=400)

    with transaction.atomic():
        taken = Booking.active().filter(service=service, date=date_obj, time_slot__iexact=time_slot)
        own = taken.filter(user=request.user, status=Booking.PENDING).first()
        if own:
            # Same customer retrying the same slot: reuse their pending booking
            return JsonResponse({"success": True, "booking_id": own.id,
                                 "checkout_url": reverse("checkout", args=[own.id])})
        if taken.exists():
            return JsonResponse({"success": False, "error": "Sorry, this slot was just booked. Please pick another time."}, status=409)

        booking = Booking.objects.create(
            user=request.user, service=service, pet_name=pet_name,
            pet_type=data.get("pet_type"), breed=data.get("breed"),
            gender=data.get("gender"), age=data.get("age"),
            date=date_obj, time_slot=time_slot,
            status=Booking.PENDING, amount=service.price,
        )
    return JsonResponse({"success": True, "booking_id": booking.id,
                         "checkout_url": reverse("checkout", args=[booking.id])})


@login_required(login_url='user_login_page')
def checkout(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    sync_payment(booking)

    if booking.status == Booking.CONFIRMED:
        return redirect("payment_success", booking_id=booking.id)
    if not booking.is_pending:
        messages.error(request, f"This booking is {booking.status.lower()}. Please book a new slot.")
        return redirect("my_bookings")
    if booking.is_hold_expired:
        clash = Booking.active().filter(service=booking.service, date=booking.date,
                                        time_slot__iexact=booking.time_slot).exclude(id=booking.id).exists()
        if clash:
            booking.status = Booking.CANCELLED
            booking.save(update_fields=["status"])
            messages.error(request, "Your slot hold expired and the slot has been taken. Please choose another time.")
            return redirect("pet", service_id=booking.service_id)
        # Slot still free: renew the hold
        Booking.objects.filter(id=booking.id).update(created_at=timezone.now())
        booking.refresh_from_db()

    try:
        order = razorpay_client.order.create({
            "amount": booking.amount_paise,
            "currency": "INR",
            "payment_capture": 1,
            "receipt": f"booking_{booking.id}",
            "notes": {"booking_id": str(booking.id), "service": booking.service.servicename,
                      "slot": f"{booking.date} {booking.time_slot}"},
        })
    except Exception as e:
        # Network problem or invalid Razorpay keys
        return render(request, "payment_failed.html", {"booking": booking, "error": f"Could not start payment: {e}"})

    booking.razorpay_order_id = order["id"]
    booking.save(update_fields=["razorpay_order_id"])

    return render(request, "checkout_plan.html", {
        "booking": booking,
        "order_id": order["id"],
        "razorpay_key": settings.RAZORPAY_KEY_ID,
        "test_mode": settings.RAZORPAY_KEY_ID.startswith("rzp_test_"),
    })


@login_required(login_url='user_login_page')
@require_POST
def verify_payment(request, booking_id):
    """Called by the checkout page after Razorpay reports success."""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    try:
        data = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"success": False, "error": "Invalid request"}, status=400)

    params = {
        "razorpay_order_id": data.get("razorpay_order_id", ""),
        "razorpay_payment_id": data.get("razorpay_payment_id", ""),
        "razorpay_signature": data.get("razorpay_signature", ""),
    }
    if booking.status == Booking.CONFIRMED:
        return JsonResponse({"success": True, "redirect": reverse("payment_success", args=[booking.id])})

    try:
        if params["razorpay_order_id"] != booking.razorpay_order_id:
            raise ValueError("Order does not belong to this booking")
        razorpay_client.utility.verify_payment_signature(params)
    except Exception:
        return JsonResponse({"success": False, "error": "Payment could not be verified",
                             "redirect": reverse("payment_failed", args=[booking.id])}, status=400)

    booking.status = Booking.CONFIRMED
    booking.razorpay_payment_id = params["razorpay_payment_id"]
    booking.razorpay_signature = params["razorpay_signature"]
    booking.paid_at = timezone.now()
    booking.save(update_fields=["status", "razorpay_payment_id", "razorpay_signature", "paid_at"])
    return JsonResponse({"success": True, "redirect": reverse("payment_success", args=[booking.id])})


@login_required(login_url='user_login_page')
@require_POST
def cancel_booking(request, booking_id):
    """Customer cancels an unpaid booking; frees the slot."""
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if booking.is_pending and not sync_payment(booking):
        booking.status = Booking.CANCELLED
        booking.save(update_fields=["status"])
        messages.success(request, "Booking cancelled and the slot has been released.")
    elif booking.status == Booking.CONFIRMED:
        messages.error(request, "This booking is already paid. Please contact us to cancel it.")
    return redirect("my_bookings")


@login_required(login_url='user_login_page')
def payment_success(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    sync_payment(booking)
    if booking.status != Booking.CONFIRMED:
        return redirect("payment_failed", booking_id=booking.id)
    return render(request, "payment_success.html", {"booking": booking})


@login_required(login_url='user_login_page')
def payment_failed(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    if sync_payment(booking):
        return redirect("payment_success", booking_id=booking.id)
    return render(request, "payment_failed.html", {"booking": booking})


# 🟣 About Page
def about(request):
    return render(request, "about.html")


# 🟢 Contact Page
def contact(request):
    return render(request, "contact.html")


# 🟤 Service Listing
def service(request):
    services = serviceDB.objects.all()
    return render(request, "service.html", {"services": services})


# 🟡 Pricing
def price(request):
    services = serviceDB.objects.all()
    return render(request, "price.html", {"services": services})


# ✅ My Bookings
@login_required(login_url='user_login_page')
def my_bookings(request):
    bookings = list(Booking.objects.filter(user=request.user).select_related('service'))
    for b in bookings:
        sync_payment(b)  # picks up payments whose confirmation page never loaded
    return render(request, "my_bookings.html", {"bookings": bookings})



# ✅ Pet Form (Booking Page)
@login_required(login_url='user_login_page')
def pet(request, service_id):
    user = request.user
    service = get_object_or_404(serviceDB, id=service_id)


    context = {
        "username": request.user.name if hasattr(request.user, "name") else request.user.email,
        "service_name": service.servicename,
        "service_price": service.price,
        "service_id": service.id,
        "today": timezone.localdate().isoformat(),
    }

    return render(request, "pet.html", context)


# 🧾 Register (old fallback)
def saveuser(request):
    if request.method == "POST":
        a = request.POST.get('sname')
        b = request.POST.get('semail')
        c = request.POST.get('password')
        registrationdb.objects.create(name=a, email=b, password=c)
        return redirect('user_login_page')
    return redirect('register')


@login_required(login_url='user_login_page')
def booked_slots(request, service_id):
    """Return JSON of booked slots for a given service and date (for all users)"""
    date_str = request.GET.get('date')
    if not date_str:
        return JsonResponse({"slots": []})

    try:
        date_obj = dt.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return JsonResponse({"slots": []})

    # Slots taken by anyone: confirmed bookings + unexpired payment holds
    bookings = Booking.active().filter(service_id=service_id, date=date_obj)
    slots = list(bookings.values_list('time_slot', flat=True))
    
    # Normalize slots to prevent comparison issues
    slots = [s.strip().upper() for s in slots]

    return JsonResponse({"slots": slots})

