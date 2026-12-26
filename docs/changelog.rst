**********
Change Log
**********

.. towncrier-draft-entries::

   Unreleased

.. towncrier release notes start

`0.5.0 <https://github.com/RazerM/pg_grant/releases/tag/v0.5.0>`_ - 2026-12-26
------------------------------------------------------------------------------

Added
~~~~~

- Type annotations for the whole package, including a ``py.typed`` file so that type checkers use them. (`#12 <https://github.com/RazerM/pg_grant/issues/12>`_)
- :func:`~pg_grant.query.get_all_parameter_acls` and :func:`~pg_grant.query.get_parameter_acl` to get parameter ACLs. (`#14 <https://github.com/RazerM/pg_grant/issues/14>`_)
- ``PgObjectType.PARAMETER`` to parse, grant and revoke privileges on configuration parameters. (`#14 <https://github.com/RazerM/pg_grant/issues/14>`_)
- ``PgObjectType.DOMAIN`` to parse, grant and revoke privileges on domains. (`#14 <https://github.com/RazerM/pg_grant/issues/14>`_)
- The ``MAINTAIN`` privilege, added in PostgreSQL 17. (`#16 <https://github.com/RazerM/pg_grant/issues/16>`_)
- :func:`~pg_grant.query.get_all_procedure_acls` and :func:`~pg_grant.query.get_procedure_acl` to get procedure ACLs. (`#21 <https://github.com/RazerM/pg_grant/issues/21>`_)
- ``PgObjectType.PROCEDURE`` to parse, grant and revoke privileges on procedures. (`#21 <https://github.com/RazerM/pg_grant/issues/21>`_)


Changed
~~~~~~~

- Query functions now return ``acl`` and ``arg_types`` as tuples instead of lists. (`#12 <https://github.com/RazerM/pg_grant/issues/12>`_)
- The ``type_`` parameter for :meth:`~pg_grant.types.Privileges.as_grant_statements` and :meth:`~pg_grant.types.Privileges.as_revoke_statements` was renamed to ``type``. (`#12 <https://github.com/RazerM/pg_grant/issues/12>`_)
- Installing ``pg-grant[sqlalchemy]`` no longer installs psycopg2.
  Make sure you depend on a driver, for example with ``sqlalchemy[postgresql]``. (`#12 <https://github.com/RazerM/pg_grant/issues/12>`_)
- SQLAlchemy 2.0 or later is required. SQLAlchemy 1.4 is no longer supported. (`#12 <https://github.com/RazerM/pg_grant/issues/12>`_)
- The ``grant_option``, ``schema``, ``arg_types`` and ``quote_subname`` arguments for :func:`~pg_grant.sql.grant` and :func:`~pg_grant.sql.revoke` are now keyword-only. (`#12 <https://github.com/RazerM/pg_grant/issues/12>`_)
- The arguments for :class:`~pg_grant.types.RelationInfo`, :class:`~pg_grant.types.SchemaRelationInfo`, :class:`~pg_grant.types.FunctionInfo` and :class:`~pg_grant.types.ColumnInfo` are now keyword-only. (`#14 <https://github.com/RazerM/pg_grant/issues/14>`_)
- Python 3.11 or later is required. (`#16 <https://github.com/RazerM/pg_grant/issues/16>`_)
- :func:`~pg_grant.parse.parse_acl` and :func:`~pg_grant.parse.parse_acl_item` only reduce table privileges to ``ALL`` if they include ``MAINTAIN``.
  For PostgreSQL 16 and earlier, they return each privilege instead. (`#16 <https://github.com/RazerM/pg_grant/issues/16>`_)
- :func:`~pg_grant.query.get_function_acl` now raises :exc:`~pg_grant.exc.NoSuchObjectError` if an argument type doesn't exist.
  If the name of the type isn't valid in SQL, it causes a database error instead. (`#21 <https://github.com/RazerM/pg_grant/issues/21>`_)
- Function queries now return ``arg_types`` as they are written in SQL, such as ``"any"`` instead of ``any``.
  :func:`~pg_grant.query.get_function_acl` expects the same, so a name that needs quotes in SQL must include them, except for ``any``. (`#21 <https://github.com/RazerM/pg_grant/issues/21>`_)
- :func:`~pg_grant.query.get_all_function_acls` and :func:`~pg_grant.query.get_function_acl` no longer return procedures.
  Use :func:`~pg_grant.query.get_all_procedure_acls` and :func:`~pg_grant.query.get_procedure_acl` instead. (`#21 <https://github.com/RazerM/pg_grant/issues/21>`_)
- Privileges that all roles have now have ``"public"`` as their ``grantee`` instead of ``"PUBLIC"``, which PostgreSQL allows as the name of a role.
  Pass ``"public"`` to :func:`~pg_grant.sql.grant` and :func:`~pg_grant.sql.revoke` for all roles too. (`#22 <https://github.com/RazerM/pg_grant/issues/22>`_)


Removed
~~~~~~~

- ``__version__``, ``__description__``, ``__license__``, ``__author__`` and ``__email__`` from ``pg_grant``.
  Use :mod:`importlib.metadata` instead. (`#10 <https://github.com/RazerM/pg_grant/issues/10>`_)


Fixed
~~~~~

- :func:`~pg_grant.query.get_all_function_acls` no longer fails if a function has an argument type that has a mixed-case name or isn't in the search path. (`#21 <https://github.com/RazerM/pg_grant/issues/21>`_)
- :func:`~pg_grant.query.get_all_function_acls` and :func:`~pg_grant.query.get_function_acl` now work in read-only transactions, and for roles that can't create temporary objects. (`#21 <https://github.com/RazerM/pg_grant/issues/21>`_)
- Statements built with the ``arg_types`` that function queries return now work for every type, such as ``double precision`` and ``integer[]``. (`#21 <https://github.com/RazerM/pg_grant/issues/21>`_)
- Function queries now return ``arg_types`` in the order the function declares them.
  Granting or revoking privileges with the previous order could affect a different function. (`#21 <https://github.com/RazerM/pg_grant/issues/21>`_)
- Privileges for a role named ``Public`` or ``PUBLIC`` are no longer granted to or revoked from all roles. (`#22 <https://github.com/RazerM/pg_grant/issues/22>`_)
- :meth:`~pg_grant.types.Privileges.as_grant_statements` no longer fails with ``grant_option=True`` if some of the privileges already have the grant option. (`#23 <https://github.com/RazerM/pg_grant/issues/23>`_)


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
