.. _install:

Installation
============

Install flespi-gateway from PyPI::

    $ python3 -m pip install flespi-gateway

Or with uv::

    $ uv add flespi-gateway

From source
-----------

The source code is on `GitHub <https://github.com/vlavrik/flespi-gateway>`_::

    $ git clone https://github.com/vlavrik/flespi-gateway.git
    $ cd flespi-gateway
    $ python3 -m pip install -e ".[dev]"
    $ python3 -m pytest tests/test_http.py tests/test_messages.py

``tests/test_gateway.py`` runs against the live flespi API and needs the
``FLESPI_TOKEN`` and ``DEVICE`` environment variables.

Build the documentation
-----------------------

The documentation is built with Sphinx::

    $ python3 -m pip install -e . -r docs/requirements.txt
    $ sphinx-build -W -b html docs/source docs/build/html

Read the Docs rebuilds it from ``main`` on every push, using
``.readthedocs.yml``.
