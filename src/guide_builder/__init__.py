"""Modular zero-dependency static site builder for care-evidence."""

from .schema import load_config, load_products
from .templates import render_about_html, render_detail_html, render_index_html
from .viewmodel import (
    CAT_ORDER,
    FORBIDDEN_PUBLIC_TERMS,
    SCENES,
    build_catalog_index,
    build_detail_viewmodel,
    find_forbidden_terms,
)

__all__ = [
    "CAT_ORDER",
    "FORBIDDEN_PUBLIC_TERMS",
    "SCENES",
    "build_catalog_index",
    "build_detail_viewmodel",
    "find_forbidden_terms",
    "load_config",
    "load_products",
    "render_about_html",
    "render_detail_html",
    "render_index_html",
]
