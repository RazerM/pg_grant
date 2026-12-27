import typing as t
from collections.abc import Mapping, Sequence
from enum import Enum
from typing import Any, TypeAlias, TypeVar

from sqlalchemy import (
    ARRAY,
    Connection,
    Select,
    Text,
    cast,
    column,
    func,
    null,
    select,
    table,
)
from sqlalchemy.dialects.postgresql import aggregate_order_by
from sqlalchemy.orm import Session
from sqlalchemy.sql import quoted_name

from ._typing_sqlalchemy import ArgTypesInput
from .exc import NoSuchObjectError
from .types import (
    ColumnInfo,
    FunctionInfo,
    LargeObjectInfo,
    ParameterInfo,
    RelationInfo,
    SchemaRelationInfo,
)

__all__ = (
    "get_all_column_acls",
    "get_all_database_acls",
    "get_all_foreign_data_wrapper_acls",
    "get_all_foreign_server_acls",
    "get_all_function_acls",
    "get_all_language_acls",
    "get_all_large_object_acls",
    "get_all_parameter_acls",
    "get_all_procedure_acls",
    "get_all_schema_acls",
    "get_all_sequence_acls",
    "get_all_table_acls",
    "get_all_tablespace_acls",
    "get_all_type_acls",
    "get_column_acls",
    "get_database_acl",
    "get_foreign_data_wrapper_acl",
    "get_foreign_server_acl",
    "get_function_acl",
    "get_language_acl",
    "get_large_object_acl",
    "get_parameter_acl",
    "get_procedure_acl",
    "get_schema_acl",
    "get_sequence_acl",
    "get_table_acl",
    "get_tablespace_acl",
    "get_type_acl",
)

pg_table_is_visible = func.pg_catalog.pg_table_is_visible
pg_function_is_visible = func.pg_catalog.pg_function_is_visible
pg_type_is_visible = func.pg_catalog.pg_type_is_visible
array_agg = func.pg_catalog.array_agg
unnest = func.pg_catalog.unnest
coalesce = func.coalesce
format_type = func.pg_catalog.format_type
to_regtype = func.pg_catalog.to_regtype

TP = TypeVar("TP", bound=tuple[Any, ...])
Connectable: TypeAlias = Connection | Session


class _PgRelKind(Enum):
    TABLE = "r"
    INDEX = "i"
    SEQUENCE = "S"
    VIEW = "v"
    MATERIALIZED_VIEW = "m"
    COMPOSITE_TYPE = "c"
    TOAST_TABLE = "t"
    FOREIGN_TABLE = "f"
    PARTITIONED_TABLE = "p"  # PostgresSQL 10+


class _PgProcKind(Enum):
    FUNCTION = "f"
    PROCEDURE = "p"
    AGGREGATE = "a"
    WINDOW = "w"


pg_class = table(
    "pg_class",
    column("oid"),
    column("relname"),
    column("relacl"),
    column("relnamespace"),
    column("relkind"),
    column("relowner"),
    schema="pg_catalog",
)

pg_namespace = table(
    "pg_namespace",
    column("oid"),
    column("nspname"),
    column("nspowner"),
    column("nspacl"),
    schema="pg_catalog",
)

pg_roles = table(
    "pg_roles",
    column("oid"),
    column("rolname"),
    schema="pg_catalog",
)

pg_proc = table(
    "pg_proc",
    column("oid"),
    column("proname"),
    column("proargtypes"),
    column("pronamespace"),
    column("proacl"),
    column("proowner"),
    column("prokind"),
    schema="pg_catalog",
)

pg_type = table(
    "pg_type",
    column("oid"),
    column("typname"),
    column("typnamespace"),
    column("typowner"),
    column("typacl"),
    schema="pg_catalog",
)

pg_parameter_acl = table(
    "pg_parameter_acl",
    column("oid"),
    column("parname"),
    column("paracl"),
    schema="pg_catalog",
)

