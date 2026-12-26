from enum import Enum
from typing import TYPE_CHECKING, Any, NoReturn, overload

from attrs import Factory, converters, define, field

try:
    from ._typing_sqlalchemy import (
        AnyTarget,
        ArgTypesInput,
        ExecutableType,
        SequenceType,
        TableTarget,
    )
except ImportError:
    HAVE_SQLALCHEMY = False
else:
    HAVE_SQLALCHEMY = True

from typing import Literal


class PgObjectType(Enum):
    """PostgreSQL object type."""

    TABLE = "TABLE"
    SEQUENCE = "SEQUENCE"
    FUNCTION = "FUNCTION"
    PROCEDURE = "PROCEDURE"
    LANGUAGE = "LANGUAGE"
    SCHEMA = "SCHEMA"
    DATABASE = "DATABASE"
    TABLESPACE = "TABLESPACE"
    TYPE = "TYPE"
    DOMAIN = "DOMAIN"
    FOREIGN_DATA_WRAPPER = "FOREIGN DATA WRAPPER"
    FOREIGN_SERVER = "FOREIGN SERVER"
    FOREIGN_TABLE = "FOREIGN TABLE"
    LARGE_OBJECT = "LARGE OBJECT"
    PARAMETER = "PARAMETER"


@define
class Privileges:
    """Stores information from a parsed privilege string.

    .. seealso:: :func:`~.parse.parse_acl_item`
    """

    #: Name of the role that has the privileges, or ``'public'`` for all roles.
    grantee: str
    grantor: str
    privs: list[str] = Factory(list)
    privswgo: list[str] = Factory(list)

    if TYPE_CHECKING or HAVE_SQLALCHEMY:

        @overload
        def as_grant_statements(
            self,
            type: Literal[
                PgObjectType.TABLE,
                PgObjectType.SEQUENCE,
                PgObjectType.LANGUAGE,
                PgObjectType.SCHEMA,
                PgObjectType.DATABASE,
                PgObjectType.TABLESPACE,
                PgObjectType.TYPE,
                PgObjectType.DOMAIN,
                PgObjectType.FOREIGN_DATA_WRAPPER,
                PgObjectType.FOREIGN_SERVER,
                PgObjectType.FOREIGN_TABLE,
                PgObjectType.PARAMETER,
            ],
            target: str,
            *,
            grant_option: bool = ...,
            schema: str | None = ...,
            arg_types: None = ...,
            quote_subname: bool = ...,
        ) -> list[ExecutableType]: ...

        @overload
        def as_grant_statements(
            self,
            type: Literal[PgObjectType.TABLE, PgObjectType.FOREIGN_TABLE],
            target: TableTarget,
            *,
            grant_option: bool = ...,
            schema: None = ...,
            arg_types: None = ...,
            quote_subname: bool = ...,
        ) -> list[ExecutableType]: ...

        @overload
        def as_grant_statements(
            self,
            type: Literal[PgObjectType.SEQUENCE],
            target: SequenceType,
            *,
            grant_option: bool = ...,
            schema: None = ...,
            arg_types: None = ...,
            quote_subname: bool = ...,
        ) -> list[ExecutableType]: ...

        @overload
        def as_grant_statements(
            self,
            type: Literal[PgObjectType.LARGE_OBJECT],
            target: int,
            *,
            grant_option: bool = ...,
            schema: None = ...,
            arg_types: None = ...,
            quote_subname: bool = ...,
        ) -> list[ExecutableType]: ...

        @overload
        def as_grant_statements(
            self,
            type: Literal[PgObjectType.FUNCTION, PgObjectType.PROCEDURE],
            target: str,
            *,
            grant_option: bool = ...,
            schema: str | None = ...,
            arg_types: ArgTypesInput,
            quote_subname: bool = ...,
        ) -> list[ExecutableType]: ...

        def as_grant_statements(
            self,
            type: PgObjectType,
            target: AnyTarget,
            *,
            grant_option: bool = False,
            schema: str | None = None,
            arg_types: ArgTypesInput | None = None,
            quote_subname: bool = True,
        ) -> list[ExecutableType]:
            """Return array of :func:`~.sql.grant` statements that can be executed
            to grant these privileges. Refer to the function documentation for the
            meaning of `target` and additional keyword arguments.

            .. note:: This requires installing with the ``sqlalchemy`` extra.
            """
            from .sql import _Grant as grant

            statements: list[ExecutableType] = []

            if self.privs:
                statements.append(
                    grant(
                        self.privs,
                        type,
                        target,
                        self.grantee,
                        grant_option=grant_option,
                        schema=schema,
                        arg_types=arg_types,
                        quote_subname=quote_subname,
                    )
                )

            if self.privswgo:
                statements.append(
                    grant(
                        self.privswgo,
                        type,
                        target,
                        self.grantee,
                        grant_option=True,
                        schema=schema,
                        arg_types=arg_types,
                        quote_subname=quote_subname,
                    )
                )

            return statements

        @overload
        def as_revoke_statements(
            self,
            type: Literal[
                PgObjectType.TABLE,
                PgObjectType.SEQUENCE,
                PgObjectType.LANGUAGE,
                PgObjectType.SCHEMA,
                PgObjectType.DATABASE,
                PgObjectType.TABLESPACE,
                PgObjectType.TYPE,
                PgObjectType.DOMAIN,
                PgObjectType.FOREIGN_DATA_WRAPPER,
                PgObjectType.FOREIGN_SERVER,
                PgObjectType.FOREIGN_TABLE,
                PgObjectType.PARAMETER,
            ],
            target: str,
            *,
            grant_option: bool = ...,
            schema: str | None = ...,
            arg_types: None = ...,
            quote_subname: bool = ...,
        ) -> list[ExecutableType]: ...

        @overload
        def as_revoke_statements(
            self,
            type: Literal[PgObjectType.TABLE, PgObjectType.FOREIGN_TABLE],
            target: TableTarget,
            *,
            grant_option: bool = ...,
            schema: None = ...,
            arg_types: None = ...,
            quote_subname: bool = ...,
        ) -> list[ExecutableType]: ...

        @overload
        def as_revoke_statements(
            self,
            type: Literal[PgObjectType.SEQUENCE],
            target: SequenceType,
            *,
            grant_option: bool = ...,
            schema: None = ...,
            arg_types: None = ...,
            quote_subname: bool = ...,
        ) -> list[ExecutableType]: ...

        @overload
        def as_revoke_statements(
            self,
            type: Literal[PgObjectType.LARGE_OBJECT],
            target: int,
            *,
            grant_option: bool = ...,
            schema: None = ...,
            arg_types: None = ...,
            quote_subname: bool = ...,
        ) -> list[ExecutableType]: ...

        @overload
        def as_revoke_statements(
            self,
            type: Literal[PgObjectType.FUNCTION, PgObjectType.PROCEDURE],
            target: str,
            *,
            grant_option: bool = ...,
            schema: str | None = ...,
            arg_types: ArgTypesInput,
            quote_subname: bool = ...,
        ) -> list[ExecutableType]: ...

        def as_revoke_statements(
            self,
            type: PgObjectType,
            target: AnyTarget,
            *,
            grant_option: bool = False,
            schema: str | None = None,
            arg_types: ArgTypesInput | None = None,
            quote_subname: bool = True,
        ) -> list[ExecutableType]:
            """Return array of :func:`~.sql.revoke` statements that can be executed
            to revoke these privileges. Refer to the function documentation for the
            meaning of `target` and additional keyword arguments.

            .. note::

                The statement for the `privswgo` privileges will revoke them
                fully, not only their grant options, unless `grant_option` is
                ``True``.

            .. note:: This requires installing with the ``sqlalchemy`` extra.
            """
            from .sql import _Revoke as revoke

            statements: list[ExecutableType] = []

            if self.privs:
                statements.append(
                    revoke(
                        self.privs,
                        type,
                        target,
                        self.grantee,
                        grant_option=grant_option,
                        schema=schema,
                        arg_types=arg_types,
                        quote_subname=quote_subname,
                    )
                )

            if self.privswgo:
                statements.append(
                    revoke(
                        self.privswgo,
                        type,
                        target,
                        self.grantee,
                        grant_option=grant_option,
                        schema=schema,
                        arg_types=arg_types,
                        quote_subname=quote_subname,
                    )
                )

            return statements

    else:

        def as_grant_statements(
            self,
            type: Any,
            target: Any,
            *,
            grant_option: bool = False,
            schema: str | None = None,
            arg_types: Any | None = None,
            quote_subname: bool = True,
        ) -> NoReturn:
            raise RuntimeError("Missing sqlalchemy extra")

        def as_revoke_statements(
            self,
            type: Any,
            target: Any,
            *,
            grant_option: bool = False,
            schema: str | None = None,
            arg_types: Any | None = None,
            quote_subname: bool = True,
        ) -> NoReturn:
            raise RuntimeError("Missing sqlalchemy extra")


