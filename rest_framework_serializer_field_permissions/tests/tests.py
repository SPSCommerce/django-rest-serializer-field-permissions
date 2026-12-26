from argparse import Namespace

from django.contrib.auth.models import User, AnonymousUser
from django.test import TestCase, RequestFactory

from rest_framework import serializers

from rest_framework_serializer_field_permissions.permissions import BaseFieldPermission, AllowAny, AllowNone, IsAuthenticated
from rest_framework_serializer_field_permissions.fields import BooleanField, CharField, IntegerField, SerializerPermissionMixin
from rest_framework_serializer_field_permissions.serializers import FieldPermissionSerializerMixin
from test_app.models import Album, Track


class PermissionTests(TestCase):
    def test_base_permission_denies_by_default(self):
        class MissingOverride(BaseFieldPermission):
            pass

        self.assertFalse(MissingOverride().has_permission({}))

    def test_allow_any(self):
        permission = AllowAny()

        self.assertTrue(permission.has_permission({}))

    def test_allow_none(self):
        permission = AllowNone()

        self.assertFalse(permission.has_permission({}))

    def test_is_authenticated(self):
        permission = IsAuthenticated()

        authenticated_user = Namespace(is_authenticated=True)
        authenticated_request = Namespace(user=authenticated_user)
        self.assertTrue(permission.has_permission(authenticated_request))

        unauthenticated_user = Namespace(is_authenticated=False)
        unauthenticated_request = Namespace(user=unauthenticated_user)
        self.assertFalse(permission.has_permission(unauthenticated_request))


class FieldTests(TestCase):
    def test_permission_field_assignment(self):
        field = BooleanField()
        self.assertTrue(hasattr(field, "permission_classes"))
        self.assertEqual(len(field.permission_classes), 0)
        self.assertFalse(field.check_permission({}))

        field = BooleanField(permission_classes=(AllowAny(), AllowNone()))
        self.assertTrue(hasattr(field, "permission_classes"))
        self.assertEqual(len(field.permission_classes), 2)

    def test_single_permission_checking(self):
        field = BooleanField(permission_classes=(AllowAny(),))
        self.assertTrue(field.check_permission({}))

        field = BooleanField(permission_classes=(AllowNone(),))
        self.assertFalse(field.check_permission({}))

        field = BooleanField(permission_classes=(IsAuthenticated(),))
        authenticated_user = Namespace(is_authenticated=True)
        authenticated_request = Namespace(user=authenticated_user)
        self.assertTrue(field.check_permission(authenticated_request))

        unauthenticated_user = Namespace(is_authenticated=False)
        unauthenticated_request = Namespace(user=unauthenticated_user)
        self.assertFalse(field.check_permission(unauthenticated_request))

    def test_multiple_permission_checking(self):
        """
        Field check_permission should only return true if all of its permissions return true
        """

        field = BooleanField(permission_classes=(AllowAny(), AllowNone()))
        self.assertFalse(field.check_permission({}))

        field = BooleanField(permission_classes=(AllowNone(), AllowAny()))
        self.assertFalse(field.check_permission({}))

        field = BooleanField(permission_classes=(AllowNone(), AllowNone()))
        self.assertFalse(field.check_permission({}))

        field = BooleanField(permission_classes=(AllowAny(), AllowAny()))
        self.assertTrue(field.check_permission({}))


class TrackSerializer(SerializerPermissionMixin, serializers.ModelSerializer):
    order = CharField(permission_classes=(AllowAny(),))
    title = CharField(permission_classes=(AllowAny(),))

    class Meta:
        model = Track
        fields = ('order', 'title')


