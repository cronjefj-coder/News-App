from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from .models import Article, Publisher
from unittest.mock import patch

'''
Tests for testing the API endpoints and authentication
'''
User = get_user_model()


class APIEndpointTests(APITestCase):

    def setUp(self):
        '''
        Setup to run the tests for API endpoints.
        '''

        # Create groups
        self.reader_group = Group.objects.create(name='Reader')
        self.journalist_group = Group.objects.create(name='Journalist')
        self.editor_group = Group.objects.create(name='Editor')

        # Get required permissions
        content_type = ContentType.objects.get_for_model(Article)
        view_permission = Permission.objects.get(
            content_type=content_type,
            codename='view_article'
        )
        add_permission = Permission.objects.get(
            content_type=content_type,
            codename='add_article'
        )
        update_permission = Permission.objects.get(
            content_type=content_type,
            codename='update_article'
        )
        delete_permission = Permission.objects.get(
            content_type=content_type,
            codename='delete_article'
        )
        approve_permission = Permission.objects.get(
            content_type=content_type,
            codename='approve_article'
        )

        # Add permissions to groups
        self.reader_group.permissions.add(view_permission)
        self.editor_group.permissions.add(
            view_permission,
            update_permission,
            delete_permission,
            approve_permission
        )
        self.journalist_group.permissions.add(
            view_permission,
            add_permission,
            update_permission
        )

        # Create users for test cases
        self.reader = User.objects.create_user(
            username='reader',
            password='password123'
        )

        self.journalist1 = User.objects.create_user(
            username='journalist1',
            password='password123'
        )

        self.journalist2 = User.objects.create_user(
            username='journalist2',
            password='password123'
        )

        self.editor1 = User.objects.create_user(
            username='editor1',
            password='password123'
        )

        self.editor2 = User.objects.create_user(
            username='editor2',
            password='password123'
        )

        # Add users to groups
        self.reader.groups.add(self.reader_group)
        self.journalist1.groups.add(self.journalist_group)
        self.journalist2.groups.add(self.journalist_group)
        self.editor1.groups.add(self.editor_group)
        self.editor2.groups.add(self.editor_group)

        # Create a test publisher
        self.publisher = Publisher.objects.create(
            name='Test Publisher',
            description='Publisher for testing API',
            manager=self.editor1
        )

        self.publisher.editors.add(self.editor1)
        self.publisher.journalists.add(self.journalist1)

        # Assign reader subscriptions
        self.reader.journalist_subscriptions.add(self.journalist2)
        self.reader.publisher_subscriptions.add(self.publisher)

        # Generate tokens for authentication
        self.reader_token = Token.objects.create(user=self.reader)
        self.journalist1_token = Token.objects.create(user=self.journalist1)
        self.journalist2_token = Token.objects.create(user=self.journalist2)
        self.editor1_token = Token.objects.create(user=self.editor1)
        self.editor2_token = Token.objects.create(user=self.editor2)

        # Create test articles
        self.article1 = Article.objects.create(
            title='article1',
            content='test article 1',
            author=self.journalist1,
            publisher=self.publisher,
            approved=True
        )

        self.article2 = Article.objects.create(
            title='article2',
            content='test article 2',
            author=self.journalist2,
            publisher=None,
            approved=True
        )

        self.article3 = Article.objects.create(
            title='article3',
            content='test article 3',
            author=self.journalist1,
            publisher=None,
            approved=True
        )

        self.article4 = Article.objects.create(
            title='article4',
            content='test article 4',
            author=self.journalist1,
            publisher=self.publisher,
            editor=self.editor1,
            status="REVIEW",
            approved=False
        )

    # Tests for view_articles_api

    def test_unauthorized_access_view_articles(self):
        '''
        Test for unauthorized user to access view articles.
        '''
        response = self.client.get(reverse('view_articles_api'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_reader_access_view_articles(self):
        '''
        Test for authorized reader to access view articles (approved only).
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.reader_token.key}'
        )

        response = self.client.get(reverse('view_articles_api'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        listed_articles = {article['id'] for article in response.data}

        self.assertIn(self.article1.id, listed_articles)
        self.assertIn(self.article2.id, listed_articles)
        self.assertIn(self.article3.id, listed_articles)
        self.assertNotIn(self.article4.id, listed_articles)

    def test_journalist_access_view_articles(self):
        '''
        Test for authorized reader to access view articles (approved only).
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.journalist1_token.key}'
        )

        response = self.client.get(reverse('view_articles_api'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        listed_articles = {article['id'] for article in response.data}

        self.assertIn(self.article1.id, listed_articles)
        self.assertIn(self.article2.id, listed_articles)
        self.assertIn(self.article3.id, listed_articles)
        self.assertNotIn(self.article4.id, listed_articles)

    def test_editor_access_view_articles(self):
        '''
        Test for authorized reader to access view articles (approved only).
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.editor2_token.key}'
        )

        response = self.client.get(reverse('view_articles_api'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        listed_articles = {article['id'] for article in response.data}

        self.assertIn(self.article1.id, listed_articles)
        self.assertIn(self.article2.id, listed_articles)
        self.assertIn(self.article3.id, listed_articles)
        self.assertNotIn(self.article4.id, listed_articles)

    # Tests for view_sub_articles_api
    def test_journalist_denied_access_sub_articles(self):
        '''
        Test to see if journalist is denied access to view.
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.journalist2_token.key}'
        )

        response = self.client.get(reverse('view_sub_articles_api'))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_editor_denied_access_sub_articles(self):
        '''
        Test to see if journalist is denied access to view.
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.editor1_token.key}'
        )

        response = self.client.get(reverse('view_sub_articles_api'))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_reader_view_sub_articles(self):
        '''
        Test to see if reader only sees subscribed articles.
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.reader_token.key}'
        )

        response = self.client.get(reverse('view_sub_articles_api'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        listed_articles = {article['id'] for article in response.data}

        self.assertIn(self.article1.id, listed_articles)
        self.assertIn(self.article2.id, listed_articles)
        self.assertNotIn(self.article3.id, listed_articles)

    # Tests for viewing single article
    def test_single_article_view_correct(self):
        '''
        Test to determine correct article view as per PK provided.
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.reader_token.key}'
        )

        response = self.client.get(
            reverse('view_single_article_api', args=[self.article2.pk])
        )

        self.assertEqual(response.data['id'], self.article2.id)
        self.assertEqual(response.data['content'], self.article2.content)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_not_found_pk_article(self):
        '''
        Test to determine if api correctly determines if PK is not in database.
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.reader_token.key}'
        )

        response = self.client.get(
            reverse('view_single_article_api', args=[500])
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # Tests for creation of article
    def test_journalist_create_article(self):
        '''
        Test for journalist to create an article through api.
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.journalist1_token.key}'
        )

        payload = {
            'title': 'Test API Article',
            'content': 'Testing creation of API article'
        }

        response = self.client.post(
            reverse('create_article_api'),
            payload,
            format='json'
        )

        self.assertTrue(
            Article.objects.filter(
                title='Test API Article',
                author=self.journalist1,
            ).exists()
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_reader_cannot_create_article(self):
        '''
        Test to see reader cannot create article.
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.reader_token.key}'
        )

        payload = {
            'title': 'Test API Article 2',
            'content': 'Testing prevention of reader creation.'
        }

        response = self.client.post(
            reverse('create_article_api'),
            payload,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # Tests for updating article api
    def test_journalist_can_update_article(self):
        '''
        Test for journalist to update article via api.
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.journalist1_token.key}'
        )

        payload = {
            'title': 'Updated Article',
            'content': 'Updated content to test update'
        }

        response = self.client.put(
            reverse('update_article_api', args=[self.article1.pk]),
            payload,
            format='json'
        )

        self.article1.refresh_from_db()

        self.assertEqual(self.article1.title, 'Updated Article')
        self.assertEqual(
            self.article1.content,
            'Updated content to test update'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_reader_cannot_update_article(self):
        '''
        Test to see if reader cannot update article.
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.reader_token.key}'
        )

        payload = {
            'title': 'Updated Article 1',
            'content': 'Updated content to test update 1'
        }

        response = self.client.put(
            reverse('update_article_api', args=[self.article1.pk]),
            payload,
            format='json'
        )

        self.article1.refresh_from_db()

        self.assertNotEqual(self.article1.title, 'Updated Article 1')
        self.assertNotEqual(
            self.article1.content,
            'Updated content to test update 1'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    # Tests for deleting an article
    def test_reader_cannot_delete_article(self):
        '''
        Test to determine a reader cannot delete an article
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.reader_token.key}'
        )

        response = self.client.delete(
            reverse('delete_article_api', args=[self.article1.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.assertTrue(Article.objects.filter(pk=self.article1.pk).exists())

    def test_editor_can_delete_article(self):
        '''
        Test to determine an editor can delete an article.
        '''
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.editor1_token.key}'
        )

        response = self.client.delete(
            reverse('delete_article_api', args=[self.article1.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertFalse(Article.objects.filter(pk=self.article1.pk).exists())

    # Test for editor approval and logic to log through api/approved
    @patch('NewsMoose.views.requests.post')
    def test_editor_approval_and_api(self, mock_post):
        '''
        Test for editor approval and api/approved.
        '''
        mock_post.return_value.raise_for_status.return_value = None

        self.client.force_login(self.editor1)

        response = self.client.post(
            reverse('review_article', args=[self.article4.pk]),
            {
                'action': 'approve',
                'title': self.article4.title,
                'content': self.article4.content
            }
        )

        self.article4.refresh_from_db()

        self.assertEqual(response.status_code, status.HTTP_302_FOUND)
        self.assertTrue(self.article4.approved)

        mock_post.assert_called_once()
