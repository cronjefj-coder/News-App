# NewsMoose/utils.py
import secrets
from .models import ResetToken
from datetime import timedelta
from django.utils import timezone
from hashlib import sha1
from django.core.mail import EmailMessage
from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from email import policy


def gen_reset_url(user):
    '''
    This function generates a secure token and url to be used by users to reset
    their passwords. The token is stored in the ResetToken model linked to the
    user.

    Parameters:
    - user: The user requesting a reset identified via the email address
      provided.

    Returns:
    The function returns a url containing the secure token.
    '''

    domain = 'http://127.0.0.1:8000/'
    url = f'{domain}/reset/'
    token = str(secrets.token_urlsafe(16))
    expiry_date = timezone.now() + timedelta(minutes=10)
    reset_token = ResetToken.objects.create(
        user=user,
        token=sha1(token.encode()).hexdigest(),
        expiry_date=expiry_date
    )
    url += f'{token}/'

    return url


def build_email(user, reset_url):
    '''
    This function uses Django's built in EmailMessage() function to construct
    an email to the user containing the reset url.

    Parameters:
    - user: The user requesting a reset identified via the email address
      provided.
    - reset_url: The url containing the secure token.

    Returns:
    The function returns the generated email.
    '''

    user_email = user.email
    domain_email = 'admin@newsmoose.com'
    subject = 'Password Reset'
    body = (
        f'Hi {user.username},\n\nHere is the link to reset your password:\n'
        f'{reset_url}'
    )

    email = EmailMessage(subject, body, domain_email, [user_email])
    return email


def change_user_password(username, new_password):
    '''
    This function changes the user password when requested from the reset
    password link. It updates and saves the new password to the database.

    Parameters:
    - username: The username of the user requesting the change in password.
    - new_password: The new password provided from the reset password form by
      the user.

    Returns:
    The function does not return anything but updates and saves the password
    for the user to the database.
    '''

    User = get_user_model()
    
    user = User.objects.get(username=username)
    user.set_password(new_password)
    user.save()


def email_article(article):
    '''
    Function to email published article to subscribers.

    Parameters:
    - article: The published article to be mailed.

    Returns:
    Nothing is returned.
    '''

    if article.publisher:
        subscribers = (
            article.publisher.publisher_subscribers.all()
        )
    else:
        subscribers = (
            article.author.journalist_subscribers.all()
        )

    for subscriber in subscribers:
        if not subscriber.email:
            continue

        user_email = subscriber.email
        domain_email = "admin@newsmoose.com"
        subject = "New article published!"
        context = {'subscriber': subscriber, 'article': article,}
        body = render_to_string("emails/article_email.txt", context)

        email = EmailMessage(subject, body, domain_email, [user_email])
        email.policy = policy.default.clone(cte_type='8bit')

        email.send()
        
