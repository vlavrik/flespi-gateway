flespi-gateway
==============

Release v\ |release|. (:ref:`Installation <install>`)

**flespi-gateway** is a Python wrapper for the device endpoints of the
`flespi <https://flespi.com>`_ gateway REST API.

.. code-block:: python

   from flespi_gateway import Device

   with Device(device_number=123456, flespi_token="...") as device:
       telemetry = device.get_telemetry()

Features
--------

- Device messages, telemetry, connections, logs, packets and settings.
- ``iter_messages_since`` pages through device storage in chronological order.
- One reused HTTP session, a timeout on every request, and retries with
  exponential backoff on rate limits (429) and server errors (5xx).
- Clear exceptions instead of ``None`` when a request fails.

flespi-gateway supports Python 3.9+.

.. toctree::
   :maxdepth: 2
   :caption: Contents

   install
   usage
   api

Links
-----

- Source code: https://github.com/vlavrik/flespi-gateway
- Issue tracker: https://github.com/vlavrik/flespi-gateway/issues
- PyPI: https://pypi.org/project/flespi-gateway/
- Changelog: https://github.com/vlavrik/flespi-gateway#changelog