pg_language = table(
    "pg_language",
    column("oid"),
    column("lanname"),
    column("lanowner"),
    column("lanacl"),
    schema="pg_catalog",
)

pg_database = table(
    "pg_database",
    column("oid"),
    column("datname"),
    column("datdba"),
    column("datacl"),
    schema="pg_catalog",
)

pg_tablespace = table(
    "pg_tablespace",
    column("oid"),
    column("spcname"),
    column("spcowner"),
    column("spcacl"),
    schema="pg_catalog",
)

pg_foreign_data_wrapper = table(
    "pg_foreign_data_wrapper",
    column("oid"),
    column("fdwname"),
    column("fdwowner"),
    column("fdwacl"),
    schema="pg_catalog",
)

pg_foreign_server = table(
    "pg_foreign_server",
    column("oid"),
    column("srvname"),
    column("srvowner"),
    column("srvacl"),
    schema="pg_catalog",
)

pg_largeobject_metadata = table(
    "pg_largeobject_metadata",
    column("oid"),
    column("lomowner"),
    column("lomacl"),
    schema="pg_catalog",
)

pg_attribute = table(
    "pg_attribute",
    column("attrelid"),
    column("attname"),
    column("attnum"),
    column("attisdropped"),
    column("attacl"),
    schema="pg_catalog",
)

_pg_class_stmt = (
    select(
        pg_class.c.oid,
        pg_namespace.c.nspname.label("schema"),
        pg_class.c.relname.label("name"),
        pg_roles.c.rolname.label("owner"),
        cast(pg_class.c.relacl, ARRAY(Text)).label("acl"),
    )
    .outerjoin(pg_namespace, pg_class.c.relnamespace == pg_namespace.c.oid)
    .outerjoin(pg_roles, pg_class.c.relowner == pg_roles.c.oid)
)

_pg_attribute_stmt = (
    select(
        pg_class.c.oid.label("table_oid"),
        pg_namespace.c.nspname.label("schema"),
        pg_class.c.relname.label("table"),
        pg_attribute.c.attname.label("column"),
        pg_roles.c.rolname.label("owner"),
        cast(pg_attribute.c.attacl, ARRAY(Text)).label("acl"),
    )
    .select_from(pg_attribute)
    .join(pg_class, pg_attribute.c.attrelid == pg_class.c.oid)
    .outerjoin(pg_namespace, pg_class.c.relnamespace == pg_namespace.c.oid)
    .outerjoin(pg_roles, pg_class.c.relowner == pg_roles.c.oid)
    .where(pg_attribute.c.attnum > 0)
    .where(~pg_attribute.c.attisdropped)
    .where(
        # need to cast for PostgreSQL < 13 on psycopg3
        cast(pg_class.c.relkind, Text).in_(
            [
                _PgRelKind.TABLE.value,
                _PgRelKind.VIEW.value,
                _PgRelKind.MATERIALIZED_VIEW.value,
                _PgRelKind.PARTITIONED_TABLE.value,
                _PgRelKind.FOREIGN_TABLE.value,
            ]
        )
    )
)

_upat = (
    unnest(pg_proc.c.proargtypes)
    .table_valued("type_oid", with_ordinality="position")
    .render_derived(name="upat")
)
_pg_proc_argtypes = select(
    coalesce(
        array_agg(
            aggregate_order_by(format_type(_upat.c.type_oid, null()), _upat.c.position)
        ),
        cast([], ARRAY(Text)),
    )
).scalar_subquery()

_pg_proc_stmt = (
    select(
        pg_proc.c.oid,
        pg_namespace.c.nspname.label("schema"),
        pg_proc.c.proname.label("name"),
        _pg_proc_argtypes.label("arg_types"),
        pg_roles.c.rolname.label("owner"),
        cast(pg_proc.c.proacl, ARRAY(Text)).label("acl"),
    )
    .outerjoin(pg_namespace, pg_proc.c.pronamespace == pg_namespace.c.oid)
    .outerjoin(pg_roles, pg_proc.c.proowner == pg_roles.c.oid)
)

