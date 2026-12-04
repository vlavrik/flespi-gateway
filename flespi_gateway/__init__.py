"""Python wrapper of the flespi gateway REST API."""

from flespi_gateway.gateway import Device, FlespiAPIError, FlespiConnectionError, FlespiError

__version__ = '0.1.1'

__all__ = ['Device', 'FlespiAPIError', 'FlespiConnectionError', 'FlespiError', '__version__']
