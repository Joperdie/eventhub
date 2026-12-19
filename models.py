from django.conf import settings
from django.db import models
from django.db.models import Count, F


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)  # unique => indexed

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class EventQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def with_related(self):
        # Task 3 (N+1 fix):
        # select_related -> SQL JOIN for single-valued FKs (category, organizer)
        # prefetch_related -> 1 extra query for the M2M (attendees)
        return self.select_related("category", "organizer").prefetch_related("attendees")

    def overbooked(self):
        # Task 3: registered attendees exceed max_capacity (F expression)
        return self.annotate(attendee_count=Count("attendees", distinct=True)).filter(
            attendee_count__gt=F("max_capacity")
        )


class EventManager(models.Manager.from_queryset(EventQuerySet)):
    """Custom manager: Event.objects.active_with_details()"""

    def active_with_details(self):
        return self.get_queryset().active().with_related()


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="events")
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,  # never import User directly
        on_delete=models.CASCADE,
        related_name="organized_events",
    )
    attendees = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="attended_events", blank=True
    )
    venue = models.CharField(max_length=200, blank=True)
    start_date = models.DateTimeField(db_index=True)   # B-Tree index: sort/filter by date
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0, db_index=True)
    max_capacity = models.PositiveIntegerField()
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = EventManager()

    class Meta:
        ordering = ["start_date"]
        indexes = [models.Index(fields=["is_active", "start_date"])]  # composite index

    def __str__(self):
        return self.title
