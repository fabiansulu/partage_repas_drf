from django.db import models


class UserRole(models.TextChoices):
    BUYER = 'buyer', 'Acheteur'
    SELLER = 'seller', 'Cuisinier / Vendeur'
    DELIVERY = 'delivery', 'Livreur'
    SHOP_OWNER = 'shop_owner', 'Propriétaire de magasin'
    ADMIN = 'admin', 'Administrateur'


class VerificationStatus(models.TextChoices):
    PENDING = 'pending', 'En attente'
    VERIFIED = 'verified', 'Vérifié'
    REJECTED = 'rejected', 'Rejeté'
