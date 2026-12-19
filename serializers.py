from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from .models import Category, Event

User = get_user_model()


class UserSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name"]


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]


class EventSerializer(serializers.ModelSerializer):
    # READ: nested objects (cheap because the view uses select_related)
    category = CategorySerializer(read_only=True)
    organizer = UserSummarySerializer(read_only=True)
    attendee_count = serializers.IntegerField(source="attendees.count", read_only=True)

    # WRITE: client sends just the category id
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source="category", write_only=True
    )

    class Meta:
        model = Event
        fields = [
            "id", "title", "description", "venue", "start_date",
            "price", "max_capacity", "is_active",
            "category", "category_id", "organizer", "attendee_count",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    # field-level validation
    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError("Price cannot be negative.")
        return value

    def validate_max_capacity(self, value):
        if value < 1:
            raise serializers.ValidationError("max_capacity must be at least 1.")
        return value

    # object-level validation
    def validate(self, attrs):
        start = attrs.get("start_date")
        if start and self.instance is None and start < timezone.now():
            raise serializers.ValidationError({"start_date": "Event must start in the future."})
        return attrs


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "email", "password", "first_name", "last_name"]

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)  # hashes the password
