from django.urls import include, path

urlpatterns = [
    path("api/", include("lms_api.urls")),
]
