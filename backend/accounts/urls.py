from django.urls import path
from .views import RegisterView,MeView,PasswordChangeView,PasswordResetRequestView,PasswordResetConfirmView
urlpatterns=[path("register/",RegisterView.as_view()),path("me/",MeView.as_view()),path("password/change/",PasswordChangeView.as_view()),path("password/reset/",PasswordResetRequestView.as_view()),path("password/reset/confirm/",PasswordResetConfirmView.as_view())]
