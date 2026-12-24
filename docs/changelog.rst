**********
Change Log
**********

.. towncrier-draft-entries::

   Unreleased

.. towncrier release notes start

0.4.0_
------

**This release supports SQLAlchemy 1.4 and 2.0. The next release will require
SQLAlchemy 2.0 or later**

Changed
~~~~~~~

- Python 3.6 or later is required.

0.3.3_
------

**This release supports SQLAlchemy 1.3 and 1.4. The next release will require
SQLAlchemy 1.4 or later**

Fixed
~~~~~

- ACLs for functions without any arguments (i.e. ``arg_types=()``) could not be
  queried using ``get_function_acl``.

0.3.2_ - 2020-05-21
-------------------

Fixed
~~~~~

- Type annotations for ``parse_acl`` and ``parse_acl_item``.

0.3.1_ - 2018-01-17
-------------------

Fixed
~~~~~

- ``pg_grant`` can be installed with setuptools v38.0+, which requires
  ``install_requires`` in ``setup.py`` to be ordered.

0.3.0_ - 2017-10-31
-------------------

Added
~~~~~

- ``parse_acl`` function to call ``parse_acl_item`` on each item in a list.
- Documentation on ``parse_acl_item`` about ensuring ``subname`` is a valid
  identifier if it is to be executed.
- ``get_all_column_acls`` and ``get_column_acls`` to get column ACLs.

Changed
~~~~~~~

- Renamed singular functions like ``get_table_acls`` to ``get_table_acl``.
- ``get_all_table_acls`` and ``get_table_acl`` also return views, materialized
  views, partitioned tables (PostgreSQL 10+), and foreign tables.
- ``grant`` and ``revoke`` will quote the subname in privileges by default, to
  ensure it is a valid identifier. Use ``quote_subname=False`` to disable.
- ``Privileges.as_revoke_statements`` will revoke the privileges with grant
  options fully.
- ``get_all_function_acls`` and ``get_function_acl`` now return canonical type
  names, e.g. 'integer' instead of 'int4'. The ``arg_types`` parameter on
  ``get_function_acl`` also canonicalizes user input.

0.2.0.post0_ - 2017-10-24
-------------------------

Minor packaging changes.

0.2.0_ - 2017-10-24
-------------------

First release.

.. _0.4.0: https://github.com/RazerM/pg_grant/compare/v0.3.3...v0.4.0
.. _0.3.3: https://github.com/RazerM/pg_grant/compare/v0.3.2...v0.3.3
.. _0.3.2: https://github.com/RazerM/pg_grant/compare/v0.3.1...v0.3.2
.. _0.3.1: https://github.com/RazerM/pg_grant/compare/v0.3.0...v0.3.1
.. _0.3.0: https://github.com/RazerM/pg_grant/compare/v0.2.0...v0.3.0
.. _0.2.0.post0: https://github.com/RazerM/pg_grant/compare/v0.2.0...v0.2.0.post0
.. _0.2.0: https://github.com/RazerM/pg_grant/compare/38e53889bf9923b63d79805dc050dcd26a40d518...v0.2.0
