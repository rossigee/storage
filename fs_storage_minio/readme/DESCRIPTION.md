This module registers the ``minio://`` protocol for ``fs_storage``, backed by
the official MinIO Python SDK.

It is the piece that makes an ``fs.storage`` record with a ``minio://``
protocol work at all: without a registered implementation for the protocol,
``fsspec`` cannot open it. ``fs_attachment_minio`` builds on this one to serve
attachments from MinIO with presigned URLs.

TLS verification is on: the client is built with urllib3's defaults, and a
private-CA deployment points that CA at urllib3 (``ca_certs`` on the storage
options) rather than turning verification off.
