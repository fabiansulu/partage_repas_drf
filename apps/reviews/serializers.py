from rest_framework import serializers
from .models import Review, ReviewTarget
from apps.accounts.serializers import UserProfileSerializer


class ReviewSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.CharField(source='reviewer.full_name', read_only=True)
    reviewer_avatar = serializers.ImageField(source='reviewer.avatar', read_only=True)

    class Meta:
        model = Review
        fields = [
            'id', 'reviewer_name', 'reviewer_avatar', 'target',
            'meal', 'reviewed_user', 'shop',
            'rating', 'comment', 'is_visible',
            'seller_response', 'seller_responded_at',
            'created_at',
        ]
        read_only_fields = ['id', 'reviewer_name', 'reviewer_avatar', 'seller_responded_at', 'created_at']


class CreateReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ['order', 'target', 'meal', 'reviewed_user', 'shop', 'rating', 'comment']

    def validate(self, attrs):
        request = self.context['request']
        user = request.user
        order = attrs.get('order')

        # Only buyers can review; order must be delivered
        if order and order.buyer != user:
            raise serializers.ValidationError("Vous ne pouvez noter que vos propres commandes.")
        if order and order.status != 'delivered':
            raise serializers.ValidationError("Vous pouvez noter uniquement les commandes livrées.")

        return attrs

    def create(self, validated_data):
        validated_data['reviewer'] = self.context['request'].user
        review = super().create(validated_data)

        # Update target's average rating
        from .services import ReviewService
        ReviewService.update_target_rating(review)
        return review


class SellerResponseSerializer(serializers.Serializer):
    seller_response = serializers.CharField(max_length=1000)