_pg_lang_stmt = (
    select(
        pg_language.c.oid,
        pg_language.c.lanname.label("name"),
        pg_roles.c.rolname.label("owner"),
        cast(pg_language.c.lanacl, ARRAY(Text)).label("acl"),
    )
    .select_from(pg_language)
    .outerjoin(pg_roles, pg_language.c.lanowner == pg_roles.c.oid)
)

_pg_schema_stmt = (
    select(
        pg_namespace.c.oid,
        pg_namespace.c.nspname.label("name"),
        pg_roles.c.rolname.label("owner"),
        cast(pg_namespace.c.nspacl, ARRAY(Text)).label("acl"),
    )
    .select_from(pg_namespace)
    .outerjoin(pg_roles, pg_namespace.c.nspowner == pg_roles.c.oid)
)

_pg_db_stmt = (
    select(
        pg_database.c.oid,
        pg_database.c.datname.label("name"),
        pg_roles.c.rolname.label("owner"),
        cast(pg_database.c.datacl, ARRAY(Text)).label("acl"),
    )
    .select_from(pg_database)
    .outerjoin(pg_roles, pg_database.c.datdba == pg_roles.c.oid)
)

_pg_tablespace_stmt = (
    select(
        pg_tablespace.c.oid,
        pg_tablespace.c.spcname.label("name"),
        pg_roles.c.rolname.label("owner"),
        cast(pg_tablespace.c.spcacl, ARRAY(Text)).label("acl"),
    )
    .select_from(pg_tablespace)
    .outerjoin(pg_roles, pg_tablespace.c.spcowner == pg_roles.c.oid)
)

_pg_foreign_data_wrapper_stmt = (
    select(
        pg_foreign_data_wrapper.c.oid,
        pg_foreign_data_wrapper.c.fdwname.label("name"),
        pg_roles.c.rolname.label("owner"),
        cast(pg_foreign_data_wrapper.c.fdwacl, ARRAY(Text)).label("acl"),
    )
    .select_from(pg_foreign_data_wrapper)
    .outerjoin(pg_roles, pg_foreign_data_wrapper.c.fdwowner == pg_roles.c.oid)
)

_pg_foreign_server_stmt = (
    select(
        pg_foreign_server.c.oid,
        pg_foreign_server.c.srvname.label("name"),
        pg_roles.c.rolname.label("owner"),
        cast(pg_foreign_server.c.srvacl, ARRAY(Text)).label("acl"),
    )
    .select_from(pg_foreign_server)
    .outerjoin(pg_roles, pg_foreign_server.c.srvowner == pg_roles.c.oid)
)

_pg_large_object_stmt = (
    select(
        pg_largeobject_metadata.c.oid,
        pg_roles.c.rolname.label("owner"),
        cast(pg_largeobject_metadata.c.lomacl, ARRAY(Text)).label("acl"),
    )
    .select_from(pg_largeobject_metadata)
    .outerjoin(pg_roles, pg_largeobject_metadata.c.lomowner == pg_roles.c.oid)
)

_pg_type_stmt = (
    select(
        pg_type.c.oid,
        pg_namespace.c.nspname.label("schema"),
        pg_type.c.typname.label("name"),
        pg_roles.c.rolname.label("owner"),
        cast(pg_type.c.typacl, ARRAY(Text)).label("acl"),
    )
    .select_from(pg_type)
    .outerjoin(pg_namespace, pg_type.c.typnamespace == pg_namespace.c.oid)
    .outerjoin(pg_roles, pg_type.c.typowner == pg_roles.c.oid)
)

_pg_parameter_stmt = select(
    pg_parameter_acl.c.oid,
    pg_parameter_acl.c.parname.label("name"),
    cast(pg_parameter_acl.c.paracl, ARRAY(Text)).label("acl"),
)


