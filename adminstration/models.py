from django.db import models


# Fields must stay in sync with migration 0002 (and the existing database).
class serviceDB(models.Model):
    servicename = models.CharField(max_length=200)
    description = models.TextField(default='Not Provided')
    image = models.ImageField(upload_to='services/', default='default.jpg')
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return self.servicename


class SiteSettings(models.Model):
    """Business details shown across the website (header, footer, contact).

    There is only ever one row; use SiteSettings.load() to get it.
    Leave a field blank to hide it on the website.
    """
    business_name = models.CharField(max_length=100, default='PetLover')
    owner_name = models.CharField('owner / proprietor name', max_length=100, blank=True)
    about_text = models.TextField(
        'short description (footer)', blank=True,
        default='Professional grooming, bathing and care for your dogs and cats. '
                'Book a slot online and let our groomers take care of the rest.')
    address = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=20, blank=True, help_text='e.g. +91 98xxx xxxxx')
    whatsapp = models.CharField('WhatsApp number', max_length=20, blank=True,
                                help_text='Leave blank if same as phone')
    email = models.EmailField(blank=True)
    opening_hours = models.CharField(max_length=100, blank=True, default='8.00AM - 9.00PM')
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    twitter_url = models.URLField('X / Twitter URL', blank=True)
    linkedin_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)

    # Home page content (images are optional: built-in photos are used when empty)
    hero_title = models.CharField(max_length=120, default='Pampered Pets, Happy Pet Parents')
    hero_subtitle = models.CharField(
        max_length=255, blank=True,
        default='Grooming, bathing and spa care for your dogs and cats. Pick a slot online and pay securely with UPI or card.')
    hero_image = models.ImageField('home banner image', upload_to='site/', blank=True,
                                   help_text='Wide photo, at least 1600 x 800 px')
    about_title = models.CharField(max_length=120, default='Caring for your pet like family')
    about_body = models.TextField(
        blank=True,
        default='We are a local pet grooming studio for dogs and cats. From a quick nail trim to a full bath '
                'and brush, every service is done with patience and gentle handling, so your pet goes home '
                'clean, comfortable and happy.')
    about_image = models.ImageField('about section image', upload_to='site/', blank=True)

    class Meta:
        verbose_name = 'site settings'
        verbose_name_plural = 'site settings'

    def __str__(self):
        return 'Site settings'

    def save(self, *args, **kwargs):
        self.pk = 1  # keep a single row
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @staticmethod
    def _digits(number):
        return ''.join(ch for ch in number if ch.isdigit())

    @property
    def phone_link(self):
        """Value for a tel: link, e.g. +919876543210."""
        return ('+' if self.phone.strip().startswith('+') else '') + self._digits(self.phone)

    @property
    def whatsapp_link(self):
        """wa.me link; assumes an Indian number (+91) when no country code is given."""
        digits = self._digits(self.whatsapp or self.phone)
        if not digits:
            return ''
        if len(digits) == 10:
            digits = '91' + digits
        return f'https://wa.me/{digits}'

    @property
    def brand_parts(self):
        """Split the name for two-colour logo: 'PetLover' -> ('Pet', 'Lover'), 'Pawfect Paws' -> ('Pawfect', ' Paws')."""
        name = self.business_name.strip()
        if ' ' in name:
            first, rest = name.split(' ', 1)
            return first, ' ' + rest
        for i in range(1, len(name)):
            if name[i].isupper():
                return name[:i], name[i:]
        return name, ''

    @property
    def has_socials(self):
        return any([self.facebook_url, self.instagram_url, self.twitter_url, self.linkedin_url, self.youtube_url])


class GalleryImage(models.Model):
    """Photos shown in the home page gallery; managed from the admin panel."""
    image = models.ImageField(upload_to='gallery/')
    caption = models.CharField(max_length=100, blank=True)
    order = models.PositiveIntegerField(default=0, help_text='Smaller numbers appear first')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', '-created_at']

    def __str__(self):
        return self.caption or f'Gallery photo {self.pk}'
