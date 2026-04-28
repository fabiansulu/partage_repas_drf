import django_filters
from django.contrib.gis.geos import Point
from django.contrib.gis.measure import Distance
from django.contrib.gis.db.models.functions import Distance as DistanceFunc
from .models import Meal, Category
from .constants import MealStatus, DietaryLabel


class MealFilter(django_filters.FilterSet):
    """Advanced filtering for meals."""
    min_price = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
    max_price = django_filters.NumberFilter(field_name='price', lookup_expr='lte')
    category = django_filters.UUIDFilter(field_name='category__id')
    category_slug = django_filters.CharFilter(field_name='category__slug')
    seller = django_filters.UUIDFilter(field_name='seller__id')
    dietary = django_filters.MultipleChoiceFilter(
        choices=DietaryLabel.choices,
        method='filter_dietary'
    )
    allergen_free = django_filters.MultipleChoiceFilter(
        choices=[],
        method='filter_allergen_free'
    )
    is_last_minute = django_filters.BooleanFilter()
    is_solidarity = django_filters.BooleanFilter()
    max_prep_time = django_filters.NumberFilter(field_name='preparation_time', lookup_expr='lte')
    min_rating = django_filters.NumberFilter(field_name='average_rating', lookup_expr='gte')

    # Geo: find meals within X km of lat/lng
    lat = django_filters.NumberFilter(method='filter_geo')
    lng = django_filters.NumberFilter(method='filter_geo')
    radius_km = django_filters.NumberFilter(method='filter_geo')

    class Meta:
        model = Meal
        fields = ['status', 'is_last_minute', 'is_solidarity', 'category']

    def filter_dietary(self, queryset, name, value):
        for label in value:
            queryset = queryset.filter(dietary_labels__contains=[label])
        return queryset

    def filter_allergen_free(self, queryset, name, value):
        for allergen in value:
            queryset = queryset.exclude(allergens__contains=[allergen])
        return queryset

    def filter_geo(self, queryset, name, value):
        lat = self.data.get('lat')
        lng = self.data.get('lng')
        radius_km = self.data.get('radius_km', 10)
        if lat and lng:
            try:
                point = Point(float(lng), float(lat), srid=4326)
                queryset = queryset.filter(
                    location__distance_lte=(point, Distance(km=float(radius_km)))
                ).annotate(
                    distance=DistanceFunc('location', point)
                ).order_by('distance')
            except (TypeError, ValueError):
                pass
        return queryset
