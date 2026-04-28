def save_profile(backend, user, response, *args, **kwargs):
    """Social auth pipeline: save profile data from OAuth providers."""
    if backend.name == 'google-oauth2':
        if not user.avatar and response.get('picture'):
            user.avatar = response['picture']
        if not user.first_name:
            user.first_name = response.get('given_name', '')
        if not user.last_name:
            user.last_name = response.get('family_name', '')
        user.email_verified = True
        user.save(update_fields=['avatar', 'first_name', 'last_name', 'email_verified'])

    elif backend.name == 'facebook':
        if not user.first_name:
            user.first_name = response.get('first_name', '')
        if not user.last_name:
            user.last_name = response.get('last_name', '')
        user.email_verified = True
        user.save(update_fields=['first_name', 'last_name', 'email_verified'])
