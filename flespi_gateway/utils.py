"""Helpers to convert between flespi Unix timestamps and local date-time strings."""

from datetime import datetime
from zoneinfo import ZoneInfo


def convert_unix_ts(timestamp, timezone="Europe/Berlin"):
    """Convert a flespi Unix timestamp to a local date-time string.

    Parameters
    ----------
    timestamp : int or float
        Unix timestamp (UTC), as flespi returns it, e.g. a message's
        ``timestamp``.
    timezone : str, optional
        IANA time zone to show the time in. Defaults to ``Europe/Berlin``.

    Returns
    -------
    str
        Local time in the format ``%Y-%m-%d %H:%M:%S``.

    Examples
    --------
    >>> convert_unix_ts(1609578000)
    '2021-01-02 10:00:00'
    >>> convert_unix_ts(1609578000, timezone='UTC')
    '2021-01-02 09:00:00'
    """
    date = datetime.fromtimestamp(timestamp, ZoneInfo(timezone))
    return date.strftime('%Y-%m-%d %H:%M:%S')


def convert_human_ts(timestamp, timezone="Europe/Berlin"):
    """Convert a local date-time string to a Unix timestamp for flespi requests.

    Parameters
    ----------
    timestamp : str
        Local time in the format ``%Y-%m-%d %H:%M:%S``, e.g.
        ``'2021-01-02 10:00:00'``.
    timezone : str, optional
        IANA time zone of `timestamp`. Defaults to ``Europe/Berlin``.

    Returns
    -------
    int
        Unix timestamp (UTC).

    Raises
    ------
    ValueError
        If `timestamp` does not match the format.

    Examples
    --------
    >>> convert_human_ts('2021-01-02 10:00:00')
    1609578000
    """
    date_time_obj = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S').replace(tzinfo=ZoneInfo(timezone))
    return int(date_time_obj.timestamp())
