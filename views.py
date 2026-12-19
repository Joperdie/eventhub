from django.contrib.auth import get_user_model
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, generics, permissions, viewsets

from .models import Category, Event
from .permissions import IsOrganizerOrReadOnly
from .serializers import CategorySerializer, EventSerializer, RegisterSerializer


class EventViewSet(viewsets.ModelViewSet):
    """
    list     GET    /api/events/
    create   POST   /api/events/          -> 201
    retrieve GET    /api/events/{id}/     -> 200 / 404
    update   PUT    /api/events/{id}/
    partial  PATCH  /api/events/{id}/
    destroy  DELETE /api/events/{id}/     -> 204
    """

    serializer_class = EventSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOrganizerOrReadOnly]

    # Filtering: ?category__slug=web-dev&is_active=true
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = {
        "category__slug": ["exact"],
        "is_active": ["exact"],
        "price": ["lt", "lte", "gte"],
        "start_date": ["gte", "lte"],
    }
    search_fields = ["title", "description", "venue"]   # ?search=django
    ordering_fields = ["start_date", "price", "title"]  # ?ordering=-price

    def get_queryset(self):
        # N+1 fix applied to the API too
        qs = Event.objects.with_related()
        # Business-logic filter: ?cheap_or_webdev=true  (Q object OR)
        if self.request.query_params.get("cheap_or_webdev") == "true":
            qs = qs.filter(Q(price__lt=50) | Q(category__slug="web-dev"))
        return qs

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)  # organizer = logged-in user


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    lookup_field = "slug"  # /api/categories/web-dev/


class RegisterView(generics.CreateAPIView):
    queryset = get_user_model().objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
