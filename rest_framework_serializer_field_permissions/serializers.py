"""
Drop in serializer mixins.
"""


class FieldPermissionSerializerMixin(object):
    """
    Mixin to your serializer class as follows:

        class PersonSerializer(FieldPermissionSerializerMixin, serializers.ModelSerializer):

            family_names = fields.CharField(permission_classes=(IsAuthenticated(), ))
            given_names = fields.CharField(permission_classes=(IsAuthenticated(), ))
    """

    @property
    def fields(self):
        """
        Supercedes drf's serializers.ModelSerializer's fields property
        :return: a set of permission-scrubbed fields
        """
        ret = super(FieldPermissionSerializerMixin, self).fields
        request = self.context.get('request', None)

        if request is None:
            raise RuntimeError(
                "Request object not available. Pass a request in the serializer context "
                "when using FieldPermissionSerializerMixin.")

        unprotected = [name for name, field in ret.items()
                       if not callable(getattr(field, 'check_permission', None))]
        if unprotected:
            raise RuntimeError(
                'Fields without permission checks: {}. Use permission-aware fields and '
                'explicit permission_classes (AllowAny for public fields).'.format(', '.join(unprotected)))

        forbidden_field_names = [
            field_name for field_name, field in ret.items() if not field.check_permission(request)
        ]

        for field_name in forbidden_field_names:
            ret.pop(field_name)

        return ret
