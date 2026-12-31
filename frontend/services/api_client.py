
"""Authenticated REST client for the AICUXORA FastAPI backend."""

import math
import requests

from config import API_BASE_URL, TIMEOUT_SECONDS


LEVELS = ("LOW", "MEDIUM", "HIGH", "CRITICAL")
DECISIONS = ("ALLOW", "REVIEW", "BLOCK", "REDACT")


class APIError(Exception):
    """Carries a safe, user-facing API error message."""


def _headers(token=None):
    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    return headers


def _request(method, url, token=None, **kwargs):
    try:
        response = requests.request(
            method,
            url,
            headers=_headers(token),
            timeout=TIMEOUT_SECONDS,
            allow_redirects=False,
            **kwargs
        )

        if response.status_code == 401:
            raise APIError(
                "Session expired or login credentials are invalid."
            )

        if response.status_code == 403:
            raise APIError(
                "You are not authorized to perform this action."
            )

        # TEMPORARY DIAGNOSTIC:
        # Show the backend's actual validation error.
        if response.status_code not in (200, 201):
            try:
                detail = response.json()
            except ValueError:
                detail = response.text

            raise APIError(
                f"Backend returned HTTP {response.status_code}: {detail}"
            )

        data = response.json()

    except APIError:
        raise

    except requests.Timeout:
        raise APIError(
            "Backend request timed out."
        ) from None

    except requests.ConnectionError:
        raise APIError(
            "Could not connect to the backend. "
            "Check that FastAPI is running."
        ) from None

    except (ValueError, requests.exceptions.JSONDecodeError):
        raise APIError(
            "Backend returned an invalid response."
        ) from None

    except requests.RequestException:
        raise APIError(
            "Backend request failed."
        ) from None

    if not isinstance(data, dict):
        raise APIError(
            "Backend returned an invalid response."
        )

    return data


def login(email, password):
    data = _request(
        "POST",
        f"{API_BASE_URL}/auth/login",
        data={
            "username": email,
            "password": password
        }
    )

    token = data.get("access_token")

    if not isinstance(token, str) or not token:
        raise APIError(
            "Login response did not contain an access token."
        )

    return token


def get_me(token):
    return _request(
        "GET",
        f"{API_BASE_URL}/auth/me",
        token=token
    )


def get_scans(token):
    return _request(
        "GET",
        f"{API_BASE_URL}/scans/",
        token=token
    )


def get_report_for_scan(scan_id, token):
    return _request(
        "GET",
        f"{API_BASE_URL}/reports/scan/{scan_id}",
        token=token
    )


def post(url, payload, token=None):
    return _request(
        "POST",
        url,
        token=token,
        json=payload
    )


def scan(payload, token):
    return post(
        f"{API_BASE_URL}/scans/",
        payload,
        token
    )


def upload_file(filename, file_data, input_text, context, token):
    """Upload a supported document to the backend security scanner."""

    import mimetypes

    content_type, _ = mimetypes.guess_type(filename)

    files = {
        "file": (
            filename,
            file_data,
            content_type or "application/octet-stream",
        )
    }

    form_data = {
        "input_text": input_text
    }

    if context:
        form_data["context"] = context

    return _request(
        "POST",
        f"{API_BASE_URL}/scans/upload",
        token=token,
        files=files,
        data=form_data,
    )


def upload_pdf(filename, file_data, input_text, context, token):
    """Backward-compatible PDF upload wrapper."""

    return upload_file(
        filename,
        file_data,
        input_text,
        context,
        token,
    )


def _score(value):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not 0 <= value <= 100
    ):
        raise APIError(
            "Response has an invalid risk score."
        )

    return float(value)


def parse_module(d):
    if not isinstance(d.get("detected"), bool):
        raise APIError(
            "Response is missing 'detected'."
        )

    return {
        "status": "ok",
        "detected": d["detected"],
        "risk_score": _score(d.get("risk_score")),
        "category": str(
            d.get("category", d.get("module", "Not provided"))
        ),
        "explanation": str(
            d.get("reason", d.get("details", "Not provided"))
        )
    }


def parse_risk(d):
    if (
        d.get("risk_level") not in LEVELS
        or d.get("decision") not in DECISIONS
    ):
        raise APIError(
            "Policy response has an unknown level or decision."
        )

    reasons = d.get("reasons", [])
    contrib = d.get("contributions", {})

    if not isinstance(reasons, list) or not isinstance(contrib, dict):
        raise APIError(
            "Policy response is malformed."
        )

    redacted = d.get("redacted_text")

    return {
        "risk_score": _score(d.get("risk_score")),
        "risk_level": d["risk_level"],
        "decision": d["decision"],
        "reasons": [str(x) for x in reasons],
        "contributions": {
            str(k): float(v)
            for k, v in contrib.items()
            if isinstance(v, (int, float))
            and not isinstance(v, bool)
            and math.isfinite(v)
        },
        "redacted_text": (
            redacted if isinstance(redacted, str) else None
        )
    }
