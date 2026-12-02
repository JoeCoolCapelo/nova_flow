import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
from django.conf import settings


def _get_s3_client(*, endpoint_url: str | None = None):
    return boto3.client(
        "s3",
        endpoint_url=endpoint_url or settings.STORAGE_ENDPOINT_URL,
        aws_access_key_id=settings.STORAGE_ACCESS_KEY,
        aws_secret_access_key=settings.STORAGE_SECRET_KEY,
        use_ssl=settings.STORAGE_USE_SSL,
        config=Config(signature_version="s3v4"),
    )


def ensure_bucket_exists(client=None) -> None:
    """Crée automatiquement le bucket privé s'il n'existe pas encore (dev/MinIO)."""
    s3 = client or _get_s3_client()
    bucket = settings.STORAGE_BUCKET_NAME
    try:
        s3.head_bucket(Bucket=bucket)
    except ClientError:
        s3.create_bucket(Bucket=bucket)


def upload_object(*, storage_key: str, content: bytes, content_type: str) -> None:
    client = _get_s3_client()
    ensure_bucket_exists(client)
    extra_args = {
        "Bucket": settings.STORAGE_BUCKET_NAME,
        "Key": storage_key,
        "Body": content,
        "ContentType": content_type,
    }
    if settings.STORAGE_USE_SSL:
        extra_args["ServerSideEncryption"] = "AES256"
    client.put_object(**extra_args)


def delete_object(*, storage_key: str) -> None:
    client = _get_s3_client()
    client.delete_object(Bucket=settings.STORAGE_BUCKET_NAME, Key=storage_key)


def generate_presigned_download_url(
    *,
    storage_key: str,
    original_filename: str,
    expires_in_seconds: int = 300,
) -> str:
    """Génère une URL signée valable 5 minutes pour téléchargement sécurisé (§6.D)."""
    public_endpoint = getattr(settings, "STORAGE_PUBLIC_ENDPOINT_URL", "") or settings.STORAGE_ENDPOINT_URL
    client = _get_s3_client(endpoint_url=public_endpoint)
    safe_name = original_filename.replace('"', "").replace("\r", "").replace("\n", "")
    return client.generate_presigned_url(
        ClientMethod="get_object",
        Params={
            "Bucket": settings.STORAGE_BUCKET_NAME,
            "Key": storage_key,
            "ResponseContentDisposition": f'attachment; filename="{safe_name}"',
        },
        ExpiresIn=expires_in_seconds,
    )