@define(kw_only=True)
class RelationInfo:
    """Holds object information and privileges as queried using the
    :mod:`.query` submodule."""

    #: Row identifier.
    oid: int

    #: Name of the table, sequence, etc.
    name: str

    #: Owner of the relation.
    owner: str

    #: Access control list.
    acl: tuple[str, ...] | None = field(converter=converters.optional(tuple))


@define(kw_only=True)
class SchemaRelationInfo(RelationInfo):
    """Holds object information and privileges as queried using the
    :mod:`.query` submodule."""

    #: The name of the schema that contains this relation.
    schema: str


@define(kw_only=True)
class FunctionInfo(SchemaRelationInfo):
    """Holds object information and privileges as queried using the
    :mod:`.query` submodule."""

    #: Data types of the arguments, except for ``OUT`` arguments, written as they
    #: would be in SQL. Types that aren't in the search path of the connection
    #: include their schema.
    #:
    #: These can be passed to :func:`~.sql.grant` and :func:`~.sql.revoke`, which
    #: don't quote them again because they are
    #: :class:`~sqlalchemy.sql.expression.quoted_name` objects. Converting them to
    #: plain strings, e.g. by storing them as JSON, loses that information.
    arg_types: tuple[str, ...] = field(converter=tuple)


@define(kw_only=True)
class ColumnInfo:
    """Holds object information and privileges as queried using the
    :mod:`.query` submodule."""

    #: Table identifier.
    table_oid: int

    #: The name of the schema that contains the table.
    schema: str

    #: Name of the table.
    table: str

    #: Name of the column.
    column: str

    #: Owner of the table.
    owner: str

    #: Column access control list.
    acl: tuple[str, ...] | None = field(converter=converters.optional(tuple))


@define(kw_only=True)
class ParameterInfo:
    """Holds object information and privileges as queried using the
    :mod:`.query` submodule."""

    #: Row identifier.
    oid: int

    #: Name of the table, sequence, etc.
    name: str

    #: Access control list.
    acl: tuple[str, ...] | None = field(converter=converters.optional(tuple))


@define(kw_only=True)
class LargeObjectInfo:
    """Holds object information and privileges as queried using the
    :mod:`.query` submodule."""

    #: Large object identifier.
    oid: int

    #: Owner of the large object.
    owner: str

    #: Access control list.
    acl: tuple[str, ...] | None = field(converter=converters.optional(tuple))
