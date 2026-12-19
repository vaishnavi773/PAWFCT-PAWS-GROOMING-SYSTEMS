from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404

from adminstration.models import serviceDB


def _parse_price(raw):
    """Return a Decimal for a non-empty price string, None for blank, or raise ValueError."""
    raw = (raw or '').strip()
    if not raw:
        return None
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError("Price must be a number")
    if value < 0:
        raise ValueError("Price cannot be negative")
    return value


def home_view(request):
    return render(request, 'index.html')


def add_service(request):
    return render(request, "add service.html")


def save_ser(request):
    if request.method != "POST":
        return redirect('add_service')

    name = (request.POST.get('name') or '').strip()
    description = request.POST.get('description') or 'Not Provided'
    image = request.FILES.get('image')

    if not name:
        messages.error(request, "Service name is required")
        return redirect('add_service')
    try:
        price = _parse_price(request.POST.get('price'))
    except ValueError as e:
        messages.error(request, str(e))
        return redirect('add_service')

    obj = serviceDB(servicename=name, description=description, price=price)
    if image:
        obj.image = image
    obj.save()
    messages.success(request, "Service saved successfully")
    return redirect('add_service')


def display_ser(request):
    ser = serviceDB.objects.all()
    return render(request, "display_service.html", {'ser': ser})


def edit_ser(request, ser_id):
    ser = get_object_or_404(serviceDB, id=ser_id)
    return render(request, "edit_service.html", {'ser': ser})


def update_ser(request, ser_id):
    ser = get_object_or_404(serviceDB, id=ser_id)
    if request.method != "POST":
        return redirect('edit_ser', ser_id=ser_id)

    try:
        price = _parse_price(request.POST.get('price'))
    except ValueError as e:
        messages.error(request, str(e))
        return redirect('edit_ser', ser_id=ser_id)

    ser.servicename = (request.POST.get('name') or ser.servicename).strip()
    ser.description = request.POST.get('description') or 'Not Provided'
    ser.price = price
    image = request.FILES.get('image')
    if image:
        ser.image = image  # saved under MEDIA_ROOT/services/ via upload_to
    ser.save()
    messages.success(request, "Service updated successfully")
    return redirect('display_ser')


def delete_ser(request, ser_id):
    serviceDB.objects.filter(id=ser_id).delete()
    messages.success(request, "Deleted successfully")
    return redirect('display_ser')


def site_settings(request):
    from .forms import SiteSettingsForm
    from .models import SiteSettings

    settings_obj = SiteSettings.load()
    if request.method == "POST":
        form = SiteSettingsForm(request.POST, request.FILES, instance=settings_obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Website details updated")
            return redirect('site_settings')
    else:
        form = SiteSettingsForm(instance=settings_obj)
    return render(request, "site_settings.html", {'form': form})


def gallery(request):
    from .forms import GalleryImageForm
    from .models import GalleryImage

    if request.method == "POST":
        form = GalleryImageForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Photo added to the gallery")
            return redirect('gallery')
    else:
        form = GalleryImageForm()
    return render(request, "gallery_admin.html", {'form': form, 'photos': GalleryImage.objects.all()})


def delete_gallery_image(request, photo_id):
    from .models import GalleryImage

    if request.method == "POST":
        photo = get_object_or_404(GalleryImage, id=photo_id)
        photo.image.delete(save=False)
        photo.delete()
        messages.success(request, "Photo removed")
    return redirect('gallery')


def bookings_admin(request):
    from django.db.models import Sum
    from Frontendcore.models import Booking

    status = request.GET.get('status', '')
    bookings = Booking.objects.select_related('service', 'user')
    if status == 'Pending Payment':
        bookings = bookings.filter(status=Booking.PENDING, created_at__gte=Booking.hold_cutoff())
    elif status == 'Expired':
        bookings = bookings.filter(status=Booking.PENDING, created_at__lt=Booking.hold_cutoff())
    elif status:
        bookings = bookings.filter(status=status)
    paid = Booking.objects.filter(status=Booking.CONFIRMED, razorpay_payment_id__gt='')
    return render(request, "bookings_admin.html", {
        'bookings': bookings[:300],
        'status': status,
        'statuses': ['Confirmed', 'Pending Payment', 'Expired', 'Cancelled', 'Payment Failed'],
        'total_collected': paid.aggregate(total=Sum('amount'))['total'] or 0,
        'paid_count': paid.count(),
    })
