"""Генерация ключа лицензии.

Формат из ТЗ: "drl_" + UUID4 в hex (32 символа без дефисов) = 36 символов,
например drl_3f2a9c1e7b4d4e0a9f1c2b3d4e5f6a7b.
"""

from uuid import uuid4

LICENSE_KEY_PREFIX = "drl_"


def generate_license_key() -> str:
    return f"{LICENSE_KEY_PREFIX}{uuid4().hex}"
