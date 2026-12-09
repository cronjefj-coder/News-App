# NewsMoose/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import (
    get_user_model,
    authenticate,
    login,
    logout,
)
from django.contrib.auth.models import Group
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.contrib import messages
from .utils import (
    build_email,
    gen_reset_url,
    change_user_password,
    email_article,
)
from .models import (
    ResetToken,
    Article,
    Newsletter,
    Publisher,
)
from hashlib import sha1
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from rest_framework.decorators import (
    api_view,
    permission_classes,
    authentication_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
import requests
from rest_framework.authentication import TokenAuthentication
from rest_framework import status
from rest_framework.authtoken.models import Token
from .serializers import (RegisterUserSerializer, ArticleSerializer)

'''
Module for all the views used by NewsMoose application.
'''


def welcome(request):
    '''
    View showing the welcome page of the application.

    Parameters:
    - request: HTTP request object.

    Returns:
    Renders the welcome page template.
    '''

    # Fetch the latest 3 articles and newsletters
    articles = Article.objects.filter(
        approved=True
    ).order_by('-created_at')[:3]
    newsletters = Newsletter.objects.filter(
        approved=True
    ).order_by('-created_at')[:3]

    context = {
        'articles': articles,
        'newsletters': newsletters,
    }

    return render(request, "NewsMoose/welcome.html", context)


def register_user(request):
    '''
    View to register users and allow users to select role according to
    available groups.

    Parameters:
    - request: HTTP request object.

    Returns:
    Dashboard of specific role selected by the user after registration. Initial
    template rendered is the registration form.
    '''

    User = get_user_model()

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password')
        conf_pword = request.POST.get('conf_pword')
        role_id = request.POST.get('role_choice')

        # context ensuring values stay filled if user makes an error. This
        # improves user experience.
        context = {
            'groups': Group.objects.all(),
            'username_input': username,
            'email_input': email,
            'role_input': (
                int(role_id) if role_id and role_id.isdigit() else None
            ),
        }

        # Confirm all fields are completed
        if (
            not username
            or not email
            or not password
            or not conf_pword
            or not role_id
        ):
            messages.error(request, "Please complete all fields.")
            return render(request, "NewsMoose/register.html", context)

        # Check of passwords match
        if password != conf_pword:
            messages.error(request, "Passwords do not match.")
            return render(request, "NewsMoose/register.html", context)

        # Check if username exists
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists. Choose another.")
            return render(request, "NewsMoose/register.html", context)

        user = User.objects.create_user(
            username=username, email=email, password=password
        )

        try:
            role = Group.objects.get(id=role_id)
            user.groups.add(role)
        except Group.DoesNotExist:
            messages.error(request, "Group does not exist. Contact support.")

        user.save()
        messages.success(request, "Registration successful.")
        login(request, user)

        if user.groups.filter(name='Editor').exists():
            return redirect('editor_home')
        elif user.groups.filter(name='Reader').exists():
            return redirect('reader_home')
        else:
            return redirect('journalist_home')

    groups = Group.objects.all()
    return render(request, "NewsMoose/register.html", {'groups': groups})


def login_user(request):
    '''
    View to display login form for users.

    Parameters:
    - request: HTTP request object.

    Returns:
    Renders user group specific dashboard. Initial template rendered is the
    login form.
    '''

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            # Set the session to expire in 5 days
            request.session.set_expiry(432000)

            if user.groups.filter(name='Editor').exists():
                return redirect('editor_home')
            elif user.groups.filter(name='Reader').exists():
                return redirect('reader_home')
            elif user.is_superuser:
                return redirect('admin_home')
            else:
                return redirect('journalist_home')

        else:
            messages.error(request, "Invalid cridentials.")
            return render(request, "NewsMoose/login.html")

    return render(request, "NewsMoose/login.html")


def logout_user(request):
    '''
    View to logout user and terminate the session.

    Parameters:
    - request: HTTP request object.

    Returns:
    Returns the user to the welcome page.
    '''

    if request.user is not None:
        logout(request)
        return redirect('welcome')


def send_password_reset(request):
    '''
    View to request user email address to send a password reset token.

    Parameters:
    - request: HTTP request object.

    Returns:
    - Renders a confirmation page to confirm email sent to user or renders the
      form for user to input email on get request.
    '''

    if request.method == 'POST':
        user_email = request.POST.get('email')

        # try loop for token generation and email to user.
        try:
            User = get_user_model()
            user = User.objects.get(email=user_email)
            reset_url = gen_reset_url(user)
            email = build_email(user, reset_url)
            email.send()

            return render(request, 'NewsMoose/reset_email_sent.html', {
                'email': user_email
            })

        except ObjectDoesNotExist:
            return render(request, 'NewsMoose/reset_email_sent.html', {
                'email': user_email
            })

    return render(request, 'NewsMoose/request_password_reset.html')


def reset_password(request, token=None):
    '''
    View for user to reset password.

    Parameters:
    - request: HTTP request object.
    - token: Generated token from send_reset_email view.

    Returns:
    - Renders expiry or invalid token page if token is not valid or renders
      the form for users to change password.
    '''

    User = get_user_model()

    # Check token validity.
    if not token:
        return render(request, 'NewsMoose/password_reset_invalid.html')

    hashed_token = sha1(token.encode()).hexdigest()
    try:
        reset_token = ResetToken.objects.get(token=hashed_token)

        if reset_token.expiry_date < timezone.now():
            reset_token.delete()
            return render(request, 'NewsMoose/password_reset_invalid.html')

    except ResetToken.DoesNotExist:
        return render(request, 'NewsMoose/password_reset_invalid.html')

    # Obtain input from user and change password after successful imputs.
    if request.method == 'POST':
        username = reset_token.user.username
        password = request.POST.get('password')
        conf_pword = request.POST.get('conf_pword')

        if not password or not conf_pword:
            messages.error(request, 'All fields required')
            return render(
                request,
                'NewsMoose/password_reset.html',
                {'token': token}
            )

        try:
            change_user_password(username, password)
            reset_token.delete()

            messages.success(request, 'Password reset successful.')
            return redirect('login')

        except (User.DoesNotExits, ResetToken.DoesNotExist):
            return render(request, 'NewsMoose/password_reset_invalid.html')

    return render(request, 'NewsMoose/password_reset.html', {'token': token})


@login_required(login_url='login')
def reader_home(request):
    '''
    View for readers when logged in.

    Parameters:
    - request: HTTP request object.

    Returns:
    Renders the home page for the reader.
    '''
    user = request.user

    # Check if user is reader
    if not user.groups.filter(name="Reader").exists():
        messages.error(request, "Access denied. You are not a reader.")

        if user.groups.filter(name="Editor").exists():
            return redirect('editor_home')
        else:
            return redirect('journalist_home')

    articles = Article.objects.filter(
        approved=True,
        publisher__isnull=True
    ).order_by('-id')

    newsletters = Newsletter.objects.filter(
        approved=True,
        publisher__isnull=True
    ).order_by('-id')

    publishers = Publisher.objects.all()

    context = {
        'articles': articles,
        'newsletters': newsletters,
        'publishers': publishers,
    }

    return render(request, 'NewsMoose/reader_home.html', context)


@login_required(login_url='login')
def reader_subscriptions(request):
    '''
    View for readers to see and manage active subscriptions.

    Parameters:
    - request: HTTP request object.

    Returns:
    Renders a list of active user subscriptions.
    '''

    user = request.user

    # Check if user is reader
    if not user.groups.filter(name="Reader").exists():
        messages.error(request, "Access denied. You are not a reader.")

        if user.groups.filter(name="Editor").exists():
            return redirect('editor_home')
        else:
            return redirect('journalist_home')

    publisher_subs = user.publisher_subscriptions.all()
    journalist_subs = user.journalist_subscriptions.all()

    context = {
        'publisher_subs': publisher_subs,
        'journalist_subs': journalist_subs
    }

    return render(request, 'NewsMoose/subscriptions.html', context)


@login_required(login_url='login')
def reader_unsubscribe(request, sub_type, pk):
    '''
    View to manage readers unsubscribing from subscriptions.

    Parameters:
    - request: HTTP request object.
    - sub_type: identifies either publisher or journalist to unsubscribe.
    - pk: Primary key of the publisher or journalist to unsubscribe.

    Returns:
    Renders the updated list of the reader subscriptions after unsubscribing.
    '''

    User = get_user_model()

    if request.method == 'POST':
        if sub_type == 'journalist':
            journalist = get_object_or_404(User, pk=pk)
            request.user.journalist_subscriptions.remove(journalist)
            messages.success(
                request,
                f"Unsubscribed from {journalist.username}."
            )
        elif sub_type == 'publisher':
            publisher = get_object_or_404(Publisher, pk=pk)
            request.user.publisher_subscriptions.remove(publisher)
            messages.success(
                request,
                f"Unsubscribed from {publisher.name}."
            )
        else:
            messages.error(request, "Subscription type is not valid.")

    return redirect('subscriptions')


@login_required(login_url='login')
def view_article(request, pk):
    '''
    View for readers, editors and journalists to read specific articles.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key for specific article.

    Returns:
    Renders the specific article that matches the primary key.
    '''
    user = request.user

    # Check user permissions
    if not user.has_perm('NewsMoose.view_article'):
        messages.error(request, "Access denied. Please login.")
        return redirect('login')

    article = get_object_or_404(Article, pk=pk, approved=True)

    # Boolean to check user groups for different display options in template
    is_reader = user.groups.filter(name='Reader').exists()
    is_editor = user.groups.filter(name='Editor').exists()
    is_journalist = user.groups.filter(name='Journalist').exists()

    if request.method == 'POST':
        user.journalist_subscriptions.add(article.author)
        messages.success(
            request,
            f"You have subscirbed to {article.author.username}."
        )

        return redirect('view_article', pk=pk)

    is_subscribed = user.journalist_subscriptions.filter(
        id=article.author.id
    ).exists()

    context = {
        'article': article,
        'is_subscribed': is_subscribed,
        'is_reader': is_reader,
        'is_editor': is_editor,
        'is_journalist': is_journalist,
    }

    return render(request, "NewsMoose/view_article.html", context)


@login_required(login_url='login')
def view_newsletter(request, pk):
    '''
    View to read specific newsletters.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key for specific newsletter.

    Returns:
    Renders the specific newsletter that matches the primary key.
    '''

    user = request.user

    # Check user permissions
    if not user.has_perm('NewsMoose.view_newsletter'):
        messages.error(request, "Access denied. Please login.")
        return redirect('login')

    newsletter = get_object_or_404(Newsletter, pk=pk, approved=True)

    # Boolean to check user groups for different display options in template
    is_reader = user.groups.filter(name="Reader").exists()
    is_editor = user.groups.filter(name='Editor').exists()
    is_journalist = user.groups.filter(name='Journalist').exists()

    context = {
        'newsletter': newsletter,
        'is_reader': is_reader,
        'is_editor': is_editor,
        'is_journalist': is_journalist,
    }

    return render(request, "NewsMoose/view_newsletter.html", context)


@login_required(login_url='login')
def view_publisher(request, pk):
    '''
    View to view publishers and their specific publications.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key of specific publisher.

    Returns:
    Renders detail of the specific publisher and their publications.
    '''

    user = request.user

    # Check user permissions
    if not user.has_perm('NewsMoose.view_publisher'):
        messages.error(request, "Access denied. Please login.")
        return redirect('login')

    publisher = get_object_or_404(Publisher, pk=pk,)
    articles = Article.objects.filter(
        publisher=publisher,
        approved=True
    ).order_by('-id')
    newsletters = Newsletter.objects.filter(
        publisher=publisher,
        approved=True
    ).order_by('-id')

    # Boolean to check user groups for different display options in template
    is_reader = user.groups.filter(name="Reader").exists()
    is_journalist = user.groups.filter(name="Journalist").exists()
    is_editor = user.groups.filter(name="Editor").exists()
    is_manager = False

    if publisher.manager == user:
        is_manager = True

    if request.method == 'POST':
        user.publisher_subscriptions.add(publisher)
        messages.success(
            request,
            f"You have subscribed to {publisher.name}."
        )

        return redirect('view_publisher', pk=pk)

    is_subscribed = user.publisher_subscriptions.filter(id=pk).exists()

    context = {
        'publisher': publisher,
        'articles': articles,
        'newsletters': newsletters,
        'is_subscribed': is_subscribed,
        'is_reader': is_reader,
        'is_journalist': is_journalist,
        'is_editor': is_editor,
        'is_manager': is_manager,
    }

    return render(request, "NewsMoose/view_publisher.html", context)


@login_required(login_url='login')
def editor_home(request):
    '''
    View for editors when logged in.

    Parameters:
    - request: HTTP request object.

    Returns:
    Renders the home page for the editor.
    '''

    user = request.user

    # Check if user is editor
    if not user.groups.filter(name="Editor").exists():
        messages.Error(request, "Access denied. You are not an editor.")

        if user.groups.filter(name="Reader").exists():
            return redirect('reader_home')
        else:
            return redirect('journalist_home')

    # Check if editor is linked to publishers
    publishers = Publisher.objects.filter(editors=user)

    # Fetch articles either from publisher or independent.
    if publishers.exists():
        articles = Article.objects.filter(
            publisher__in=publishers,
            approved=False,
            status='PENDING'
        ).order_by('-created_at')

        newsletters = Newsletter.objects.filter(
            publisher__in=publishers,
            approved=False,
            status='PENDING'
        ).order_by('-created_at')

        editor_role = 'publisher'
        # Fetch publishers managed by user
        managed_pubs = Publisher.objects.filter(manager=user)

    else:
        articles = Article.objects.filter(
            publisher__isnull=True,
            approved=False,
            status='PENDING'
        ).order_by('-created_at')

        newsletters = Newsletter.objects.filter(
            publisher__isnull=True,
            approved=False,
            status='PENDING'
        ).order_by('-created_at')

        editor_role = 'independent'
        managed_pubs = None

    claimed_articles = Article.objects.filter(
        editor=user,
        status='REVIEW'
    ).order_by('-created_at')

    claimed_newsletters = Newsletter.objects.filter(
        editor=user,
        status='REVIEW'
    ).order_by('-created_at')

    context = {
        'articles': articles,
        'newsletters': newsletters,
        'claimed_articles': claimed_articles,
        'claimed_newsletters': claimed_newsletters,
        'publishers': publishers,
        'managed_pubs': managed_pubs,
        'editor_role': editor_role,
    }

    return render(request, 'NewsMoose/editor_home.html', context)


@login_required(login_url='login')
def create_publisher(request):
    '''
    View to create publisher.

    Parameters:
    - request: HTTP request object.

    Returns:
    Renders the form to create a publisher.
    '''

    user = request.user

    # Check user permissions
    if not user.has_perm("NewsMoose.add_publisher"):
        messages.error(request, "Access denied. You cannot create publishers.")

        if user.groups.filter(name="Reader").exists():
            return redirect('reader_home')
        else:
            return redirect('journalist_home')

    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')

        if not name or not description:
            messages.error(request, "All fields are required")
            return render(request, "NewsMoose/publisher_form.html")

        new_publisher = Publisher(
            name=name,
            description=description,
            manager=user
        )
        new_publisher.save()
        new_publisher.editors.add(user)
        messages.success(request, "Publisher created successfully.")

        return redirect('view_publisher', pk=new_publisher.pk)

    return render(request, "NewsMoose/publisher_form.html")


@login_required(login_url='login')
def update_publisher(request, pk):
    '''
    View for managing editors to update publisher details.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key of publisher to be updated.

    Returns:
    Renders the publisher form for updates.
    '''

    user = request.user
    User = get_user_model()

    # Check user permissions
    if not user.has_perm("NewsMoose.update_publisher"):
        messages.error(request, "Access denied. You cannot edit publishers.")

        if user.groups.filter(name="Reader").exists():
            return redirect('reader_home')
        else:
            return redirect('journalist_home')

    publisher = get_object_or_404(Publisher, pk=pk, manager=user)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'save':
            publisher.name = request.POST.get('name')
            publisher.desctiption = request.POST.get('description')
            publisher.save()
            messages.success(request, "Updates saved successfully.")
            return redirect('editor_home')

        else:
            user_role = request.POST.get('user_role')
            user_pk = request.POST.get('user_pk')

            if user_role == 'editor':
                group = 'Editor'
                relation = publisher.editors

            elif user_role == 'journalist':
                group = 'Journalist'
                relation = publisher.journalists

            user_selected = get_object_or_404(
                User,
                pk=user_pk,
                groups__name=group)

            if action == 'add':
                relation.add(user_selected)

            elif action == 'remove':
                relation.remove(user_selected)

        return redirect('update_publisher', pk=publisher.pk)

    # Fetch editors and journalists and separate ones already in publisher
    pub_editors = publisher.editors.all()
    pub_journalists = publisher.journalists.all()

    editors = User.objects.filter(
        groups__name="Editor"
    ).exclude(pk=user.pk).exclude(pk__in=pub_editors.values('pk'))
    journalists = User.objects.filter(
        groups__name="Journalist"
    ).exclude(pk__in=pub_journalists.values('pk'))

    context = {
        'publisher': publisher,
        'editors': editors,
        'journalists': journalists,
        'pub_editors': pub_editors,
        'pub_journalists': pub_journalists,
    }

    return render(request, "NewsMoose/publisher_form.html", context)


@login_required(login_url='login')
def delete_publisher(request, pk):
    '''
    View for editor to delete a publisher.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key of publisher to be deleted.

    Returns:
    Renders a deletetion confirmatiopn form.
    '''

    user = request.user

    # Check user permissions
    if not user.has_perm("NewsMoose.delete_publisher"):
        messages.error(request, "Access denied. You cannot delete publishers.")

        if user.groups.filter(name="Reader").exists():
            return redirect('reader_home')
        else:
            return redirect('journalist_home')

    publisher = get_object_or_404(Publisher, pk=pk, manager=user)

    if request.method == "POST":
        publisher.delete()
        messages.success("Publisher deleted.")
        return redirect('editor_home')

    return render(
        request,
        "NewsMoose/delete_publisher.html",
        {'publisher': publisher}
    )


@login_required(login_url='login')
def journalist_home(request):
    '''
    View for journalists when logged in.

    Parameters:
    - request: HTTP request object.

    Returns:
    Renders the home page for the journalist.
    '''

    user = request.user

    # Check if user is a journalist
    if not user.groups.filter(name="Journalist").exists():
        messages.error(request, "Access denied. You are not a journalist.")

        if user.groups.filter(name="Reader").exists():
            return redirect('reader_home')
        else:
            return redirect('editor_home')

    articles = Article.objects.filter(
        author=user,
        approved=True,
        publisher__isnull=True
    ).order_by('-created_at')

    newsletters = Newsletter.objects.filter(
        author=user,
        approved=True,
        publisher__isnull=True
    ).order_by('-created_at')

    publishers = Publisher.objects.filter(journalists=user)

    context = {
        'articles': articles,
        'newsletters': newsletters,
        'publishers': publishers,
    }

    return render(request, 'NewsMoose/journalist_home.html', context)


@login_required(login_url='login')
def journalist_wip(request):
    '''
    View for journalists where articles and newsletters are in draft stage
    to be completed before submitting.

    Parameters:
    - request: HTTP request object.

    Returns:
    Renders page showing the specific journalist articles and newsletters
    in draft status.
    '''

    user = request.user

    # Check if user is a journalist
    if not user.groups.filter(name="Journalist").exists():
        messages.error(request, "Access denied. You are not a journalist.")

        if user.groups.filter(name="Editor").exists():
            return redirect('editor_home')
        else:
            return redirect('reader_home')

    articles = Article.objects.filter(
        author=user,
        approved=False,
        status='DRAFT'
    ).order_by('-created_at')

    newsletters = Newsletter.objects.filter(
        author=user,
        approved=False,
        status='DRAFT'
    ).order_by('-created_at')

    context = {'articles': articles, 'newsletters': newsletters, }

    return render(request, "NewsMoose/journalist_wip.html", context)


@login_required(login_url='login')
def create_article(request, pub_pk=None):
    '''
    View for journalist to create an article.

    Paremeters:
    - request: HTTP request object.
    - pub_pk: Primary key of the publisher if an article is being created for a
      publisher. Default is None.

    Returns:
    Renders the form for a journalist to create an article draft.
    '''

    user = request.user

    # Check user permissions
    if not user.has_perm('NewsMoose.add_article'):
        messages.error(
            request,
            "You do not have permission to create articles."
        )
        if user.groups.filter(name="Editor").exists():
            return redirect('editor_home')
        else:
            return redirect('reader_home')

    if pub_pk is not None:
        publisher = get_object_or_404(Publisher, pk=pub_pk, journalists=user)
    else:
        publisher = None

    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')

        if not title or not content:
            messages.error(request, "All fields are required")
            return render(
                request,
                "NewsMoose/article_form.html",
                {
                    'publisher': publisher,
                    'article': None,
                    'is_editor': None,
                }
            )

        new_article = Article(
            title=title,
            content=content,
            author=user,
            approved=False,
            status="DRAFT",
            publisher=publisher
        )
        new_article.save()
        messages.success(request, "Article created successfully")
        return redirect('journalist_wip')

    return render(
        request,
        "NewsMoose/article_form.html",
        {
            'publisher': publisher,
            'article': None,
            'is_editor': None,
        }
    )


@login_required(login_url='login')
def update_article(request, art_pk):
    '''
    View to update or edit articles during draft or review status.

    Parameters:
    - request: HTTP request object.
    - art_pk: Primary key for the article to be updated or edited.

    Returns:
    Renders the article specific form to edit or update the article.
    '''

    user = request.user

    # Check user permissions.
    if not user.has_perm("NewsMoose.update_article"):
        messages.error(request, "Access denied. You cannot edit articles")
        return redirect('reader_home')

    article = get_object_or_404(Article, pk=art_pk, author=user)

    context = (
        {
            'article': article,
            'is_editor': None,
        }
    )

    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        action = request.POST.get('action')

        if not title or not content:
            messages.error(request, "All fields are required.")
            return render(request, "NewsMoose/article_form.html", context)

        # Check if a user submits, the status must change.
        if action == 'submit':
            article.status = "PENDING"
            article.title = title
            article.content = content
            article.save()
            messages.success(request, "Article submitted successfully.")
            return redirect('journalist_wip')

        article.title = title
        article.content = content
        article.save()
        messages.success(request, "Updates saved successfully.")
        return render(request, "NewsMoose/article_form.html", context)

    return render(request, "NewsMoose/article_form.html", context)


@login_required(login_url='login')
def delete_article(request, pk):
    '''
    View to allow editors and journalists to delete articles.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key of article to be deleted.

    Returns:
    Renders a confirmation of deleteion page.
    '''

    user = request.user

    # Check user permissions
    if not user.has_perm('NewsMoose.delete_article'):
        messages.error(request, "Access denied. you cannot delete articles.")
        return redirect('reader_home')

    # Check if user is editor
    is_editor = user.groups.filter(name="Editor").exists()

    article = get_object_or_404(Article, pk=pk)

    if request.method == 'POST':
        article.delete()
        messages.success(request, "Article deleted.")

        if is_editor:
            return redirect('editor_home')
        else:
            return redirect('journalist_wip')

    context = {'article': article, 'is_editor': is_editor, }

    return render(request, "NewsMoose/delete_article.html", context)


@login_required(login_url='login')
def review_article(request, pk):
    '''
    View for editors to review and approve articles.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key of article to be reviewed.

    Retruns:
    Renders the article form for editing and review.
    '''

    user = request.user

    # Check user permissions
    if not user.has_perm("NewsMoose.approve_article"):
        messages.error(request, "Access denied. You cannot approve articles.")

        if user.groups.filter(name="Reader").exists():
            return redirect('reader_home')
        else:
            return redirect('journalist_home')

    if request.method == 'POST':
        action = request.POST.get('action')

        # Claim article for current user if not claimed already
        if action == 'claim':

            update = Article.objects.filter(
                pk=pk,
                status="PENDING",
                editor__isnull=True
            ).update(
                status="REVIEW",
                editor=user
            )

            if update == 1:
                messages.success(request, "Article accepted for review.")

            else:
                messages.warning(
                    request,
                    "Another editor is already reviewing this article."
                )
            return redirect('editor_home')

        # Fetch article using pk and confirm if allocated to user.
        article = get_object_or_404(
            Article,
            pk=pk,
            editor=user,
            status="REVIEW"
        )

        if action == 'save' or action == 'approve':
            article.title = request.POST.get('title')
            article.content = request.POST.get('content')

            if not article.title or not article.content:
                messages.error(request, "All fields are required.")

            elif action == 'save':
                article.save()
                messages.success(request, "Changes saved successfully.")
                return redirect('review_article', pk=article.pk)

            elif action == 'approve':
                article.status = "PUBLISHED"
                article.approved = True
                article.save()

                # API post request
                token, _ = Token.objects.get_or_create(user=user)
                api_url = request.build_absolute_uri(
                    reverse('approved_article_api')
                )
                headers = {'Authorization': f'Token {token.key}'}
                payload = {'article_pk': article.pk}

                try:
                    response = requests.post(
                        api_url,
                        data=payload,
                        headers=headers,
                        timeout=5
                    )
                    response.raise_for_status()

                except requests.RequestException as e:
                    messages.warning(request, f'API sync failed: {e}.')

                # Send article to subscribers after approval
                email_article(article)

                messages.success(request, "Article approved and published.")
                return redirect('editor_home')

    article = get_object_or_404(Article, pk=pk, editor=user)
    context = {'article': article, 'is_editor': True, 'editor_review': True, }

    return render(request, "NewsMoose/article_form.html", context)


@login_required(login_url='login')
def create_newsletter(request, pub_pk=None):
    '''
    View for journalist to create a draft newsletter.

    Parameters:
    - request: HTTP request object.
    - pub_pk: Primary key of publisher if a newsletter is beign created for a
      publisher. Default is None.

    Returns:
    Renders the form for journalist to create a draft newsletter.
    '''

    user = request.user

    # Check user permissions
    if not user.has_perm("NewsMoose.add_newsletter"):
        messages.error(
            request,
            "Access denied. You cannot create newsletters."
        )

        if user.groups.filter(name="Editor").exists():
            return redirect('editor_home')
        else:
            return redirect('reader_home')

    if pub_pk is not None:
        publisher = get_object_or_404(Publisher, pk=pub_pk, journalists=user)
    else:
        publisher = None

    context = {
        'publisher': publisher,
        'is_editor': None,
        'newsletter': None,
    }

    if request.method == "POST":
        title = request.POST.get('title')
        description = request.POST.get('description')

        if not title or not description:
            messages.error(request, "All fields are required")
            return render(request, "NewsMoose/newsletter_form.html", context)

        new_newsletter = Newsletter(
            title=title,
            description=description,
            author=user,
            approved=False,
            status="DRAFT",
            publisher=publisher
        )
        new_newsletter.save()
        messages.success(request, "Newsletter created successgully")
        return redirect('journalist_wip')

    return render(request, "NewsMoose/newsletter_form.html", context)


@login_required(login_url='login')
def update_newsletter(request, pk):
    '''
    View for jounralists to update newsletters.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key for newsletter to be updated.

    Rertuns:
    Renders the specific newsletter form to update the newsletter.
    '''

    user = request.user

    # Check user permissions
    if not user.has_perm("NewsMoose.update_newsletter"):
        messages.error(request, "Access denied. You cannot edit newsletters.")
        return redirect('reader_home')

    newsletter = get_object_or_404(Newsletter, pk=pk, author=user)

    # Fetch articles that can be managed depending on publisher or independent
    # journalist
    if newsletter.publisher:
        articles = Article.objects.filter(
            approved=True,
            publisher=newsletter.publisher
        )
    else:
        articles = Article.objects.filter(
            approved=True,
            author=user,
            publisher__isnull=True
        )

    if request.method == "POST":
        action = request.POST.get('action')

        if action == 'save':
            newsletter.title = request.POST.get('title')
            newsletter.description = request.POST.get('description')
            newsletter.save()
            messages.success(request, "Updates saved successfully")
            return redirect('journalist_wip')

        elif action == 'submit':
            newsletter.title = request.POST.get('title')
            newsletter.description = request.POST.get('description')
            newsletter.status = 'PENDING'
            newsletter.save()
            return redirect('journalist_wip')

        elif action in ['add', 'remove']:
            art_pk = request.POST.get('art_pk')
            selected_article = get_object_or_404(articles, pk=art_pk)

            if action == 'add':
                newsletter.articles.add(selected_article)

            elif action == 'remove':
                newsletter.articles.remove(selected_article)

            return redirect('update_newsletter', pk=newsletter.pk)

    added_articles = newsletter.articles.filter(
        pk__in=articles.values('pk')
    )

    available_articles = articles.exclude(
        pk__in=newsletter.articles.values('pk')
    )

    context = {
        'newsletter': newsletter,
        'added_articles': added_articles,
        'available_articles': available_articles,
    }

    return render(request, "NewsMoose/newsletter_form.html", context)


@login_required(login_url='login')
def delete_newsletter(request, pk):
    '''
    View to delete newsletters.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key of newsletter to be deleted.

    Returns:
    Renders template for deletion of newsletter.
    '''

    user = request.user

    # Check user permissions
    if not user.has_perm("NewsMoose.delete_newsletter"):
        messages.error(request, "Access denied. You cannot delete newsletters")
        return redirect('reader_home')

    newsletter = get_object_or_404(Newsletter, pk=pk)

    # Check if user is editor for template options
    is_editor = user.groups.filter(name='Editor').exists()

    if request.method == "POST":
        newsletter.delete()
        messages.success(request, "Newsletter deleted.")

        if is_editor:
            return redirect('editor_home')
        else:
            return redirect('journalist_wip')

    context = {'newsletter': newsletter, 'is_editor': is_editor, }

    return render(request, "NewsMoose/delete_newsletter.html", context)


@login_required(login_url='login')
def review_newsletter(request, pk):
    '''
    View for editors to review and approve newsletters.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key for newsletter being reviewed and approved.

    Returns:
    Renders form for newsletter to be reviewed and approved.
    '''

    user = request.user

    # Check user permissions
    if not user.has_perm("NewsMoose.approve_newsletter"):
        messages.error(
            request,
            "Access denied. You can not review newsletters."
        )
        if user.groups.filter(name="Reader").exists():
            return redirect('reader_home')
        else:
            return redirect('journalist_home')

    if request.method == "POST":
        action = request.POST.get('action')

        # Claim newsletter fur current user if not claimed already
        if action == 'claim':

            update = Newsletter.objects.filter(
                pk=pk,
                status="PENDING",
                editor__isnull=True
            ).update(
                status="REVIEW",
                editor=user
            )

            if update == 1:
                messages.success(request, "Newsletter accepted for review.")
            else:
                messages.warning(
                    request,
                    "Another editor is already reviewing this newsletter."
                )
            return redirect('editor_home')

        # Fetch newsletter using pk and confirm if allocated to user.
        newsletter = get_object_or_404(
            Newsletter,
            pk=pk,
            editor=user,
            status="REVIEW"
        )

        # Fetch articles in newsletter
        articles = newsletter.articles.all()

        if action == 'remove':
            art_pk = request.POST.get('art_pk')
            selected_article = get_object_or_404(
                newsletter.articles,
                pk=art_pk
            )

            newsletter.articles.remove(selected_article)
            messages.success(request, "Article removed.")
            return redirect('review_newsletter', pk=newsletter.pk)

        if action == 'save' or action == 'approve':
            newsletter.title = request.POST.get('title')
            newsletter.description = request.POST.get('description')

            if not newsletter.title or not newsletter.description:
                messages.error(request, "All fields are required.")

            elif action == 'save':
                newsletter.save()
                messages.success(request, "Changes saved successfully.")
                return redirect('review_newsletter', pk=newsletter.pk)

            elif action == 'approve':
                newsletter.status = "PUBLISHED"
                newsletter.approved = True
                newsletter.save()
                messages.success(request, "Newsletter approved and published.")
                return redirect('editor_home')

    newsletter = get_object_or_404(Newsletter, pk=pk, editor=user)
    articles = newsletter.articles.all()
    context = {
        'newsletter': newsletter,
        'articles': articles,
        'is_editor': True,
        'editor_review': True,
    }

    return render(request, "NewsMoose/newsletter_form.html", context)


'''
The views below are for API endpoints.
'''


@api_view(['POST'])
@permission_classes([AllowAny])
def register_user_api(request):
    '''
    API view to register a user.

    Parameters:
    - request: HTTP request object.

    Returns:
    Response for successfull registration or error.
    '''
    serializer = RegisterUserSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save()

        return Response(
            {'message': 'User Registered.'},
            status=status.HTTP_201_CREATED
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def view_articles_api(request):
    '''
    API view to allow users to see all the approved articles.

    Parameters:
    - request: HTTP request object.

    Returns:
    Response with all approved articles or relevant error message.
    '''
    user = request.user

    # Check for user permissions
    if not user.has_perm('NewsMoose.view_article'):
        return Response(
            {'error': 'Access denied. You do not have permission.'},
            status=status.HTTP_403_FORBIDDEN
        )

    articles = Article.objects.filter(approved=True)

    serializer = ArticleSerializer(articles, many=True)

    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def view_sub_articles_api(request):
    '''
    API view to display articles that a reader is subscribed to.

    Parameters:
    - request: HTTP request object.

    Returns:
    Response with all articles that the reader is subscribed to or relevant
    error message.
    '''
    user = request.user

    # Check if user is reader
    if not user.groups.filter(name="Reader").exists():
        return Response(
            {'error': 'Access denied. You are not a reader.'},
            status=status.HTTP_403_FORBIDDEN
        )

    publisher_articles = Article.objects.filter(
        publisher__in=user.publisher_subscriptions.all(),
        approved=True
    )

    journalist_articles = Article.objects.filter(
        author__in=user.journalist_subscriptions.all(),
        publisher__isnull=True,
        approved=True
    )

    articles = (
        publisher_articles | journalist_articles
    ).select_related(
        'author',
        'publisher'
    ).distinct()

    serializer = ArticleSerializer(articles, many=True)

    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def view_single_article_api(request, pk):
    '''
    API view for viewing a specific article.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key of the article to be viewed.

    Returns:
    Response with the specific article details or relevant error message.
    '''
    user = request.user

    # Check user permissions
    if not user.has_perm('NewsMoose.view_article'):
        return Response(
            {'error': 'Access denied. You do not have permission.'},
            status=status.HTTP_403_FORBIDDEN
        )

    article = get_object_or_404(Article, pk=pk, approved=True)

    serializer = ArticleSerializer(article)

    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def create_article_api(request, pk=None):
    '''
    API view to create an article.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key of a publisher if the article will be created for a
      publisher.

    Returns:
    Response that article is successfully created or relevant error.
    '''
    user = request.user

    # Check for user permissions
    if not user.has_perm('NewsMoose.add_article'):
        return Response(
            {'error': 'Access denied. You do not have permission.'},
            status=status.HTTP_403_FORBIDDEN
        )

    if pk is not None:
        publisher = get_object_or_404(Publisher, pk=pk, journalists=user)
    else:
        publisher = None

    serializer = ArticleSerializer(data=request.data)

    if serializer.is_valid():
        serializer.save(author=user, publisher=publisher)

        return Response(serializer.data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def update_article_api(request, pk):
    '''
    API view for users to update an article.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key of the article to be updated.

    Returns:
    Response of article successfully updated or relevant error.
    '''
    user = request.user

    # Check user permissions
    if not user.has_perm('NewsMoose.update_article'):
        return Response(
            {'error': 'Access denied. You do not have permission.'},
            status=status.HTTP_403_FORBIDDEN
        )

    article = get_object_or_404(Article, pk=pk)

    serializer = ArticleSerializer(article, data=request.data)

    if serializer.is_valid():
        serializer.save()

        return Response(serializer.data, status=status.HTTP_200_OK)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def delete_article_api(request, pk):
    '''
    API view to delete articles.

    Parameters:
    - request: HTTP request object.
    - pk: Primary key of article to be deleted.

    Returns:
    Response message for successfull deletion of article or relevant error.
    '''
    user = request.user

    # Check user permissions:
    if not user.has_perm('NewsMoose.delete_article'):
        return Response(
            {'error': 'Access denied. You cannot delete articles.'},
            status=status.HTTP_403_FORBIDDEN
        )

    article = get_object_or_404(Article, pk=pk)
    article.delete()

    return Response(
        {'message': 'Article successfully deleted.'},
        status=status.HTTP_200_OK
    )


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def approved_article_api(request):
    '''
    API view to confirm an approved article is shared.

    Parameters:
    - request: HTTP request object.

    Returns:
    Repsonse to confirm article has been shared or relevant error.
    '''
    user = request.user

    # Check user permission
    if not user.has_perm('Newsmoose.approve_article'):
        return Response(
            {'error': 'Access denied. You cannot approve articles.'},
            status=status.HTTP_403_FORBIDDEN
        )

    article_pk = request.data.get('article_pk')
    article = get_object_or_404(Article, pk=article_pk, approved=True)

    serializer = ArticleSerializer(article)

    return Response(
        {
            'message': 'Article shared successfully.',
            'article': serializer.data
        },
        status=status.HTTP_200_OK
    )
