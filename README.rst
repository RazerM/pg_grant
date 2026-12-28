pg_grant
-------------

|PyPI| |Documentation| |Test coverage| |PostgreSQL versions| |MIT License|

``pg_grant`` is a Python module for parsing, querying, and updating PostgreSQL
privileges.

Installation
~~~~~~~~~~~~

.. code:: bash

    $ pip install pg_grant[sqlalchemy] sqlalchemy[postgresql]

``sqlalchemy[postgresql]`` installs SQLAlchemy's default PostgreSQL driver.
Without the SQLAlchemy extra, ``pg_grant`` can only parse access privileges.

Example
~~~~~~~

.. code:: pycon

    >>> from pg_grant import parse_acl_item
    >>> parse_acl_item("bob=arw*/alice")
    Privileges(grantee='bob', grantor='alice', privs=['SELECT', 'INSERT'], privswgo=['UPDATE'])

    >>> from sqlalchemy import create_engine
    >>> from pg_grant.query import get_table_acl
    >>> engine = create_engine("postgresql://...")
    >>> with engine.connect() as conn:
    ...     get_table_acl(conn, "table2")
    ...
    SchemaRelationInfo(oid=138067, name='table2', owner='alice', acl=('alice=arwdDxtm/alice', 'bob=arwdDxtm/alice'), schema='public')

    >>> from pg_grant import PgObjectType
    >>> from pg_grant.sql import revoke
    >>> stmt = revoke(["SELECT"], PgObjectType.TABLE, "table2", "bob")
    >>> str(stmt)
    'REVOKE SELECT ON TABLE table2 FROM bob'
    >>> with engine.begin() as conn:
    ...     conn.execute(stmt)
    ...

Authors
~~~~~~~
- Frazer McLean <frazer@frazermclean.co.uk>

Documentation
~~~~~~~~~~~~~

For in-depth information, `visit the
documentation <https://pg-grant.readthedocs.org/en/latest/>`__!

Development
~~~~~~~~~~~

pg_grant uses `semantic versioning <http://semver.org>`__

.. |PyPI| image:: https://img.shields.io/pypi/v/pg_grant.svg
    :target: https://pypi.org/project/pg_grant/
.. |Documentation| image:: https://img.shields.io/badge/docs-read%20now-blue.svg
    :target: https://pg-grant.readthedocs.io/en/stable/
.. |Test coverage| image:: https://codecov.io/gh/RazerM/pg_grant/graph/badge.svg
    :target: https://codecov.io/gh/RazerM/pg_grant
.. |PostgreSQL versions| image:: https://img.shields.io/badge/PostgreSQL-15--19-blue.svg
    :target: https://www.postgresql.org/
.. |MIT License| image:: https://img.shields.io/pypi/l/pg_grant.svg
    :target: https://raw.githubusercontent.com/RazerM/pg_grant/main/LICENSE
