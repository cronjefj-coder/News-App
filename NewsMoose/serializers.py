from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import Article, Publisher, Newsletter

'''
Serializers for use in API views for NewsMoose.
'''

# Define User model:
User = get_user_model()


class RegisterUserSerializer(serializers.ModelSerializer):
    '''
    Serializer for registration of users.

    Fields:
    - password: user entered password
    - conf_password: user confirms password entered.
    - role_id: Choice for user (Reader, Editor or Journalist)

    Meta:
    - model: User model.
    - fields: all required fields for user to register.

    Meta Methods:
    - validate: Validates user data entered.
    - create: Creates user in database.
    '''
    password = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'}
    )
    conf_pword = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'}
    )
    role_id = serializers.ChoiceField(
        choices=['Reader', 'Editor', 'Journalist'],
        write_only=True,
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'conf_pword', 'role_id']

    def validate(self, data):

        # Check if passwords match
        if data['password'] != data['conf_pword']:
            raise serializers.ValidationError(
                {'password': 'Passwords mismatch.'}
            )

        # Check if group entered by user exists in database.
        if not Group.object.filter(name=data['role_id']).exists():
            raise serializers.ValidationError(
                {'role_id': 'Group does not exist.'}
            )

        return data

    def create(self, validated_data):
        validated_data.pop('conf_pword')
        role_id = validated_data.pop('role_id')

        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password']
        )

        current_group = Group.objects.get(name=role_id)
        user.groups.add(current_group)

        return user


class UserSerializer(serializers.ModelSerializer):
    '''
    Serializer for user model for use in API.

    Fields:
    - publisher_subscriptions: Retrieve user publisher subscriptions.
    - journalist_subscriptions: Retrieve user journalist subscriptions.

    Meta:
    - model: User model.
    - fields: all required fields for the user model.
    - read_only fields: Fields presented as read_only data.
    '''
    publisher_subscriptions = serializers.PrimaryKeyRelatedField(
        many=True,
        read_only=True
    )
    journalist_subscriptions = serializers.PrimaryKeyRelatedField(
        many=True,
        read_only=True
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'publisher_subscriptions',
            'journalist_subscriptions',
        ]

        read_only_fields = fields


class ArticleSerializer(serializers.ModelSerializer):
    '''
    Serializer for Article model for use in API.

    Fields:
    - author: To display author name.
    - publisher: To display publisher name.

    Meta:
    - fields: All required fields for the Article model.
    - read-only_fields: Fields presented as read_only data.
    '''
    author = serializers.SlugRelatedField(
        read_only=True,
        slug_field='username'
    )
    publisher = serializers.SlugRelatedField(
        read_only=True,
        slug_field='name'
    )

    class Meta:
        model = Article
        fields = [
            'id',
            'title',
            'created_at',
            'author',
            'publisher',
            'content'
        ]

        read_only_fields = [
            'id',
            'created_at',
            'author',
            'publisher'
        ]


class NewsletterSerializer(serializers.ModelSerializer):
    '''
    Serializer for Newsletter model for use in API.

    Fields:
    - author: To display the author name.
    - publisher: To display the publisher name.
    - articles: The articles in the newsletter.

    Meta:
    - fields: All required fields for the Newsletter model.
    - read_only_fields: Fields presented as read-only data.
    '''
    author = serializers.SlugRelatedField(
        read_only=True,
        slug_field='username'
    )
    publisher = serializers.SlugRelatedField(
        read_only=True,
        slug_field='name'
    )
    articles = ArticleSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Newsletter
        fields = [
            'id',
            'author',
            'publisher',
            'created_at',
            'title',
            'description',
            'articles'
        ]

        read_only_fields = [
            'id',
            'author',
            'publisher',
            'created_at',
            'articles'
        ]


class PublisherSerializer(serializers.ModelSerializer):
    '''
    Serializer for publisher model for use in API.

    Fields:
    - manager: The editor name who is managing the publisher.
    - editors: The editors linked to the publisher.
    - journalists: the journalists linked to the publisher.

    Meta:
    - fields. All required fields for the Publisher model.
    - read_only_fields: Fields presented as read_only data.
    '''
    manager = serializers.PrimaryKeyRelatedField(read_only=True)
    editors = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    journalists = serializers.PrimaryKeyRelatedField(
        many=True,
        read_only=True
    )

    class Meta:
        model = Publisher
        fields = [
            'id',
            'manager',
            'name',
            'description',
            'editors',
            'journalists'
        ]

        read_only_fields = ['id', 'manager', 'editors', 'journalists']