def _filter_pg_class_stmt(
    stmt: Select[TP], schema: str | None = None, rel_name: str | None = None
) -> Select[TP]:
    if schema is not None:
        stmt = stmt.where(pg_namespace.c.nspname == schema)

    if rel_name is not None:
        if schema is None:
            # "pg_table_is_visible can also be used with views, materialized
            # views, indexes, sequences and foreign tables"
            stmt = stmt.where(pg_table_is_visible(pg_class.c.oid))

        stmt = stmt.where(pg_class.c.relname == rel_name)

    return stmt


def _filter_pg_proc_stmt(
    schema: str | None = None,
    function_name: str | None = None,
    arg_types: ArgTypesInput | None = None,
) -> Select[Any]:
    stmt = _pg_proc_stmt

    if (function_name is None) != (arg_types is None):
        raise TypeError(
            "function_name and arg_types must both be specified"
        )  # pragma: no cover

    if schema is not None:
        stmt = stmt.where(pg_namespace.c.nspname == schema)

    if function_name is not None:
        assert arg_types is not None
        arg_types = list(arg_types)

        arg_types_sub: Any
        if arg_types:
            # to_regtype parses the name like it would be in a statement, where
            # "any" is a reserved word that must be quoted.
            names = ['"any"' if name == "any" else name for name in arg_types]
            typs = (
                unnest(cast(names, ARRAY(Text)))
                .table_valued("name", with_ordinality="position")
                .render_derived(name="typs")
            )
            arg_types_sub = select(
                array_agg(
                    aggregate_order_by(
                        format_type(to_regtype(typs.c.name), null()),
                        typs.c.position,
                    )
                )
            ).scalar_subquery()
        else:
            arg_types_sub = cast([], ARRAY(Text))

        if schema is None:
            stmt = stmt.where(pg_function_is_visible(pg_proc.c.oid))
        stmt = stmt.where(pg_proc.c.proname == function_name)
        stmt = stmt.where(_pg_proc_argtypes == arg_types_sub)

    return stmt


def _filter_pg_type_stmt(
    schema: str | None = None, type_name: str | None = None
) -> Select[Any]:
    stmt = _pg_type_stmt

    if schema is not None:
        stmt = stmt.where(pg_namespace.c.nspname == schema)

    if type_name is not None:
        if schema is None:
            stmt = stmt.where(pg_type_is_visible(pg_type.c.oid))
        stmt = stmt.where(pg_type.c.typname == type_name)

    return stmt


def _table_stmt(
    schema: str | None = None, table_name: str | None = None
) -> Select[Any]:
    stmt = _filter_pg_class_stmt(_pg_class_stmt, schema=schema, rel_name=table_name)
    return stmt.where(
        # need to cast for PostgreSQL < 13 on psycopg3
        cast(pg_class.c.relkind, Text).in_(
            [
                _PgRelKind.TABLE.value,
                _PgRelKind.VIEW.value,
                _PgRelKind.MATERIALIZED_VIEW.value,
                _PgRelKind.PARTITIONED_TABLE.value,
                _PgRelKind.FOREIGN_TABLE.value,
            ]
        )
    )


def _sequence_stmt(
    schema: str | None = None, sequence_name: str | None = None
) -> Select[Any]:
    stmt = _filter_pg_class_stmt(_pg_class_stmt, schema=schema, rel_name=sequence_name)
    return stmt.where(pg_class.c.relkind == _PgRelKind.SEQUENCE.value)


def _function_stmt(
    schema: str | None = None,
    function_name: str | None = None,
    arg_types: ArgTypesInput | None = None,
) -> Select[Any]:
    stmt = _filter_pg_proc_stmt(schema, function_name, arg_types)
    return stmt.where(pg_proc.c.prokind != _PgProcKind.PROCEDURE.value)


def _procedure_stmt(
    schema: str | None = None,
    procedure_name: str | None = None,
    arg_types: ArgTypesInput | None = None,
) -> Select[Any]:
    stmt = _filter_pg_proc_stmt(schema, procedure_name, arg_types)
    return stmt.where(pg_proc.c.prokind == _PgProcKind.PROCEDURE.value)


