"""The Gateway API (full-stack API for telematics devices) provides methods
to create and manage the flespi telematics hub that jointly provide the
end-to-end communication between the GPS trackers and your target application.
This module covers an API for a Device instance of flespi platform.

Devices is a virtual representations of the physical trackers on the flespi platform.
It allows organizing messages by device (ident), remote device configuration,
dedicated long-term storage, access to telemetry.

More information on `devices <https://flespi.com/flespi-devices>`_ can be
found on official webpage of a platform.

Every request uses one HTTP session with a timeout, and retries rate-limited
(429) and server-error (5xx) responses with exponential backoff. A request that
still fails raises :class:`FlespiError`; methods never return ``None`` for a
failed request.
"""

import json
import logging
import time

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = 'https://flespi.io'
DEFAULT_TIMEOUT = (10, 60)
DEFAULT_RETRIES = 3
DEFAULT_BACKOFF_FACTOR = 1.0
DEFAULT_LOG_WINDOW_SECONDS = 86400
RETRY_STATUSES = (429, 500, 502, 503, 504)


class FlespiError(Exception):
    """Base class for every error raised by flespi-gateway."""


class FlespiAPIError(FlespiError):
    """The flespi API answered with an error status (after any retries).

    Attributes
    ----------
    status_code : int
        HTTP status of the final response.
    reason : str
        Error details from the response body, if any.
    path : str
        API path that was requested.
    """

    def __init__(self, status_code, reason, path):
        self.status_code = status_code
        self.reason = reason
        self.path = path
        super().__init__(f'flespi API error {status_code} on {path}: {reason}')


class FlespiConnectionError(FlespiError):
    """The request never got an HTTP response: network failure or timeout (after any retries)."""


def _error_reason(response):
    try:
        body = response.json()
    except ValueError:
        return (response.text or '').strip()[:200] or 'no response body'
    if isinstance(body, dict) and body.get('errors'):
        return str(body['errors'])
    return str(body)[:200]


