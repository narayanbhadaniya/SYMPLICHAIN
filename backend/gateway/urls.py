from django.urls import path
from . import views

urlpatterns = [
    path('health/',         views.health_check,   name='health'),
    path('submit/',         views.submit_request,  name='submit'),
    path('status/<int:request_id>/', views.request_status, name='status'),
    path('queue/',          views.queue_status,    name='queue'),
]
