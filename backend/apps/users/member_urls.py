from django.urls import path

from .member_views import (
    MemberAppleLoginView,
    MemberGoogleLoginView,
    MemberLoginView,
    MemberLogoutView,
    MemberRefreshView,
)

urlpatterns = [
    path("login/", MemberLoginView.as_view(), name="member-auth-login"),
    path("google/", MemberGoogleLoginView.as_view(), name="member-auth-google"),
    path("apple/", MemberAppleLoginView.as_view(), name="member-auth-apple"),
    path("refresh/", MemberRefreshView.as_view(), name="member-auth-refresh"),
    path("logout/", MemberLogoutView.as_view(), name="member-auth-logout"),
]
