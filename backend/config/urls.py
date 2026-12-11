from django.contrib import admin
from django.urls import include, path
from config.views import health, ready
from apps.market_data.install_status import InstallStatus

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health, name='health'),
    path('api/ready/', ready, name='ready'),
    path('api/market-data/install/', InstallStatus.as_view(), name='market-data-install'),
    path('api/customer/', include('apps.customer.urls')),
    path('api/simulation/v1/', include('apps.simulation.urls')),
]
