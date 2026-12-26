[![Build Status](https://travis-ci.org/InterSIS/django-rest-serializer-field-permissions.svg?branch=master)](https://travis-ci.org/InterSIS/django-rest-serializer-field-permissions)
[![Code Climate](https://codeclimate.com/github/InterSIS/django-rest-serializer-field-permissions/badges/gpa.svg)](https://codeclimate.com/github/InterSIS/django-rest-serializer-field-permissions)
[![Coverage Status](https://coveralls.io/repos/InterSIS/django-rest-serializer-field-permissions/badge.svg?branch=master&service=github)](https://coveralls.io/github/InterSIS/django-rest-serializer-field-permissions?branch=master)
[![PyPI version](https://badge.fury.io/py/django-rest-serializer-field-permissions.svg)](http://badge.fury.io/py/django-rest-serializer-field-permissions)

django-rest-serializer-field-permissions
=============

Security scope
--------------

This library filters *output fields*; it does not enforce write permissions or
replace DRF view/object permissions. Permission checks receive the request, not
the view or serialized object, so do not use them for object-specific access.
ModelSerializer auto-generated fields (including relations) are ordinary DRF
fields and have no permission check. Declare every output field explicitly
with a permission-aware field and `permission_classes`, using `AllowAny()`
only for fields that are intentionally public. Fields not supported by the
provided wrappers (including relation, UUID, duration, IP, dict and file path
fields) require a custom field mixed with `PermissionMixin` or another
serializer-level authorization strategy. Nested serializers need their own
field permission checks. Review both serializer output and API writes when
using this library.

**Upgrade note:** serializers using `FieldPermissionSerializerMixin` now raise
an error on fields without `check_permission`. Fields with no permissions are
removed, and custom permissions inheriting the base class deny by default.
Audit all existing serializers before upgrading and explicitly mark public
fields with `AllowAny()`.

Add field-by-field permission classes to your serializer fields that look like this:

```python
  from rest_framework import serializers
  from rest_framework_serializer_field_permissions import fields
  from rest_framework_serializer_field_permissions.permissions import AllowAny, IsAuthenticated
  from rest_framework_serializer_field_permissions.serializers import FieldPermissionSerializerMixin

  class PersonSerializer(FieldPermissionSerializerMixin, serializers.Serializer):

      # Only allow authenticated users to retrieve family and given names
      family_names = fields.CharField(permission_classes=(IsAuthenticated(), ))
      given_names = fields.CharField(permission_classes=(IsAuthenticated(), ))
      
      # Allow all users to retrieve nick name
      nick_name = fields.CharField(permission_classes=(AllowAny(), ))

```

Getting Involved, New Features, Etc.
------------------------------------

This project is in *maintenance mode*. I can offer the following support/upgrades:
  * Ongoing compatibility with DRF version 3.
  * Ongoing compatibility with Django version 3.
  * If future major versions of Django and DRF are roughly compatible with this plugin, then I hope to offer ongoing support for those as well.
  * Adding new fields to the library's drop-in replacements as Django adds new fields.

Several people have offered really great ideas for how to improve this library. Unfortunately, I don't use this library regularly myself and it takes me a day or two to spin myself back up on it to the point where I can safely and responsibly consider the impacts of proposed changes. And at this time, I'm unable to fulfill that responsibility.

If you have a change/issue that falls under one of the bullet points above, please feel free to raise it in the issue tracker!

Complete Tutorial
----------------

This example builds on the example Django REST Framework API in the [DRF 3.9 documentation](https://github.com/encode/django-rest-framework/tree/3.9.x#example). Please make sure that you have completed that tutorial before beginning this one.

Install this module into your environment:

```
  $ pip install django-rest-serializer-field-permissions~=3.0
```

Install this module into Django by adding it to your `INSTALLED_APPS`.
```python
  INSTALLED_APPS = (
  # ...
      'rest_framework_serializer_field_permissions',
  # ...
  )
```


Now you can add retrieve permissions to individual fields. You must import the modules and classes shown below, mix `FieldPermissionSerializerMixin` as the **leftmost** parent to your serializers, and then define your fields using the provided drop-in field classes.

For example, modify the root `urls.py` you created in the DRF tutorial with the following code:

```python
from django.conf.urls import url, include
from django.contrib.auth.models import User
from rest_framework import routers, serializers, viewsets

from rest_framework_serializer_field_permissions import fields                                      # <--
from rest_framework_serializer_field_permissions.serializers import FieldPermissionSerializerMixin  # <--
from rest_framework_serializer_field_permissions.permissions import AllowAny, IsAuthenticated       # <--

# Serializers define the API representation.
class UserSerializer(FieldPermissionSerializerMixin, serializers.ModelSerializer):       # <--
    class Meta:
        model = User
        fields = ('username', 'email', 'is_staff')

    username = fields.CharField(permission_classes=(AllowAny(), ))                                  # <--
    email = fields.EmailField(permission_classes=(IsAuthenticated(), ))                             # <--
    is_staff = fields.BooleanField(permission_classes=(AllowAny(), ))                               # <--

# ViewSets define the view behavior.
class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

# Routers provide an easy way of automatically determining the URL conf.
router = routers.DefaultRouter()
router.register(r'users', UserViewSet)

# Wire up our API using automatic URL routing.
# Additionally, we include login URLs for the browsable API.
urlpatterns = [
    url(r'^', include(router.urls)),
    url(r'^api-auth/', include('rest_framework.urls', namespace='rest_framework'))
]

```

Now, only authenticated users will be able to retrieve your users' emails. You can confirm this by creating a superuser account, if you haven't already, and visiting [http://localhost:8000/users/](http://localhost:8000/users) as both an authenticated user and an unauthenticated visitor.

Alternately, you could have restricted retrieve access to the `username` field with the code:

```python
    username = fields.CharField(permission_classes=(IsAuthenticated(), ))
```

You can define your own permissions classes that operate on any aspect of the incoming `request`, and you can specify multiple `permission_classes` on a field: all provided permissions must be satisfied for the visitor to retrieve the given field.

Use
---

### Installation

Install the module in your Python distribution or virtualenv:

    $ pip install django-rest-serializer-field-permissions

Add the application to your `INSTALLED_APPS`:

```python
  INSTALLED_APPS = (
  ...
  'rest_framework_serializer_field_permissions',
  ...
  )
```

### Adding Permissions

In your serializers, mix `FieldPermissionSerializerMixin` into your serializer classes, as the left-most parent. The fields
provided by `rest_framework_serializer_field_permissions.fields` accept `permission_classes` as a sequence of
permission instances:

```python
  from rest_framework import serializers
  
  from rest_framework_serializer_field_permissions import fields
  from rest_framework_serializer_field_permissions.serializers import FieldPermissionSerializerMixin
  from rest_framework_serializer_field_permissions.permissions import AllowAny, IsAuthenticated

  class UserSerializer(FieldPermissionSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('username', 'email', 'is_staff')

    username = fields.CharField(permission_classes=(AllowAny(), ))
    email = fields.EmailField(permission_classes=(IsAuthenticated(), ))
    is_staff = fields.BooleanField(permission_classes=(AllowAny(), ))

```

The `FieldPermissionSerializerMixin` may be mixed with any DRF serializer class, not just `ModelSerializer`.

You can write your own permission classes by sub-classing `BaseFieldPermission` in `permissions.py`.

How it Works
------------

The `FieldPermissionSerializerMixin` provides its own `fields` property, which DRF serializers call to get a list
of their own fields. The amended `fields` property checks for permission-bearing fields, forces them to check their
permissions against the request, and scrubs from the return any fields which fail their permission checks.

Compatibility
-------------

This package is tested for compatibility against the following software versions:

* Django Rest Framework 3.11
* Django 2.2, 3.0
* Python 3.7

This package may incidentally be compatible with other similar versions of the above software. See tox.ini for specific minor versions tested.

Additional Requirements
-----------------------

None

