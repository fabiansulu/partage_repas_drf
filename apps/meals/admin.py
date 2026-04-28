from django.contrib import admin
from .models import Meal, MealImage, Category, Favorite, WeeklySubscription


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'parent', 'is_active', 'order']
    list_filter = ['is_active']
    prepopulated_fields = {'slug': ('name',)}


class MealImageInline(admin.TabularInline):
    model = MealImage
    extra = 1
    max_num = 5


@admin.register(Meal)
class MealAdmin(admin.ModelAdmin):
    list_display = ['name', 'seller', 'category', 'price', 'status', 'is_last_minute', 'is_solidarity', 'available_quantity']
    list_filter = ['status', 'is_last_minute', 'is_solidarity', 'category']
    search_fields = ['name', 'seller__email', 'seller__first_name']
    inlines = [MealImageInline]
    prepopulated_fields = {'slug': ('name',)}
