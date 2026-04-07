from django.db import models


class APIRequest(models.Model):
    """
    Tracks every request sent through the rate-limited gateway.
    Status moves: pending → processing → done / failed
    """
    STATUS_CHOICES = [
        ('pending',    'Pending'),
        ('processing', 'Processing'),
        ('done',       'Done'),
        ('failed',     'Failed'),
    ]

    customer_id  = models.CharField(max_length=100, db_index=True)
    request_data = models.JSONField()
    status       = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    result       = models.JSONField(null=True, blank=True)
    error        = models.TextField(null=True, blank=True)
    retries      = models.IntegerField(default=0)

    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"[{self.status}] Customer {self.customer_id} @ {self.created_at:%H:%M:%S}"
