# NewsMoose/urls.py
from django.urls import path
from . import views

'''
This represents the url patterns for the News app.
'''

urlpatterns = [

    # Welcome path
    path("", views.welcome, name="welcome"),

    # Registration path
    path("register/", views.register_user, name="register"),

    # Login path
    path("login/", views.login_user, name="login"),

    # Logout path
    path("logout/", views.logout_user, name="logout"),

    # Request password reset path
    path("request_reset/", views.send_password_reset, name="request_reset"),

    # User reset password path
    path("reset/<str:token>/", views.reset_password, name="reset_password"),

    # Editor home path
    path("editor_home/", views.editor_home, name="editor_home"),

    # Reader home path
    path("reader_home/", views.reader_home, name="reader_home"),

    # Reader subscriptions path
    path("subscriptions/", views.reader_subscriptions, name="subscriptions"),

    # Reader unsubscribes path
    path(
        "unsubscribe/<str:sub_type>/<int:pk>/",
        views.reader_unsubscribe,
        name="unsubscribe"
    ),

    # View article path
    path(
        "article/<int:pk>/",
        views.view_article,
        name="view_article"
    ),

    # View newsletter path
    path(
        "newsletter/<int:pk>/",
        views.view_newsletter,
        name="view_newsletter"
    ),

    # View publisher path
    path(
        "publisher/<int:pk>/",
        views.view_publisher,
        name="view_publisher"
    ),

    # Journalist home path
    path(
        "journalist_home/",
        views.journalist_home,
        name="journalist_home"
    ),

    # Journalist work in progress path
    path(
        "journalist_wip/",
        views.journalist_wip,
        name="journalist_wip"
    ),

    # Create independent article path
    path(
        "article/create/",
        views.create_article,
        name="create_independent_article"
    ),

    # Create publisher article path
    path(
        "publisher/<int:pub_pk>/article/create/",
        views.create_article,
        name="create_publisher_article"
    ),

    # Update article path
    path(
        "article/<int:art_pk>/edit/",
        views.update_article,
        name="update_article"
    ),

    # Delete article path
    path(
        "article/<int:pk>/delete/",
        views.delete_article,
        name="delete_article"
    ),

    # Review and approval of article path
    path(
        "article/<int:pk>/editor_article_review/",
        views.review_article,
        name="review_article"
    ),

    # Create independent newsletter path
    path(
        "newsletter/create/",
        views.create_newsletter,
        name="create_independent_newsletter"
    ),

    # Create publisher newsletter path
    path(
        "publisher/<int:pub_pk>/newsletter/create/",
        views.create_newsletter,
        name="create_publisher_newsletter"
    ),

    # Update newsletter path
    path(
        "newsletter/<int:pk>/edit/",
        views.update_newsletter,
        name="update_newsletter"
    ),

    # Delete newsletter path
    path(
        "newsletter/<int:pk>/delete/",
        views.delete_newsletter,
        name="delete_newsletter"
    ),

    # Review and approve newsletter path
    path(
        "newsletter/<int:pk>/editor_newsletter_review",
        views.review_newsletter,
        name="review_newsletter"
    ),

    # Create publisher path
    path(
        "publisher/create/",
        views.create_publisher,
        name="create_publisher"
    ),

    # Update publisher path
    path(
        "publisher/<int:pk>/edit/",
        views.update_publisher,
        name="update_publisher"
    ),

    # Delete publisher path
    path(
        "publisher/<int:pk>/delete/",
        views.delete_publisher,
        name="delete_publisher"
    ),

    # API PATHS

    # Register user API path
    path("api/register/", views.register_user_api, name="register_user_api"),

    # View all articles API path
    path("api/articles/", views.view_articles_api, name="view_articles_api"),

    # Reader view subscribed articles
    path(
        "api/articles/subscribed/",
        views.view_sub_articles_api,
        name="view_sub_articles_api"
    ),

    # View single article API path
    path(
        "api/articles/<int:pk>/",
        views.view_single_article_api,
        name="view_single_article_api"
    ),

    # Create article API path
    path(
        "api/articles/create/",
        views.create_article_api,
        name="create_article_api"
    ),

    # Update article API path
    path(
        "api/articles/<int:pk>/update/",
        views.update_article_api,
        name="update_article_api"
    ),

    # Delete article API path
    path(
        "api/articles/<int:pk>/delete/",
        views.delete_article_api,
        name="delete_article_api"
    ),

    # Approve article confirmation API path
    path(
         "api/article/approved/",
         views.approved_article_api,
         name="approved_article_api"
    ),
]
