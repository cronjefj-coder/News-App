# NewsMoose/models.py
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings

'''
Models for the News application is created here.
'''


class CustomUser(AbstractUser):
    '''
    To allow for django authentication for users and additional custom fields,
    the AbstractUser model is used.

    Fields:
    - User fields(not shown): From django authenticated user model, the
      username, email and password fields are available.
    - publisher_subscriptions: ManyToManyField to Publisher model showing
      reader subscriptions to publishers.
    - journalist_subscriptions: ManyToManyField to Journalist users for readers
      showing subscriptions to independent journalists.
    - articles_published: To show independantly published articles for
      journalists.
    - newsletters_published: To show independantly published newsletters for
      journalists.

    Methods:
    - __str__: Returns a string representation of the username.
    '''

    # Reader only fields (see NewsMoose/views.py resigterUser)
    publisher_subscriptions = models.ManyToManyField(
        'Publisher',
        blank=True,
        related_name="publisher_subscribers"
    )
    journalist_subscriptions = models.ManyToManyField(
        'self',
        symmetrical=False,
        blank=True,
        related_name="journalist_subscribers"
    )

    
    def __str__(self):
        return self.username


class Article(models.Model):
    '''
    Model for storing articles.

    Fields:
    - title: Title of article.
    - content: content of article.
    - author: Journalist that wrote the article.
    - created_at: Date and time article was written.
    - approved: Boolean to state if an article was approved by an editor or not
    - publisher: The publisher if the article was published by that publisher.

    Methods:
    - __str__: Returns a string representation the title of the article.

    Subclass:
    - Meta: Permissions for users interacting with the Article model.
    '''

    title = models.CharField(max_length=255)
    content = models.TextField()
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="articles"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    approved = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        default="DRAFT"
    )
    publisher = models.ForeignKey(
        'Publisher',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publisher_articles"
    )
    editor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="review_articles"
    )


    def __str__(self):
        return self.title

    class Meta:
        default_permissions = ()
        permissions = [
            ("add_article", "Can add articles"),
            ("update_article", "Can update articles"),
            ("delete_article", "Can delete articles"),
            ("view_article", "Can view articles"),
            ("approve_article", "Can approve articles"),
        ]


class Publisher(models.Model):
    '''
    Model for storing publishers.

    Fields:
    - name: Publisher name.
    - description: Description of publisher.
    - editors: ManyToManyField for editors belonging to publisher.
    - journalists: ManyToManyField for journalists belonging to publisher.
    - approved: BooleanField for approval by admin to create publisher.

    Methods:
    - __str__: Returns a string representation of publisher name.

    Subclass:
    - Meta: Permissions for users to interact with the publisher model.
    '''

    name = models.CharField(max_length=255)
    description = models.TextField()
    editors = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="editors"
    )
    journalists = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="journalists"
    )
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="managers"
    )


    def __str__(self):
        return self.name

    class Meta:
        default_permissions = ()
        permissions = [
            ("view_publisher", "Can view publisher"),
            ("add_publisher", "Can create publisher"),
            ("delete_publisher", "Can delete publisher"),
            ("update_publisher", "Can update publisher"),
        ]


class Newsletter(models.Model):
    '''
    Model for storing newsletters.

    Fields:
    - title: Title of the newsletter.
    - description: Description of the newsletter.
    - created_at: Date and time the newsletter was created.
    - author: The author of the newsletter.
    - articles: ManyToManyField to Article model for articles in newsletter.

    Methods:
    - __str__: Returns a string representation of the newsletter title.

    Subclass:
    - Meta: Permissions for users interacting with the Newsletter model.
    '''

    title = models.CharField(max_length=255)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="newsletter_author"
    )
    status = models.CharField(
        max_length=20,
        default="DRAFT"
    )
    approved=models.BooleanField(default=False)
    articles = models.ManyToManyField(
        Article,
        blank=True,
        related_name="newsletter_articles"
    )
    publisher = models.ForeignKey(
        'Publisher',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="publisher_newsletters"
    )
    editor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="review_newsletters"
    )


    def __str__(self):
        return self.title


    class Meta:
        default_permissions = ()
        permissions = [
            ("add_newsletter", "Can add newsletter"),
            ("update_newsletter", "Can edit newsletter"),
            ("delete_newsletter", "Can delete newsletter"),
            ("view_newsletter", "Can view newsletter"),
            ("approve_newsletter", "Can approve newsletter"),
        ]            


class ResetToken(models.Model):
    '''
    Model for storing tokens for use in resetting passwords.

    Fields:
    - user: User from the CustomUser model.
    - token: Token generated from utils.gen_reset_url(user).
    - expiry_date: Date and time when token expires.
    - used: Boolean field to determine is a token was used or not.

    - __str__: Returns a string representation of the model.
    '''

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE)
    token = models.CharField(max_length=500)
    expiry_date = models.DateTimeField()
    used = models.BooleanField(default=False)


    def __str__(self):
        return f"ResetToken(user={self.user.username}, token={self.token[:10]}..., used={self.used})"
 
        
