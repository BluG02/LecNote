import boto3

from app.config import settings


def _client():
    return boto3.client(
        "s3",
        endpoint_url=settings.object_storage_endpoint,
        region_name=settings.object_storage_region,
        aws_access_key_id=settings.ncp_access_key,
        aws_secret_access_key=settings.ncp_secret_key,
    )


def upload_fileobj(fileobj, key: str) -> str:
    _client().upload_fileobj(fileobj, settings.object_storage_bucket, key)
    return key


def presigned_url(key: str, expires_in: int = 3600) -> str:
    return _client().generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.object_storage_bucket, "Key": key},
        ExpiresIn=expires_in,
    )
