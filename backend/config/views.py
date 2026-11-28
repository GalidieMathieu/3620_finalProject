"""Operational checks independent of Market-data availability."""
from django.db import DatabaseError, connection
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response


@api_view(['GET'])
@authentication_classes([])
@permission_classes([])
def health(request):
    return Response({'status': 'ok', 'service': 'northstar-api'})


@api_view(['GET'])
@authentication_classes([])
@permission_classes([])
def ready(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
    except DatabaseError:
        return Response({'status': 'unavailable', 'database': 'unavailable'}, status=503)
    return Response({'status': 'ok', 'database': 'ok'})