class Device:
    """Registered device represents an IoT or telematics tracking equipment
    capable of sending messages to the channel (an entry point to the telematics hub.
    The most important attributes of a device are device type and configuration.
    Device type corresponds to the device model. Remember, you must have at least
    one channel in the gateway that works over the same protocol as the given device type.
    If you have several channels working over the same protocol, you can connect the device to any of them.
    Device type defines the schema of the device configuration. Device configuration is a JSON object with fields.
    The full description of the devices API under following `link <https://flespi.io/docs/#/gw/devices>`_

    Parameters
    ----------
    device_number : int
        The unique identifier for the device within the Flespi platform.
    flespi_token : str
        A valid Flespi token for authentication with the Flespi API.
    timeout : float or tuple of float, optional
        Seconds to wait for the server, as ``(connect, read)`` or one number for
        both. Defaults to ``(10, 60)``.
    retries : int, optional
        How many times to retry a request after a connection error or a 429/5xx
        response. Defaults to 3. ``0`` disables retries.
    backoff_factor : float, optional
        Exponential backoff between retries (``backoff_factor * 2 ** (retry - 1)``
        seconds). A ``Retry-After`` header from the server takes precedence.
    session : requests.Session, optional
        Session to send requests with. One is created (with retries) if omitted.
    base_url : str, optional
        API root. Defaults to ``https://flespi.io``.

    Raises
    ------
    TypeError
        If `device_number` is not an integer.
    ValueError
        If `flespi_token` is not a 64-character string.

    Examples
    --------
    >>> with Device(device_number=123456, flespi_token=flespi_token) as device:
    ...     telemetry = device.get_telemetry()
    """

    def __init__(
        self,
        device_number,
        flespi_token,
        *,
        timeout=DEFAULT_TIMEOUT,
        retries=DEFAULT_RETRIES,
        backoff_factor=DEFAULT_BACKOFF_FACTOR,
        session=None,
        base_url=DEFAULT_BASE_URL,
    ):
        if not isinstance(device_number, int):
            raise TypeError("Device number must be an integer!")
        if not isinstance(flespi_token, str) or len(flespi_token) != 64:
            raise ValueError("Token must be a 64-character string!")

        self.device_number = device_number
        self.flespi_token = flespi_token
        self.timeout = timeout
        self.base_url = base_url.rstrip('/')
        self.headers = {
            'Accept': 'application/json',
            'Authorization': f'FlespiToken {self.flespi_token}',
        }
        self.session = session or self._build_session(retries, backoff_factor)

    @staticmethod
    def _build_session(retries, backoff_factor):
        retry = Retry(
            total=retries,
            connect=retries,
            read=retries,
            status=retries,
            backoff_factor=backoff_factor,
            status_forcelist=RETRY_STATUSES,
            allowed_methods=frozenset({'GET'}),
            respect_retry_after_header=True,
            raise_on_status=False,
        )
        session = requests.Session()
        adapter = HTTPAdapter(max_retries=retry)
        session.mount('https://', adapter)
        session.mount('http://', adapter)
        return session

    def close(self):
        """Close the underlying HTTP session."""
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _device_path(self, endpoint):
        return f'/gw/devices/{self.device_number}/{endpoint}'

    def _get(self, path, params=None):
        """GET an API path and return the decoded JSON body.

        Raises
        ------
        FlespiAPIError
            The final response had a non-200 status, or its body was not JSON.
        FlespiConnectionError
            No response was received (network error or timeout).
        """
        url = f'{self.base_url}{path}'
        logger.debug('GET %s params=%s', path, params)
        try:
            response = self.session.get(url, params=params, headers=self.headers, timeout=self.timeout)
        except requests.exceptions.RetryError as exc:
            raise FlespiAPIError(None, f'retries exhausted: {exc}', path) from exc
        except requests.exceptions.RequestException as exc:
            raise FlespiConnectionError(f'GET {path} failed: {exc}') from exc

        if response.status_code != 200:
            reason = _error_reason(response)
            logger.warning('flespi API error %s on %s: %s', response.status_code, path, reason)
            raise FlespiAPIError(response.status_code, reason, path)
        try:
            return response.json()
        except ValueError as exc:
            raise FlespiAPIError(response.status_code, 'response body is not JSON', path) from exc

    @staticmethod
    def _window(from_ts, to_ts, default_seconds, extra):
        to_ts = time.time() if to_ts is None else to_ts
        from_ts = to_ts - default_seconds if from_ts is None else from_ts
        return {**extra, 'from': from_ts, 'to': to_ts}

    # Manage
    def get_devices(self, all=False):
        """
        Retrieve this device, or every device available to the token.

        Parameters
        ----------
        all : bool, optional
            If True, return every device on the account. Defaults to False
            (only this device).

        Returns
        -------
        dict
            API response with a ``result`` list of devices.

        Raises
        ------
        FlespiError
            The request failed.
        """
        path = '/gw/devices/all' if all else f'/gw/devices/{self.device_number}'
        return self._get(path)

    # History and State
    def get_messages(self, data=None, params=None):
        """
        Retrieve messages currently accumulated in the device storage.

        All filtering options must be passed via the Flespi ``data`` query argument.
        Prefer the ``data`` parameter with keys such as ``from``, ``to``, ``count``,
        ``fields``, ``filter``, ``reverse``, and ``generalize``.

        Parameters
        ----------
        data : dict, optional
            Message query options sent as ``?data={...}`` to the Flespi API.
        params : dict, optional
            Legacy form with a pre-encoded ``data`` key, e.g.
            ``{'data': '{"from": 1, "to": 2}'}``.

        Returns
        -------
        dict
            API response with a ``result`` list of messages, sorted by timestamp
            for a single device.

        Raises
        ------
        FlespiError
            The request failed.

        Examples
        --------
        >>> data = {'from': 1609581600, 'to': 1609588800, 'count': 1000}
        >>> messages = device.get_messages(data=data)
        """
        if params is not None:
            query_params = params
        elif data is not None:
            query_params = {'data': json.dumps(data)}
        else:
            query_params = None
        return self._get(self._device_path('messages'), params=query_params)

    def iter_messages_since(self, from_ts, to_ts=None, count=1000, fields=None, **extra):
        """
        Yield batches of device messages in chronological order.

        Always passes explicit ``from`` and ``to`` bounds to the API for efficient
        retrieval on large device storages. A failed page raises instead of
        ending the iteration early, so callers never mistake a partial result
        for a complete one.

        Parameters
        ----------
        from_ts : float
            Start of the time window (unix UTC).
        to_ts : float, optional
            End of the time window (unix UTC). Defaults to current time.
        count : int, optional
            Maximum messages per API request.
        fields : str, optional
            Comma-separated field list passed to the API ``fields`` parameter.
        **extra
            Additional keys forwarded into the API ``data`` payload
            (e.g. ``filter``). They cannot override ``from``, ``to`` or ``count``.

        Yields
        ------
        list
            A batch of message dicts from the API ``result`` list.

        Raises
        ------
        FlespiError
            A page request failed.
        """
        if to_ts is None:
            to_ts = time.time()

        cursor = from_ts
        while cursor < to_ts:
            data = dict(extra)
            if fields is not None:
                data['fields'] = fields
            data.update({'from': cursor, 'to': to_ts, 'count': count})

            messages = self.get_messages(data=data).get('result') or []
            if not messages:
                break

            yield messages

            if len(messages) < count:
                break

            cursor = messages[-1]['timestamp'] + 1e-6

    def get_telemetry(self):
        """
        Retrieve the latest value of every telemetry field of the device.

        Telemetry fields hold the last known value of each message parameter
        received by the device, with the timestamp it was received.

        Returns
        -------
        dict
            API response, e.g. ``{'result': [{'id': ..., 'telemetry':
            {'battery.voltage': {'ts': 1610000000, 'value': 4.05}, ...}}]}``.

        Raises
        ------
        FlespiError
            The request failed.

        See Also
        --------
        get_messages : The historical messages that telemetry is built from.
        """
        return self._get(self._device_path('telemetry/all'))

    # Connections
    def get_connections(self):
        """
        Retrieve the currently open TCP connections of the device.

        Returns
        -------
        dict
            API response with a ``result`` list of connections (empty when the
            device is not connected).

        Raises
        ------
        FlespiError
            The request failed.
        """
        return self._get(self._device_path('connections/all'))

    # Utils
    def get_logs(self, from_ts=None, to_ts=None, params=None, **extra):
        """
        Fetch device logs (connections, disconnections, errors) for a time window.

        Parameters
        ----------
        from_ts : float, optional
            Start of the window (unix UTC). Defaults to 24 hours before ``to_ts``.
        to_ts : float, optional
            End of the window (unix UTC). Defaults to now.
        params : dict, optional
            Legacy form with a pre-encoded ``data`` key; overrides the other arguments.
        **extra
            Additional keys for the API ``data`` payload, e.g. ``count``,
            ``reverse``, ``filter``.

        Returns
        -------
        dict
            API response with a ``result`` list of log records sorted by timestamp.

        Raises
        ------
        FlespiError
            The request failed.

        Examples
        --------
        >>> device.get_logs(reverse=True, count=10)  # last 10 records of the past day
        """
        if params is None:
            params = {'data': json.dumps(self._window(from_ts, to_ts, DEFAULT_LOG_WINDOW_SECONDS, extra))}
        return self._get(self._device_path('logs'), params=params)

    def get_packets(self, from_ts=None, to_ts=None, params=None, **extra):
        """
        Fetch the raw packets received from the device for a time window.

        Parameters
        ----------
        from_ts : float, optional
            Start of the window (unix UTC). Defaults to 24 hours before ``to_ts``.
        to_ts : float, optional
            End of the window (unix UTC). Defaults to now.
        params : dict, optional
            Legacy form with a pre-encoded ``data`` key; overrides the other arguments.
        **extra
            Additional keys for the API ``data`` payload, e.g. ``count``, ``reverse``.

        Returns
        -------
        dict
            API response with a ``result`` list of packets sorted by timestamp.

        Raises
        ------
        FlespiError
            The request failed.
        """
        if params is None:
            params = {'data': json.dumps(self._window(from_ts, to_ts, DEFAULT_LOG_WINDOW_SECONDS, extra))}
        return self._get(self._device_path('packets'), params=params)

    # Remote control: settings
    def get_settings(self, names=None):
        """
        Get device settings with their schemes and current values.

        Parameters
        ----------
        names : list of str, optional
            Exact setting names to return. Defaults to all settings.

        Returns
        -------
        dict
            API response with a ``result`` list of settings.

        Raises
        ------
        FlespiError
            The request failed.

        Examples
        --------
        >>> device.get_settings()
        >>> device.get_settings(names=['obd.mileage'])
        """
        selector = 'all' if not names else ','.join(names)
        return self._get(self._device_path(f'settings/{selector}'))