def get_all_table_acls(
    conn: Connectable, schema: str | None = None
) -> list[SchemaRelationInfo]:
    """Get privileges for all tables, views, materialized views, and foreign
    tables.

    Specify `schema` to limit the results to that schema.

    Returns:
        List of :class:`~.types.SchemaRelationInfo` objects.
    """
    stmt = _table_stmt(schema=schema)
    return [
        SchemaRelationInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(stmt).mappings()
    ]


def get_table_acl(
    conn: Connectable, name: str, schema: str | None = None
) -> SchemaRelationInfo:
    """Get privileges for the table, view, materialized view, or foreign table
    specified by `name`.

    If `schema` is not given, the table or view must be visible in the search
    path.

    Returns:
         :class:`~.types.SchemaRelationInfo`
    """
    stmt = _table_stmt(schema=schema, table_name=name)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(name)
    return SchemaRelationInfo(**t.cast("Mapping[str, Any]", row))


def get_all_column_acls(
    conn: Connectable, schema: str | None = None
) -> list[ColumnInfo]:
    """Get privileges for all table, view, materialized view, and foreign
    table columns.

    Specify `schema` to limit the results to that schema.

    Returns:
        List of :class:`~.types.ColumnInfo` objects.
    """
    stmt = _filter_pg_class_stmt(_pg_attribute_stmt, schema=schema)
    return [
        ColumnInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(stmt).mappings()
    ]


def get_column_acls(
    conn: Connectable, table_name: str, schema: str | None = None
) -> list[ColumnInfo]:
    """Get column privileges for the table, view, materialized view, or foreign
    table specified by `name`.

    If `schema` is not given, the table or view must be visible in the search
    path.

    Returns:
         List of :class:`~.types.ColumnInfo` objects.
    """
    stmt = _filter_pg_class_stmt(_pg_attribute_stmt, schema=schema, rel_name=table_name)
    rows = conn.execute(stmt).mappings().all()
    if not rows:
        raise NoSuchObjectError(table_name)
    return [ColumnInfo(**t.cast("Mapping[str, Any]", row)) for row in rows]


def get_all_sequence_acls(
    conn: Connectable, schema: str | None = None
) -> list[SchemaRelationInfo]:
    """Unless `schema` is given, returns all sequences from all schemas.

    Returns:
        List of :class:`~.types.SchemaRelationInfo` objects.
    """
    stmt = _sequence_stmt(schema=schema)
    return [
        SchemaRelationInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(stmt).mappings()
    ]


def get_sequence_acl(
    conn: Connectable, sequence: str, schema: str | None = None
) -> SchemaRelationInfo:
    """If `schema` is not given, the sequence must be visible in the search
    path.

    Returns:
         :class:`~.types.SchemaRelationInfo`
    """
    stmt = _sequence_stmt(schema=schema, sequence_name=sequence)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(sequence)
    return SchemaRelationInfo(**t.cast("Mapping[str, Any]", row))


def _function_info(row: Mapping[str, Any]) -> FunctionInfo:
    # format_type has already quoted these names where necessary. Quoting a name
    # like "double precision" again would make it refer to a different type.
    arg_types = [quoted_name(name, quote=False) for name in row["arg_types"]]
    return FunctionInfo(**{**row, "arg_types": arg_types})


def get_all_function_acls(
    conn: Connectable, schema: str | None = None
) -> list[FunctionInfo]:
    """Unless `schema` is given, returns all functions from all schemas. This
    includes aggregate and window functions, but not procedures.

    Returns:
        List of :class:`~.types.FunctionInfo` objects.
    """
    stmt = _function_stmt(schema)
    return [
        _function_info(t.cast("Mapping[str, Any]", row))
        for row in conn.execute(stmt).mappings()
    ]


