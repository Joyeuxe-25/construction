from django.contrib import admin
from django.urls import include,path
from drf_spectacular.views import SpectacularAPIView,SpectacularRedocView,SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenRefreshView
from accounts.views import LoginView,LogoutView
urlpatterns=[path("admin/",admin.site.urls),path("api/v1/accounts/login/",LoginView.as_view()),path("api/v1/accounts/logout/",LogoutView.as_view()),path("api/v1/accounts/token/refresh/",TokenRefreshView.as_view()),path("api/v1/accounts/",include("accounts.urls")),path("api/v1/",include("companies.urls")),path("api/v1/",include("sites.urls")),path("api/v1/",include("workers.urls")),path("api/v1/",include("attendance.urls")),path("api/v1/",include("inventory.urls")),path("api/v1/",include("progress.urls")),path("api/v1/",include("issues.urls")),path("api/v1/",include("inspections.urls")),path("api/v1/",include("notifications.urls")),path("api/v1/",include("reports.urls")),path("api/schema/",SpectacularAPIView.as_view(),name="schema"),path("api/docs/",SpectacularSwaggerView.as_view(url_name="schema"),name="swagger-ui"),path("api/redoc/",SpectacularRedocView.as_view(url_name="schema"),name="redoc")]
