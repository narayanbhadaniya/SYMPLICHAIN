from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from .models import APIRequest
from .rate_limiter import enqueue_request, queue_depth


@api_view(['POST'])
@permission_classes([AllowAny])  # Remove AllowAny in production — use auth
def submit_request(request):
    """
    POST /api/submit/
    Body: { "customer_id": "cust_42", "data": { ...your payload... } }

    Saves request to DB and pushes to Redis queue.
    Returns immediately — processing happens async via Celery.
    """
    customer_id  = request.data.get('customer_id')
    request_data = request.data.get('data', {})

    if not customer_id:
        return Response(
            {'error': 'customer_id is required'},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Save to DB for tracking
    db_record = APIRequest.objects.create(
        customer_id=customer_id,
        request_data=request_data,
        status='pending',
    )

    # Push to Redis queue (with db ID so worker can update it)
    enqueue_request(customer_id, {**request_data, 'db_id': db_record.id})

    return Response({
        'request_id': db_record.id,
        'status':     'queued',
        'message':    'Request queued. Poll /api/status/<id>/ for result.',
    }, status=status.HTTP_202_ACCEPTED)


@api_view(['GET'])
@permission_classes([AllowAny])
def request_status(request, request_id):
    """
    GET /api/status/<request_id>/
    Returns current status and result (if done) of a queued request.
    """
    try:
        record = APIRequest.objects.get(id=request_id)
    except APIRequest.DoesNotExist:
        return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

    return Response({
        'request_id':  record.id,
        'customer_id': record.customer_id,
        'status':      record.status,
        'result':      record.result,
        'error':       record.error,
        'retries':     record.retries,
        'created_at':  record.created_at,
        'updated_at':  record.updated_at,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def queue_status(request):
    """
    GET /api/queue/
    Returns how many requests are pending per customer.
    Useful for monitoring during peak hours.
    """
    depths = queue_depth()
    return Response({
        'queue_depths': depths,
        'total_pending': sum(depths.values()),
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """GET /api/health/ — used by load balancer to check if server is alive."""
    return Response({'status': 'ok'})
