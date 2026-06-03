from typing import Optional
from sqlalchemy.orm import load_only
from sqlalchemy import inspect as sa_inspect


def fields_to_load_only(model, fields: list[str]):
    """
    Convert a list of field name strings to a load_only() option.
    Silently ignores relationship names and unknown fields.
    Returns None if no valid column fields remain.
    """
    mapper = sa_inspect(model)
    col_keys = {c.key for c in mapper.mapper.column_attrs}
    valid = [getattr(model, f) for f in fields if f in col_keys]
    return load_only(*valid) if valid else None
