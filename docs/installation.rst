************
Installation
************

The recommended installation method is using ``pip``.

pip
===

.. code:: bash

   $ pip install pg_grant

To install with :mod:`sqlalchemy` support, install the sqlalchemy extra and a
PostgreSQL driver. ``sqlalchemy[postgresql]`` installs SQLAlchemy's default
driver:

.. code:: bash

   $ pip install pg_grant[sqlalchemy] sqlalchemy[postgresql]
