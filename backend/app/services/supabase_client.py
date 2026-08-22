"""Creates the server-side Supabase client (service role) for message storage."""

from __future__ import annotations

from functools import lru_cache

from supabase import Client, create_client

from ..config import Settings, get_settings


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    """
    Server-side Supabase client using the service role key.
    Bypasses RLS — never expose this client or key to the browser.
    """
    settings = get_settings()
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


def get_supabase_client_with_settings(settings: Settings) -> Client:
    return create_client(settings.supabase_url, settings.supabase_service_role_key)
