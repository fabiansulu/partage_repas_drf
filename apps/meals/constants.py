from django.db import models


class MealStatus(models.TextChoices):
    DRAFT = 'draft', 'Brouillon'
    ACTIVE = 'active', 'Disponible'
    SOLD_OUT = 'sold_out', 'Épuisé'
    PAUSED = 'paused', 'En pause'
    ARCHIVED = 'archived', 'Archivé'


class AllergenType(models.TextChoices):
    GLUTEN = 'gluten', 'Gluten'
    CRUSTACEANS = 'crustaceans', 'Crustacés'
    EGGS = 'eggs', 'Œufs'
    FISH = 'fish', 'Poisson'
    PEANUTS = 'peanuts', 'Arachides'
    SOY = 'soy', 'Soja'
    MILK = 'milk', 'Lait'
    NUTS = 'nuts', 'Fruits à coque'
    CELERY = 'celery', 'Céleri'
    MUSTARD = 'mustard', 'Moutarde'
    SESAME = 'sesame', 'Sésame'
    SULPHITES = 'sulphites', 'Sulfites'
    LUPIN = 'lupin', 'Lupin'
    MOLLUSCS = 'molluscs', 'Mollusques'


class DietaryLabel(models.TextChoices):
    VEGETARIAN = 'vegetarian', 'Végétarien'
    VEGAN = 'vegan', 'Vegan'
    HALAL = 'halal', 'Halal'
    KOSHER = 'kosher', 'Casher'
    GLUTEN_FREE = 'gluten_free', 'Sans gluten'
    ORGANIC = 'organic', 'Bio'
    LACTOSE_FREE = 'lactose_free', 'Sans lactose'
    LOW_SUGAR = 'low_sugar', 'Faible en sucre'
