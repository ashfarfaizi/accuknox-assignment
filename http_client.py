"""Shared HTTP helper: timeouts, retries and clear errors for JSON APIs."""
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

TIMEOUT = (5, 20)  # seconds: connect, read


class APIError(RuntimeError):
    """The API could not be reached or did not return usable JSON."""


def get_json(url, params=None):
    retry = Retry(total=3, backoff_factor=0.5, allowed_methods=["GET"],
                  status_forcelist=[429, 500, 502, 503, 504])
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=retry))
        session.mount("http://", HTTPAdapter(max_retries=retry))
        session.headers["User-Agent"] = "accuknox-assignment/1.0"
        try:
            response = session.get(url, params=params, timeout=TIMEOUT)
            response.raise_for_status()
            return response.json()
        except (requests.RequestException, ValueError) as exc:
            raise APIError(f"Request to {url} failed: {exc}") from exc