def get_function_acl(
    conn: Connectable,
    function_name: str,
    arg_types: ArgTypesInput,
    schema: str | None = None,
) -> FunctionInfo:
    """If `schema` is not given, the function must be visible in the search path.

    Write `arg_types` as they would be in SQL, including any quotes, e.g.
    ``('double precision', 'schema1."Type1"')``. Leave out ``OUT`` arguments.

    Returns:
         :class:`~.types.FunctionInfo`
    """
    if (function_name is None) != (arg_types is None):
        raise TypeError("function_name and arg_types must both be specified")

    if not isinstance(arg_types, Sequence) or isinstance(arg_types, str):
        raise TypeError("arg_types should be a sequence of strings, e.g. ['text']")

    stmt = _function_stmt(schema, function_name, arg_types)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(function_name)
    return _function_info(t.cast("Mapping[str, Any]", row))


def get_all_procedure_acls(
    conn: Connectable, schema: str | None = None
) -> list[FunctionInfo]:
    """Unless `schema` is given, returns all procedures from all schemas.

    Returns:
        List of :class:`~.types.FunctionInfo` objects.
    """
    stmt = _procedure_stmt(schema)
    return [
        _function_info(t.cast("Mapping[str, Any]", row))
        for row in conn.execute(stmt).mappings()
    ]


def get_procedure_acl(
    conn: Connectable,
    procedure_name: str,
    arg_types: ArgTypesInput,
    schema: str | None = None,
) -> FunctionInfo:
    """If `schema` is not given, the procedure must be visible in the search path.

    Write `arg_types` as they would be in SQL, including any quotes, e.g.
    ``('double precision', 'schema1."Type1"')``. Leave out ``OUT`` arguments.

    Returns:
         :class:`~.types.FunctionInfo`
    """
    if (procedure_name is None) != (arg_types is None):
        raise TypeError("procedure_name and arg_types must both be specified")

    if not isinstance(arg_types, Sequence) or isinstance(arg_types, str):
        raise TypeError("arg_types should be a sequence of strings, e.g. ['text']")

    stmt = _procedure_stmt(schema, procedure_name, arg_types)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(procedure_name)
    return _function_info(t.cast("Mapping[str, Any]", row))


def get_all_language_acls(conn: Connectable) -> list[RelationInfo]:
    """
    Returns:
        List of :class:`~.types.RelationInfo` objects.
    """
    return [
        RelationInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(_pg_lang_stmt).mappings()
    ]


def get_language_acl(conn: Connectable, language: str) -> RelationInfo:
    """
    Returns:
         :class:`~.types.RelationInfo`
    """
    stmt = _pg_lang_stmt.where(pg_language.c.lanname == language)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(language)
    return RelationInfo(**t.cast("Mapping[str, Any]", row))


def get_all_schema_acls(conn: Connectable) -> list[RelationInfo]:
    """
    Returns:
        List of :class:`~.types.RelationInfo` objects.
    """
    return [
        RelationInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(_pg_schema_stmt).mappings()
    ]


def get_schema_acl(conn: Connectable, schema: str) -> RelationInfo:
    """
    Returns:
         :class:`~.types.RelationInfo`
    """
    stmt = _pg_schema_stmt.where(pg_namespace.c.nspname == schema)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(schema)
    return RelationInfo(**t.cast("Mapping[str, Any]", row))


def get_all_database_acls(conn: Connectable) -> list[RelationInfo]:
    """
    Returns:
        List of :class:`~.types.RelationInfo` objects.
    """
    return [
        RelationInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(_pg_db_stmt).mappings()
    ]


def get_database_acl(conn: Connectable, database: str) -> RelationInfo:
    """
    Returns:
         :class:`~.types.RelationInfo`
    """
    stmt = _pg_db_stmt.where(pg_database.c.datname == database)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(database)
    return RelationInfo(**t.cast("Mapping[str, Any]", row))


def get_all_tablespace_acls(conn: Connectable) -> list[RelationInfo]:
    """
    Returns:
        List of :class:`~.types.RelationInfo` objects.
    """
    return [
        RelationInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(_pg_tablespace_stmt).mappings()
    ]


