from django.contrib.auth.password_validation import validate_password
from django.contrib.gis.geos import Point
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import User, SellerProfile, DeliveryProfile, UserAddress
from .constants import UserRole


# ============================================================
# JWT Custom Claims
# ============================================================
class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['email'] = user.email
        token['role'] = user.role
        token['full_name'] = user.full_name
        token['email_verified'] = user.email_verified
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user
        user.update_last_login()
        data['user'] = {
            'id': str(user.id),
            'email': user.email,
            'role': user.role,
            'full_name': user.full_name,
            'email_verified': user.email_verified,
            'avatar': user.avatar.url if user.avatar else None,
        }
        return data


# ============================================================
# Registration
# ============================================================
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password], min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    role = serializers.ChoiceField(
        choices=[UserRole.BUYER, UserRole.SELLER, UserRole.DELIVERY, UserRole.SHOP_OWNER],
        default=UserRole.BUYER
    )

    class Meta:
        model = User
        fields = ['email', 'password', 'password_confirm', 'first_name', 'last_name', 'phone_number', 'role']

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': "Les mots de passe ne correspondent pas."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        return User.objects.create_user(**validated_data)


# ============================================================
# User Profile
# ============================================================
class UserProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    latitude = serializers.SerializerMethodField()
    longitude = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'full_name',
            'phone_number', 'role', 'bio', 'avatar',
            'latitude', 'longitude', 'address', 'city', 'country',
            'average_rating', 'total_ratings',
            'email_verified', 'phone_verified',
            'verification_status', 'preferred_language',
            'created_at',
        ]
        read_only_fields = [
            'id', 'email', 'role', 'average_rating', 'total_ratings',
            'email_verified', 'phone_verified', 'verification_status', 'created_at',
        ]

    def get_full_name(self, obj):
        return obj.full_name

    def get_latitude(self, obj):
        return obj.location.y if obj.location else None

    def get_longitude(self, obj):
        return obj.location.x if obj.location else None


class UpdateUserProfileSerializer(serializers.ModelSerializer):
    latitude = serializers.FloatField(required=False, write_only=True)
    longitude = serializers.FloatField(required=False, write_only=True)

    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'phone_number', 'bio', 'avatar',
            'latitude', 'longitude', 'address', 'city', 'country',
            'preferred_language', 'fcm_token',
        ]

    def update(self, instance, validated_data):
        lat = validated_data.pop('latitude', None)
        lng = validated_data.pop('longitude', None)
        if lat is not None and lng is not None:
            validated_data['location'] = Point(lng, lat, srid=4326)
        return super().update(instance, validated_data)


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(required=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': "Les mots de passe ne correspondent pas."})
        return attrs

    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Le mot de passe actuel est incorrect.")
        return value


# ============================================================
# Email & Password Reset
# ============================================================
class EmailVerificationSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(required=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({'new_password_confirm': "Les mots de passe ne correspondent pas."})
        return attrs


# ============================================================
# Seller Profile
# ============================================================
class SellerProfileSerializer(serializers.ModelSerializer):
    user = UserProfileSerializer(read_only=True)

    class Meta:
        model = SellerProfile
        fields = [
            'id', 'user', 'business_name', 'siret_number',
            'kitchen_description', 'certifications', 'specialties',
            'stripe_onboarding_complete', 'operating_hours',
            'total_orders_fulfilled', 'total_revenue',
        ]
        read_only_fields = ['id', 'user', 'stripe_onboarding_complete', 'total_orders_fulfilled', 'total_revenue']


class UpdateSellerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = SellerProfile
        fields = ['business_name', 'siret_number', 'kitchen_description', 'certifications', 'specialties', 'operating_hours']


# ============================================================
# Delivery Profile
# ============================================================
class DeliveryProfileSerializer(serializers.ModelSerializer):
    user = UserProfileSerializer(read_only=True)

    class Meta:
        model = DeliveryProfile
        fields = [
            'id', 'user', 'vehicle_type', 'license_plate',
            'is_available', 'total_deliveries', 'total_earnings',
        ]
        read_only_fields = ['id', 'user', 'total_deliveries', 'total_earnings']


# ============================================================
# User Address
# ============================================================
class UserAddressSerializer(serializers.ModelSerializer):
    latitude = serializers.SerializerMethodField()
    longitude = serializers.SerializerMethodField()
    lat_input = serializers.FloatField(required=False, write_only=True)
    lng_input = serializers.FloatField(required=False, write_only=True)

    class Meta:
        model = UserAddress
        fields = [
            'id', 'label', 'street', 'city', 'postal_code', 'country',
            'latitude', 'longitude', 'lat_input', 'lng_input',
            'is_default', 'instructions', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_latitude(self, obj):
        return obj.location.y if obj.location else None

    def get_longitude(self, obj):
        return obj.location.x if obj.location else None

    def validate(self, attrs):
        lat = attrs.get('lat_input')
        lng = attrs.get('lng_input')
        if lat is None or lng is None:
            raise serializers.ValidationError("lat_input et lng_input sont requis.")
        return attrs

    def create(self, validated_data):
        lat = validated_data.pop('lat_input')
        lng = validated_data.pop('lng_input')
        validated_data['location'] = Point(lng, lat, srid=4326)
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)

    def update(self, instance, validated_data):
        lat = validated_data.pop('lat_input', None)
        lng = validated_data.pop('lng_input', None)
        if lat is not None and lng is not None:
            validated_data['location'] = Point(lng, lat, srid=4326)
        return super().update(instance, validated_data)
