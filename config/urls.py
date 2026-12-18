from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("auth/", include("authapp.api.urls")),
    path("super-admin/", include("adminapp.api.urls")),
    path("billing/", include("billingapp.api.urls")),
    path("content/", include("contentapp.api.urls")),
    path("farmer/", include("farmerapp.api.urls")),
    path("fpo/", include("fpoapp.api.urls")),
    path("client/", include("clientapp.api.urls")),
    path("org/", include("orgapp.api.urls")),
    path("notifications/", include("notificationapp.urls")),
    path("integration/", include("integrationapp.api.urls")),
]