class SerializerFieldTests(TestCase):
    def setUp(self):
        self.album = Album.objects.create(album_name='Album Name',
                                          artist='Album Artist')

        Track.objects.create(album=self.album,
                             order=1,
                             title='Public Service Announcement',
                             duration=245)

    def get_album_serializer(self, _tracks):
        class AlbumSerializer(FieldPermissionSerializerMixin, serializers.ModelSerializer):
            album_name = CharField(permission_classes=(AllowAny(),))
            artist = CharField(permission_classes=(AllowAny(),))
            tracks = _tracks

            class Meta:
                model = Album
                fields = ('album_name', 'artist', 'tracks')

        return AlbumSerializer

    def test_many_false_serializer_field(self):
        field = TrackSerializer(permission_classes=(AllowNone(),))
        self.assertFalse(field.check_permission({}))

    def test_many_true_serializer_field(self):
        field = TrackSerializer(permission_classes=(AllowNone(),), many=True)

        self.assertFalse(field.check_permission({}))

    def test_many_false_serializer_field_removed(self):
        tracks = TrackSerializer(permission_classes=(AllowNone(),))

        album_serializer = self.get_album_serializer(tracks)(instance=self.album, context={'request': {}})

        self.assertFalse('tracks' in album_serializer.data)

    def test_many_true_serializer_field_removed(self):
        tracks = TrackSerializer(permission_classes=(AllowNone(),), many=True)

        album_serializer = self.get_album_serializer(tracks)(instance=self.album, context={'request': {}})

        self.assertFalse('tracks' in album_serializer.data)


class TrackPermissionSerializer(SerializerPermissionMixin, FieldPermissionSerializerMixin, serializers.ModelSerializer):
    order = CharField(permission_classes=(AllowAny(),))
    title = CharField(permission_classes=(AllowAny(),))
    duration = IntegerField(permission_classes=(IsAuthenticated(), ))

    class Meta:
        model = Track
        fields = ('order', 'title', 'duration')


class AlbumNestedSerializer(FieldPermissionSerializerMixin, serializers.ModelSerializer):
    album_name = CharField(permission_classes=(AllowAny(),))
    artist = CharField(permission_classes=(AllowAny(),))
    tracks = TrackPermissionSerializer(many=True, permission_classes=(AllowAny(),))

    class Meta:
        model = Album
        fields = ('album_name', 'artist', 'tracks')


class NestedSerializerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='Album Artist', email='jacob@jacob.com', password='top_secret')
        self.album = Album.objects.create(album_name='Album Name',
                                          artist='Album Artist')

        Track.objects.create(album=self.album,
                             order=1,
                             title='Public Service Announcement',
                             duration=245)

        self.request = RequestFactory().get(f'/album/{self.album.album_name}')
        self.request.user = self.user

    def test_request_context_passed_to_nested_serializer(self):
        album_serializer = AlbumNestedSerializer(instance=self.album, context={'request': self.request})
        self.assertTrue(album_serializer.fields['tracks'].context['request'] == self.request)
        self.assertTrue('duration' in album_serializer.data['tracks'][0])

        self.request.user = AnonymousUser()
        album_serializer = AlbumNestedSerializer(instance=self.album, context={'request': self.request})
        self.assertFalse('duration' in album_serializer.data['tracks'][0])


class StrictSerializerTests(TestCase):
    def test_undeclared_model_field_is_rejected(self):
        class UnsafeSerializer(FieldPermissionSerializerMixin, serializers.ModelSerializer):
            class Meta:
                model = Album
                fields = ('album_name',)

        serializer = UnsafeSerializer(context={'request': {}})
        with self.assertRaisesRegex(RuntimeError, 'album_name'):
            serializer.fields

    def test_plain_declared_field_is_rejected(self):
        class UnsafeSerializer(FieldPermissionSerializerMixin, serializers.Serializer):
            public = serializers.CharField()

        with self.assertRaisesRegex(RuntimeError, 'public'):
            UnsafeSerializer(context={'request': {}}).fields

    def test_empty_permissions_hide_field(self):
        class SafeSerializer(FieldPermissionSerializerMixin, serializers.Serializer):
            hidden = CharField()
            public = CharField(permission_classes=(AllowAny(),))

        self.assertEqual(list(SafeSerializer(context={'request': {}}).fields), ['public'])
