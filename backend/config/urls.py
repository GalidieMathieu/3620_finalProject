from django.contrib import admin
from django.urls import include, path
from apps.customer.session import session
from config.views import health, ready

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health, name='health'),
    path('api/ready/', ready, name='ready'),
    path('api/customer/session/', session, name='customer-session'),
    path('api/simulation/v1/', include('apps.simulation.urls')),
]
