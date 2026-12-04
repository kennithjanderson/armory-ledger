"""Optional, invitation-only integration with an Authentik API v3 instance."""

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit
from uuid import UUID, uuid4

import httpx
from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy.orm import Session

from app.models.notification import SystemSetting


SETTING_KEY = "plugin:authentik_invitation"
DEFAULT_CONFIG = {"api_url": "", "flow_uuid": "", "token_encrypted": ""}


class AuthentikInvitationError(Exception):
    """Safe-to-display invitation error without provider response details."""


def _normalize_url(value: str, *, allow_blank: bool = False) -> str:
    value = value.strip().rstrip("/")
    if not value and allow_blank:
        return ""
    try:
        parsed = urlsplit(value)
        valid_url = (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and (parsed.port is None or 1 <= parsed.port <= 65535)
            and parsed.username is None
            and parsed.password is None
            and not parsed.query
            and not parsed.fragment
        )
    except ValueError:
        valid_url = False
    if not valid_url or len(value) > 500 or any(ord(c) < 32 for c in value):
        raise ValueError("Authentik API URL must be an HTTPS base URL without credentials, query, or fragment.")
    return value


def _normalize_flow(value: str, *, allow_blank: bool = False) -> str:
    value = value.strip()
    if not value and allow_blank:
        return ""
    try:
        return str(UUID(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Authentik enrollment flow must be a flow UUID.") from exc


def _decrypt_token(encrypted: str, secret_key: str) -> str:
    if not encrypted:
        return ""
    if not secret_key:
        raise ValueError("Configure ARMORY_SECRET_KEY before storing or using an Authentik API token.")
    try:
        return Fernet(secret_key.encode()).decrypt(encrypted.encode()).decode()
    except (InvalidToken, ValueError, TypeError) as exc:
        raise ValueError("Stored Authentik token cannot be decrypted; clear it and enter the token again.") from exc


def public_authentik_settings(db: Session, secret_key: str | None) -> dict:
    row = db.get(SystemSetting, SETTING_KEY)
    config = {**DEFAULT_CONFIG, **(row.value if row else {})}
    token_set = bool(config["token_encrypted"])
    token_usable = False
    if token_set and secret_key:
        try:
            token_usable = bool(_decrypt_token(config["token_encrypted"], secret_key))
        except ValueError:
            token_usable = False
    try:
        api_url = _normalize_url(config["api_url"], allow_blank=True)
        flow_uuid = _normalize_flow(config["flow_uuid"], allow_blank=True)
    except ValueError:
        api_url, flow_uuid = "", ""
    return {
        "api_url": api_url,
        "flow_uuid": flow_uuid,
        "token_set": token_set,
        "key_configured": bool(secret_key),
        "token_usable": token_usable,
        "configured": bool(api_url and flow_uuid and token_usable),
    }


def save_authentik_settings(
    db: Session,
    payload: dict,
    secret_key: str | None,
) -> dict:
    allowed = {"api_url", "flow_uuid", "api_token", "clear_api_token"}
    if set(payload) - allowed:
        raise ValueError("Unknown Authentik plugin setting.")
    api_url = payload.get("api_url", "")
    flow_uuid = payload.get("flow_uuid", "")
    api_token = payload.get("api_token", "")
    clear_token = payload.get("clear_api_token", False)
    if not isinstance(api_url, str) or not isinstance(flow_uuid, str):
        raise ValueError("Invalid Authentik plugin settings.")
    if not isinstance(api_token, str) or len(api_token) > 4096:
        raise ValueError("Invalid Authentik API token.")
    if type(clear_token) is not bool:
        raise ValueError("Clear-token selection must be a boolean.")
    if clear_token and api_token.strip():
        raise ValueError("Choose a replacement token or clear the stored token, not both.")

    row = db.get(SystemSetting, SETTING_KEY)
    config = {**DEFAULT_CONFIG, **(row.value if row else {})}
    config["api_url"] = _normalize_url(api_url, allow_blank=True)
    config["flow_uuid"] = _normalize_flow(flow_uuid, allow_blank=True)

    if clear_token:
        config["token_encrypted"] = ""
    elif api_token.strip():
        if not secret_key:
            raise ValueError("Configure ARMORY_SECRET_KEY before storing an Authentik API token.")
        try:
            config["token_encrypted"] = Fernet(secret_key.encode()).encrypt(api_token.strip().encode()).decode()
        except (ValueError, TypeError) as exc:
            raise ValueError("ARMORY_SECRET_KEY is invalid; the Authentik token was not saved.") from exc

    if row:
        row.value = config
    else:
        db.add(SystemSetting(key=SETTING_KEY, value=config))
    db.commit()
    return public_authentik_settings(db, secret_key)


def _validated_email(value: str) -> str:
    email = value.strip()
    if (
        len(email) > 254
        or not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+", email)
        or any(ord(character) < 32 for character in email)
    ):
        raise AuthentikInvitationError("Enter a valid email address.")
    return email


def send_authentik_invitation(
    db: Session,
    email: str,
    secret_key: str | None,
    *,
    client_factory=httpx.Client,
) -> None:
    """Create a single-use invite and ask Authentik to email its recipient.

    The bearer token is encrypted in the application database and sent only in
    the Authorization header. Redirects are disabled to prevent forwarding it.
    """
    public = public_authentik_settings(db, secret_key)
    if not public["configured"]:
        raise AuthentikInvitationError(
            "Authentik invitations are not fully configured. Review Admin → Plugins."
        )
    row = db.get(SystemSetting, SETTING_KEY)
    config = {**DEFAULT_CONFIG, **(row.value if row else {})}
    try:
        token = _decrypt_token(config["token_encrypted"], secret_key or "")
    except ValueError as exc:
        raise AuthentikInvitationError(str(exc)) from exc
    recipient = _validated_email(email)
    invite_id = str(uuid4())
    expires = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    headers = {"Authorization": f"Bearer {token}"}
    create_url = f"{config['api_url']}/api/v3/stages/invitation/invitations/"

    try:
        with client_factory(timeout=10.0, follow_redirects=False) as client:
            created = client.post(
                create_url,
                headers=headers,
                json={
                    "name": f"armory-ledger-{invite_id}",
                    "flow": config["flow_uuid"],
                    "single_use": True,
                    "expires": expires,
                    "fixed_data": {"email": recipient},
                },
            )
            created.raise_for_status()
            invitation = created.json()
            if not isinstance(invitation, dict):
                raise AuthentikInvitationError(
                    "Authentik returned an invalid invitation response; email was not sent."
                )
            provider_id = invitation.get("pk") or invitation.get("id")
            if not provider_id:
                raise AuthentikInvitationError(
                    "Authentik created the invitation but returned no invitation ID; email was not sent."
                )
            try:
                UUID(str(provider_id))
            except (ValueError, TypeError, AttributeError) as exc:
                raise AuthentikInvitationError(
                    "Authentik returned an invalid invitation ID; email was not sent."
                ) from exc
            sent = client.post(
                f"{create_url}{provider_id}/send_email/",
                headers=headers,
                json={"email_addresses": [recipient]},
            )
            sent.raise_for_status()
    except AuthentikInvitationError:
        raise
    except httpx.TimeoutException as exc:
        raise AuthentikInvitationError(
            "Authentik did not respond in time. Check the integration and invitation status before retrying."
        ) from exc
    except httpx.HTTPStatusError as exc:
        phase = "email" if "send_email" in str(exc.request.url) else "create"
        if phase == "email":
            message = "Authentik created the invitation but could not send its email. Check Authentik email configuration before retrying."
        else:
            message = "Authentik rejected the invitation request. Check the API token, flow UUID, and Authentik configuration."
        raise AuthentikInvitationError(message) from exc
    except httpx.RequestError as exc:
        raise AuthentikInvitationError(
            "Armory Ledger could not reach Authentik. Check the configured API URL and network access."
        ) from exc
    except ValueError as exc:
        raise AuthentikInvitationError(
            "Authentik returned an invalid response. Check the Authentik API version and integration setup."
        ) from exc
