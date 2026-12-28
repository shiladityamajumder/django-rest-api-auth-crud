"""Building blocks shared by every model."""

import uuid

from django.db import models


class BaseModel(models.Model):
    """UUIDv7 primary key and timestamps.

    UUIDv7 starts with the creation time, so new rows go to the end of the index as they
    would with integers, yet clients cannot guess other ids or count your records.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
