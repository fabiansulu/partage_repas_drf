from django.db.models import Avg
from django.utils import timezone
from .models import Review, ReviewTarget


class ReviewService:

    @staticmethod
    def update_target_rating(review: Review) -> None:
        """Update denormalized average rating on the target object."""
        if review.target == ReviewTarget.MEAL and review.meal:
            agg = Review.objects.filter(meal=review.meal, is_visible=True).aggregate(avg=Avg('rating'))
            review.meal.average_rating = agg['avg'] or 0
            review.meal.total_ratings = Review.objects.filter(meal=review.meal, is_visible=True).count()
            review.meal.save(update_fields=['average_rating', 'total_ratings'])

        elif review.target in (ReviewTarget.SELLER, ReviewTarget.DELIVERY) and review.reviewed_user:
            agg = Review.objects.filter(reviewed_user=review.reviewed_user, is_visible=True).aggregate(avg=Avg('rating'))
            review.reviewed_user.average_rating = agg['avg'] or 0
            review.reviewed_user.total_ratings = Review.objects.filter(
                reviewed_user=review.reviewed_user, is_visible=True
            ).count()
            review.reviewed_user.save(update_fields=['average_rating', 'total_ratings'])

        elif review.target == ReviewTarget.SHOP and review.shop:
            agg = Review.objects.filter(shop=review.shop, is_visible=True).aggregate(avg=Avg('rating'))
            review.shop.average_rating = agg['avg'] or 0
            review.shop.total_ratings = Review.objects.filter(shop=review.shop, is_visible=True).count()
            review.shop.save(update_fields=['average_rating', 'total_ratings'])
