from urllib.parse import urlsplit

import requests
from flask import current_app

from .check_secrets import decrypt_secret


def _escape_markdown(value):
    value = value.replace("\\", "\\\\")
    for character in "*_~`|>":
        value = value.replace(character, f"\\{character}")
    return value


def validate_discord_webhook_url(webhook_url):
    if not isinstance(webhook_url, str) or not webhook_url:
        raise ValueError("Enter a Discord webhook URL.")
    try:
        webhook = urlsplit(webhook_url)
    except ValueError as error:
        raise ValueError(
            "The webhook URL must be an HTTPS Discord webhook URL."
        ) from error
    if (
        webhook.scheme != "https"
        or webhook.hostname not in {"discord.com", "discordapp.com"}
        or not webhook.path.startswith("/api/webhooks/")
    ):
        raise ValueError("The webhook URL must be an HTTPS Discord webhook URL.")


def validate_discord_role_id(role_id):
    if not isinstance(role_id, str) or not role_id.isascii() or not role_id.isdigit():
        raise ValueError("Enter the numeric ID of the Discord role to mention.")


def validate_discord_configuration(webhook_url, role_id):
    validate_discord_webhook_url(webhook_url)
    validate_discord_role_id(role_id)


def resolve_store_discord_configuration(settings):
    webhook_url = (
        decrypt_secret(settings.discord_store_webhook_encrypted)
        if settings and settings.discord_store_webhook_encrypted
        else current_app.config.get("DISCORD_STORE_WEBHOOK_URL", "")
    )
    role_id = (
        settings.discord_store_role_id
        if settings and settings.discord_store_role_id
        else current_app.config.get("DISCORD_STORE_ROLE_ID", "")
    )
    return webhook_url, role_id


def _send_discord_message(webhook_url, role_id, content, context):
    payload = {
        "content": content,
        "allowed_mentions": {"parse": [], "roles": [role_id], "users": []},
    }
    try:
        response = requests.post(
            webhook_url,
            json=payload,
            timeout=(3, 5),
            allow_redirects=False,
        )
    except requests.RequestException as error:
        current_app.logger.error(
            "Discord %s failed (%s).",
            context,
            type(error).__name__,
        )
        return False

    if not 200 <= response.status_code < 300:
        current_app.logger.error(
            "Discord %s returned HTTP %s.",
            context,
            response.status_code,
        )
        return False
    return True


def send_discord_test_message(webhook_url, role_id):
    validate_discord_configuration(webhook_url, role_id)
    return _send_discord_message(
        webhook_url,
        role_id,
        f"<@&{role_id}>: **Discord webhook test**",
        "webhook test",
    )


def send_store_purchase_notification(
    settings, order_id, product_name, team_name
):
    try:
        webhook_url, role_id = resolve_store_discord_configuration(settings)
    except ValueError as error:
        current_app.logger.error(
            "Discord purchase notification could not read saved settings (%s).",
            type(error).__name__,
        )
        return False
    if not webhook_url:
        return None

    try:
        validate_discord_configuration(webhook_url, role_id)
    except ValueError as error:
        current_app.logger.error(
            "Discord purchase notification has invalid settings (%s).",
            type(error).__name__,
        )
        return False

    content = (
        f"<@&{role_id}>: **{_escape_markdown(product_name)}** purchased by "
        f"**{_escape_markdown(team_name)}**"
    )
    return _send_discord_message(
        webhook_url,
        role_id,
        content,
        f"purchase notification for order {order_id}",
    )
