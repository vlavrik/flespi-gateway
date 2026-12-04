Usage
=====

Create a device
---------------

:class:`~flespi_gateway.gateway.Device` takes the flespi device id and a
flespi token. Use it as a context manager, or call ``close()`` when done, so
its HTTP session is released.

.. code-block:: python

   from flespi_gateway import Device

   device = Device(
       device_number=123456,
       flespi_token="...",
       timeout=(5, 30),     # connect and read timeouts in seconds
       retries=5,           # retries on 429, 5xx and connection errors
       backoff_factor=0.5,  # exponential backoff between retries
   )

Read messages
-------------

.. code-block:: python

   for batch in device.iter_messages_since(from_ts=1700000000, count=1000):
       for message in batch:
           print(message["timestamp"])

``iter_messages_since`` pages through device storage between explicit
``from`` and ``to`` bounds, in chronological order. It raises if a page
fails instead of returning partial results.

Telemetry, logs and settings
----------------------------

.. code-block:: python

   telemetry = device.get_telemetry()
   connections = device.get_connections()
   logs = device.get_logs(reverse=True, count=20)  # last 24 hours by default
   packets = device.get_packets(from_ts=1700000000, to_ts=1700003600)
   settings = device.get_settings(names=["apn"])

Errors
------

A request that still fails after retries raises an exception. Methods never
return ``None``.

- :class:`~flespi_gateway.gateway.FlespiAPIError` for an error status, with
  ``status_code``, ``reason`` and ``path`` attributes.
- :class:`~flespi_gateway.gateway.FlespiConnectionError` when there is no
  response, such as a network failure or timeout.
- Both subclass :class:`~flespi_gateway.gateway.FlespiError`.

.. code-block:: python

   from flespi_gateway import FlespiAPIError

   try:
       device.get_telemetry()
   except FlespiAPIError as exc:
       if exc.status_code == 401:
           ...  # token invalid or expired
