"""Purge only the public static asset prefix for this Armory Ledger instance."""

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


API_URL = "https://api.cloudflare.com/client/v4/zones/{zone_id}/purge_cache"
ZONE_ID_PATTERN = re.compile(r"^[0-9a-fA-F]{32}$")
HOST_PATTERN = re.compile(
    r"^(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)*"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$"
)


def load_config(path: Path) -> tuple[str, str, str]:
    with path.open("rb") as config_file:
        config = tomllib.load(config_file)

    zone_id = config.get("zone_id", "").strip()
    api_token = config.get("api_token", "").strip()
    public_host = config.get("public_host", "").strip().lower()

    if not ZONE_ID_PATTERN.fullmatch(zone_id):
        raise ValueError("zone_id must be a 32-character hexadecimal Cloudflare zone ID")
    if not api_token or any(character.isspace() for character in api_token):
        raise ValueError("api_token must be configured as a non-empty token")
    if not HOST_PATTERN.fullmatch(public_host):
        raise ValueError("public_host must be a hostname without a scheme, path, or port")

    return zone_id, api_token, public_host


def purge_static_prefix(path: Path) -> None:
    zone_id, api_token, public_host = load_config(path)
    payload = json.dumps({"prefixes": [f"{public_host}/static/"]}).encode("utf-8")
    request = Request(
        API_URL.format(zone_id=zone_id),
        data=payload,
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=15) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        try:
            response_body = json.loads(error.read().decode("utf-8"))
            messages = "; ".join(
                str(item.get("message", ""))
                for item in response_body.get("errors", [])
                if isinstance(item, dict)
            )
        except (ValueError, UnicodeDecodeError):
            messages = ""
        detail = f": {messages}" if messages else ""
        raise RuntimeError(f"Cloudflare cache purge failed with HTTP {error.code}{detail}") from None
    except URLError as error:
        raise RuntimeError(f"Cloudflare cache purge request failed: {error.reason}") from None

    if result.get("success") is not True:
        messages = "; ".join(
            str(item.get("message", ""))
            for item in result.get("errors", [])
            if isinstance(item, dict)
        )
        detail = f": {messages}" if messages else ""
        raise RuntimeError(f"Cloudflare cache purge was rejected{detail}")

    print(f"Purged Cloudflare cache for {public_host}/static/.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(".dev-cache-purge.toml"),
        help="host-only TOML configuration (default: .dev-cache-purge.toml)",
    )
    args = parser.parse_args()
    try:
        purge_static_prefix(args.config)
    except (OSError, tomllib.TOMLDecodeError, ValueError, RuntimeError) as error:
        print(f"Cloudflare cache purge failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
