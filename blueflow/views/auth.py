"""Endpoints for user authentication."""

from django import shortcuts
from django.contrib import auth
from django.db import models
from django.utils.translation import gettext_lazy as _
from drf_spectacular import utils as spectacular_utils
from rest_framework import request, response, serializers, status, validators, views
from rest_framework.authtoken import serializers as rf_serializers

from blueflow import permissions
from blueflow.models import token as tokens


class Roles(models.TextChoices):
    admin = "admin", _("Administrator")
    bio = "bio", _("Biomedical")
    viewer = "viewer", _("Viewer")


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(allow_blank=False, min_length=5)
    password = serializers.CharField(allow_blank=False, min_length=5)


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(
        allow_blank=False,
        min_length=5,
        validators=(
            validators.UniqueValidator(
                queryset=auth.get_user_model().objects.all(),
                message="Username not avilable",
            ),
        ),
    )
    password = serializers.CharField(allow_blank=False, min_length=5)
    role = serializers.ChoiceField(choices=Roles.choices, default=Roles.viewer)


class LoginResponseSerializer(serializers.Serializer):
    token = serializers.CharField(allow_blank=False, min_length=5)


class LoginView(views.APIView):
    def post(self, request: request.Request) -> response.Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = shortcuts.get_object_or_404(
            auth.get_user_model(), username=data["username"]
        )
        authed = auth.authenticate(username=data["username"], password=data["password"])
        if authed is None:
            return response.Response(status=status.HTTP_401_UNAUTHORIZED)
        res = LoginResponseSerializer(data={"token": tokens.ApiToken.issue(user)})
        res.is_valid(raise_exception=True)
        return response.Response(res.validated_data, status=status.HTTP_200_OK)


class RegisterView(views.APIView):
    permission_classes = (permissions.IsAdmin,)

    def post(self, request: request.Request) -> response.Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = auth.get_user_model().objects.create(username=data["username"])
        user.set_password(data["password"])
        role = data["role"]
        if role == Roles.admin:
            permissions.IsAdmin.make_admin(user)
        elif role == Roles.bio:
            permissions.IsBiomedical.make_biomedical(user)
        user.save()
        res = LoginResponseSerializer(data={"token": tokens.ApiToken.issue(user)})
        res.is_valid(raise_exception=True)
        return response.Response(res.validated_data, status=status.HTTP_200_OK)


class ObtainTokenView(views.APIView):
    """Drop-in for DRF's obtain_auth_token: 400 on bad credentials, else {token}."""

    authentication_classes = ()
    permission_classes = ()

    @spectacular_utils.extend_schema(
        request=rf_serializers.AuthTokenSerializer,
        responses=LoginResponseSerializer,
    )
    def post(self, request: request.Request) -> response.Response:
        serializer = rf_serializers.AuthTokenSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        return response.Response({"token": tokens.ApiToken.issue(user)})
