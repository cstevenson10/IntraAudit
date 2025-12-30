"""
IntraAudit Application Models
Copyright (c) 2025 Connor Stevenson. All Rights Reserved.
Email: connordstevenson1@gmail.com

This file is part of proprietary software. Unauthorized copying, modification,
distribution, or use is strictly prohibited.
"""

from django.db import models
from django.conf import settings
from django.utils import timezone

# Create your models here.
class Audit(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=200, default="Unnamed Audit")  # User-provided name for the audit
    audit_data = models.JSONField(default=dict)  # Store the full audit results as JSON
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Audit '{self.name}' by {self.user.email} at {self.created_at}"

    class Meta:
        ordering = ['-created_at']  # Most recent first


class Store(models.Model):
    # TODO: Both these fields can be smaller
    code = models.PositiveSmallIntegerField(primary_key=True)
    name = models.CharField(max_length=200) # NOTE: Consider deleting?
    
    def __str__(self):
        return f"Name: {self.name}, Code: {self.code}"

# NOTE: maybe add class foodsheet to track which transfer comes from which foodsheet

class Transfer(models.Model):
    # Transfer direction
    BUY = 'buy'
    SELL = 'sell'

    DIRECTION_CHOICES = [
        (BUY, 'buy'),
        (SELL, 'sell'),
    ]

    direction = models.CharField(
        max_length=4,
        choices=DIRECTION_CHOICES,
        default=BUY,
    )

    # Rest of transfer details
    reporting_store = models.ForeignKey(Store, related_name='source_transfers', on_delete=models.CASCADE)
    target_store = models.ForeignKey(Store, related_name='target_transfers', on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)  
    transfer_date = models.DateTimeField("transfer date")

    def __str__(self):
        return f"Store {self.reporting_store.code} transferred ${self.amount} to {self.target_store.code} on {self.transfer_date}"


class MatchedTransfer(models.Model):
    # Transfer details
    audit = models.ForeignKey(Audit, on_delete=models.CASCADE)
    source_transfer = models.ForeignKey(Transfer, related_name='matched_source', on_delete=models.CASCADE)
    target_transfer = models.ForeignKey(Transfer, related_name='matched_target', on_delete=models.CASCADE)

    def __str__(self):
        return f"Matched >>{self.source_transfer}<< to >>{self.target_transfer}<<"


class MismatchedTransfer(models.Model):
    # Transfer details
    audit = models.ForeignKey(Audit, on_delete=models.CASCADE)
    source_transfer = models.ForeignKey(Transfer, related_name='mismatched_source', on_delete=models.CASCADE)
    target_transfer = models.ForeignKey(Transfer, related_name='mismatched_target', on_delete=models.CASCADE)

    def __str__(self):
        return f"Mismatch >>{self.source_transfer}<< from >>{self.target_transfer}<<"
    # Additional fields can be added to capture mismatch details

class UnmatchedTransfer(models.Model):
    # Transfer details
    audit = models.ForeignKey(Audit, on_delete=models.CASCADE)
    transfer = models.ForeignKey(Transfer, related_name='unmatched_transfers', on_delete=models.CASCADE)

    def __str__(self):
        return f"Unmatched transfer from >>{self.transfer.reporting_store}<< to >>{self.transfer.target_store}<<"