def get_tablespace_acl(conn: Connectable, tablespace: str) -> RelationInfo:
    """
    Returns:
         :class:`~.types.RelationInfo`
    """
    stmt = _pg_tablespace_stmt.where(pg_tablespace.c.spcname == tablespace)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(tablespace)
    return RelationInfo(**t.cast("Mapping[str, Any]", row))


def get_all_foreign_data_wrapper_acls(conn: Connectable) -> list[RelationInfo]:
    """
    Returns:
        List of :class:`~.types.RelationInfo` objects.
    """
    return [
        RelationInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(_pg_foreign_data_wrapper_stmt).mappings()
    ]


def get_foreign_data_wrapper_acl(
    conn: Connectable, foreign_data_wrapper: str
) -> RelationInfo:
    """
    Returns:
         :class:`~.types.RelationInfo`
    """
    stmt = _pg_foreign_data_wrapper_stmt.where(
        pg_foreign_data_wrapper.c.fdwname == foreign_data_wrapper
    )
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(foreign_data_wrapper)
    return RelationInfo(**t.cast("Mapping[str, Any]", row))


def get_all_foreign_server_acls(conn: Connectable) -> list[RelationInfo]:
    """
    Returns:
        List of :class:`~.types.RelationInfo` objects.
    """
    return [
        RelationInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(_pg_foreign_server_stmt).mappings()
    ]


def get_foreign_server_acl(conn: Connectable, foreign_server: str) -> RelationInfo:
    """
    Returns:
         :class:`~.types.RelationInfo`
    """
    stmt = _pg_foreign_server_stmt.where(pg_foreign_server.c.srvname == foreign_server)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(foreign_server)
    return RelationInfo(**t.cast("Mapping[str, Any]", row))


def get_all_large_object_acls(conn: Connectable) -> list[LargeObjectInfo]:
    """
    Returns:
        List of :class:`~.types.LargeObjectInfo` objects.
    """
    return [
        LargeObjectInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(_pg_large_object_stmt).mappings()
    ]


def get_large_object_acl(conn: Connectable, oid: int) -> LargeObjectInfo:
    """
    Returns:
         :class:`~.types.LargeObjectInfo`
    """
    stmt = _pg_large_object_stmt.where(pg_largeobject_metadata.c.oid == oid)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(oid)
    return LargeObjectInfo(**t.cast("Mapping[str, Any]", row))


def get_all_type_acls(
    conn: Connectable, schema: str | None = None
) -> list[SchemaRelationInfo]:
    """Unless `schema` is given, returns all types from all schemas.

    Returns:
        List of :class:`~.types.SchemaRelationInfo` objects.
    """
    stmt = _filter_pg_type_stmt(schema=schema)
    return [
        SchemaRelationInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(stmt).mappings()
    ]


def get_type_acl(
    conn: Connectable, type_name: str, schema: str | None = None
) -> SchemaRelationInfo:
    """If `schema` is not given, the type must be visible in the search path.

    Returns:
         :class:`~.types.SchemaRelationInfo`
    """
    stmt = _filter_pg_type_stmt(schema=schema, type_name=type_name)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        raise NoSuchObjectError(type_name)
    return SchemaRelationInfo(**t.cast("Mapping[str, Any]", row))


def get_all_parameter_acls(conn: Connectable) -> list[ParameterInfo]:
    """Return all parameters which have non-default ACLs.

    Returns:
        List of :class:`~.types.ParameterInfo` objects
    """
    return [
        ParameterInfo(**t.cast("Mapping[str, Any]", row))
        for row in conn.execute(_pg_parameter_stmt).mappings()
    ]


def get_parameter_acl(conn: Connectable, parameter: str) -> ParameterInfo | None:
    """Return information of the given parameter.

    Returns:
        :class:`~.types.ParameterInfo` if the parameter exists and has
        non-default privileges, otherwise ``None``.
    """
    stmt = _pg_parameter_stmt.where(pg_parameter_acl.c.parname == parameter)
    row = conn.execute(stmt).mappings().one_or_none()
    if row is None:
        return None
    return ParameterInfo(**t.cast("Mapping[str, Any]", row))
