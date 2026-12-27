import re
from typing import Any, ClassVar, Literal, TypeAlias, cast, overload

from sqlalchemy import FromClause, Sequence, inspect
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import Mapper
from sqlalchemy.sql.compiler import SQLCompiler
from sqlalchemy.sql.expression import ClauseElement, Executable

from ._typing_sqlalchemy import AnyTarget, ArgTypesInput, TableTarget
from .types import PgObjectType

__all__ = (
    "grant",
    "revoke",
)

_re_valid_priv = re.compile(
    r"(SELECT|UPDATE|INSERT|DELETE|TRUNCATE|REFERENCES|TRIGGER|MAINTAIN"
    r"|EXECUTE|USAGE|CREATE|CONNECT|TEMPORARY|SET|ALTER SYSTEM|ALL(?: PRIVILEGES)?)"
    r"(?:\s*\((.*)\))?",
    re.DOTALL,
)

_types_with_arguments = frozenset({PgObjectType.FUNCTION, PgObjectType.PROCEDURE})


def _format_arg_type(compiler: SQLCompiler, arg_type: str) -> str:
    if getattr(arg_type, "quote", None) is False:
        # SQLAlchemy only escapes percent signs for the driver in names that it
        # quotes itself.
        return compiler.post_process_text(arg_type)  # type: ignore[no-any-return, no-untyped-call]
    return compiler.preparer.quote(arg_type)


def _as_table(element: Any) -> FromClause:
    """Allow a Table or ORM model to be used as a table name."""
    insp = inspect(element, raiseerr=False)

    if isinstance(insp, Mapper):
        # The selectable of a model that uses joined-table inheritance is a join
        # that includes the tables of its parents.
        return insp.local_table

    try:
        return cast("FromClause", insp.selectable)
    except AttributeError:
        raise ValueError("Expected table element.")


# This could accept Sequence[str] but I think there's more utility to
# `privileges="SELECT" being a type error than allowing it.
PrivilegesInput: TypeAlias = list[str] | tuple[str, ...] | Literal["ALL"]


class _GrantRevoke(Executable, ClauseElement):
    keyword: ClassVar[str | None] = None

    _privileges: tuple[str, ...]
    _priv_type: PgObjectType
    _target: AnyTarget
    _grantee: str
    _grant_option: bool
    _schema: str | None
    _arg_types: tuple[str, ...] | None
    _quote_subname: bool

    def __init__(
        self,
        privileges: PrivilegesInput,
        type: PgObjectType,
        target: AnyTarget,
        grantee: str,
        *,
        grant_option: bool = False,
        schema: str | None = None,
        arg_types: ArgTypesInput | None = None,
        quote_subname: bool = True,
    ):
        if privileges == "ALL":
            privileges = ("ALL",)

        self._privileges = tuple(privileges)
        self._priv_type = type
        self._target = target
        self._grantee = grantee
        self._grant_option = grant_option
        self._schema = schema
        self._arg_types = None if arg_types is None else tuple(arg_types)
        self._quote_subname = quote_subname


class _Grant(_GrantRevoke):
    inherit_cache = False

    keyword = "GRANT"


class _Revoke(_GrantRevoke):
    inherit_cache = False

    keyword = "REVOKE"


@compiles(_GrantRevoke)  # type: ignore[no-untyped-call,misc]
def _pg_grant(element: _Grant, compiler: SQLCompiler, **kw: Any) -> str:
    target = element._target
    schema = element._schema
    arg_types = element._arg_types
    priv_type = element._priv_type

    if priv_type is PgObjectType.FOREIGN_TABLE:
        # GRANT and REVOKE treat foreign tables as tables.
        priv_type = PgObjectType.TABLE

    preparer = compiler.preparer

    privs = []

    for priv in element._privileges:
        match = _re_valid_priv.fullmatch(priv)
        if match is None:
            raise ValueError(f"Privilege not valid: {priv}")

        subname = match.group(2)

        if subname is not None:
            if element._quote_subname:
                subname = preparer.quote(subname)
            else:
                # The name is raw SQL, where SQLAlchemy doesn't escape percent
                # signs for the driver.
                subname = compiler.post_process_text(subname)  # type: ignore[no-untyped-call]

            privs.append(f"{match.group(1)} ({subname})")
        else:
            privs.append(match.group(1))

    priv = ", ".join(privs)

    str_target = None

    if isinstance(target, str):
        if schema is not None:
            str_target = preparer.quote_schema(schema) + "." + preparer.quote(target)
        else:
            str_target = preparer.quote(target)
    else:
        if schema is not None:
            raise ValueError("schema argument not supported unless target is a string.")

    if arg_types is not None and priv_type not in _types_with_arguments:
        raise ValueError(
            "arg_types argument not supported unless type is FUNCTION or PROCEDURE."
        )

    if priv_type is PgObjectType.TABLE:
        if str_target is not None:
            target = str_target
        else:
            target = compiler.process(_as_table(target), ashint=True)
    elif priv_type is PgObjectType.SEQUENCE:
        if str_target is not None:
            target = str_target
        else:
            target = preparer.format_sequence(target)  # type: ignore[no-untyped-call]
    elif priv_type is PgObjectType.TYPE:
        if str_target is None:
            target = compiler.process(target)  # type: ignore[arg-type]
        else:
            target = str_target
    elif priv_type in _types_with_arguments:
        if str_target is None:
            target = compiler.process(target)  # type: ignore[arg-type]
        else:
            if arg_types is None:
                raise ValueError(
                    f"Must use an empty sequence if {priv_type.value.lower()} has no"
                    " arguments, not None."
                )

            # Without IN, PostgreSQL also looks for procedures whose IN and OUT
            # arguments match, so the statement can be ambiguous.
            mode = "IN " if priv_type is PgObjectType.PROCEDURE else ""
            str_arg_types = ", ".join(
                [mode + _format_arg_type(compiler, t) for t in arg_types]
            )
            target = f"{str_target}({str_arg_types})"
    elif priv_type is PgObjectType.LARGE_OBJECT:
        if str_target is not None:
            raise ValueError("target must be an integer if type is LARGE_OBJECT.")
        elif isinstance(target, int):
            target = str(target)
        else:
            target = compiler.process(target)  # type: ignore[arg-type]
    elif isinstance(priv_type, PgObjectType):
        if str_target is None:
            target = compiler.process(target)  # type: ignore[arg-type]
        else:
            target = str_target
    else:
        raise ValueError(f"Unknown type: {priv_type}")

    is_grant = element.keyword == "GRANT"

    grantee = preparer.quote(element._grantee)

    return "{}{} {} ON {} {} {} {}{}".format(
        element.keyword,
        " GRANT OPTION FOR" if element._grant_option and not is_grant else "",
        priv,
        priv_type.value,
        target,
        "TO" if is_grant else "FROM",
        grantee,
        " WITH GRANT OPTION" if element._grant_option and is_grant else "",
    )


@overload
def grant(
    privileges: PrivilegesInput,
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
    grantee: str,
    *,
    grant_option: bool = ...,
    schema: str | None = ...,
    arg_types: None = ...,
    quote_subname: bool = ...,
) -> Executable:
    """This overload handles all cases where target and schema are strings
    except functions and procedures (see arg_types).
    """


@overload
def grant(
    privileges: PrivilegesInput,
    type: Literal[PgObjectType.TABLE, PgObjectType.FOREIGN_TABLE],
    target: TableTarget,
    grantee: str,
    *,
    grant_option: bool = ...,
    schema: None = ...,
    arg_types: None = ...,
    quote_subname: bool = ...,
) -> Executable: ...


@overload
def grant(
    privileges: PrivilegesInput,
    type: Literal[PgObjectType.SEQUENCE],
    target: Sequence,
    grantee: str,
    *,
    grant_option: bool = ...,
    schema: None = ...,
    arg_types: None = ...,
    quote_subname: bool = ...,
) -> Executable: ...


@overload
def grant(
    privileges: PrivilegesInput,
    type: Literal[PgObjectType.LARGE_OBJECT],
    target: int,
    grantee: str,
    *,
    grant_option: bool = ...,
    schema: None = ...,
    arg_types: None = ...,
    quote_subname: bool = ...,
) -> Executable: ...


@overload
def grant(
    privileges: PrivilegesInput,
    type: Literal[PgObjectType.FUNCTION, PgObjectType.PROCEDURE],
    target: str,
    grantee: str,
    *,
    grant_option: bool = ...,
    schema: str | None = ...,
    arg_types: ArgTypesInput,
    quote_subname: bool = ...,
) -> Executable: ...


def grant(
    privileges: PrivilegesInput,
    type: PgObjectType,
    target: AnyTarget,
    grantee: str,
    *,
    grant_option: bool = False,
    schema: str | None = None,
    arg_types: ArgTypesInput | None = None,
    quote_subname: bool = True,
) -> Executable:
    """GRANT statement that may be executed by SQLAlchemy.

    Parameters:
        privileges: List of privileges (or ``'ALL'``).
        type: PostgreSQL object type.
        target: Object name, or appropriate SQLAlchemy object (e.g.
                :class:`~sqlalchemy.schema.Table` or a declarative class).
                For large objects, the OID as an :class:`int`.
        grantee: Role to receive privileges, or ``'public'`` for all roles.
        grant_option: Whether the recipient may in turn grant these privileges
                      to others.
        schema: Optional schema, if `target` is a string.
        arg_types: Sequence of argument types for granting privileges on
                   functions and procedures. E.g. ``('int4', 'int4')`` or ``()``.
                   Leave out ``OUT`` arguments.
                   Names are quoted if necessary, except for
                   :class:`~sqlalchemy.sql.expression.quoted_name` objects with
                   ``quote=False``, which the :mod:`.query` submodule returns.
                   Use one for a type that isn't a single identifier, e.g.
                   ``quoted_name('integer[]', quote=False)`` or
                   ``quoted_name('double precision', quote=False)``.
        quote_subname: Quote subname identifier in privileges, e.g.
                       ``'SELECT (user)'`` -> ``'SELECT ("user")``. This should
                       only be ``False`` if the subname is already a valid
                       identifier.

    .. seealso:: https://www.postgresql.org/docs/current/static/sql-grant.html
    """
    return _Grant(
        privileges,
        type,
        target,
        grantee,
        grant_option=grant_option,
        schema=schema,
        arg_types=arg_types,
        quote_subname=quote_subname,
    )


@overload
def revoke(
    privileges: PrivilegesInput,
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
    grantee: str,
    *,
    grant_option: bool = ...,
    schema: str | None = ...,
    arg_types: None = ...,
    quote_subname: bool = ...,
) -> Executable:
    """This overload handles all cases where target and schema are strings
    except functions and procedures (see arg_types).
    """


@overload
def revoke(
    privileges: PrivilegesInput,
    type: Literal[PgObjectType.TABLE, PgObjectType.FOREIGN_TABLE],
    target: TableTarget,
    grantee: str,
    *,
    grant_option: bool = ...,
    schema: None = ...,
    arg_types: None = ...,
    quote_subname: bool = ...,
) -> Executable: ...


@overload
def revoke(
    privileges: PrivilegesInput,
    type: Literal[PgObjectType.SEQUENCE],
    target: Sequence,
    grantee: str,
    *,
    grant_option: bool = ...,
    schema: None = ...,
    arg_types: None = ...,
    quote_subname: bool = ...,
) -> Executable: ...


@overload
def revoke(
    privileges: PrivilegesInput,
    type: Literal[PgObjectType.LARGE_OBJECT],
    target: int,
    grantee: str,
    *,
    grant_option: bool = ...,
    schema: None = ...,
    arg_types: None = ...,
    quote_subname: bool = ...,
) -> Executable: ...


@overload
def revoke(
    privileges: PrivilegesInput,
    type: Literal[PgObjectType.FUNCTION, PgObjectType.PROCEDURE],
    target: str,
    grantee: str,
    *,
    grant_option: bool = ...,
    schema: str | None = ...,
    arg_types: ArgTypesInput,
    quote_subname: bool = ...,
) -> Executable: ...


def revoke(
    privileges: PrivilegesInput,
    type: PgObjectType,
    target: AnyTarget,
    grantee: str,
    *,
    grant_option: bool = False,
    schema: str | None = None,
    arg_types: ArgTypesInput | None = None,
    quote_subname: bool = True,
) -> Executable:
    """REVOKE statement that may be executed by SQLAlchemy.

    Parameters:
        privileges: List of privileges (or ``'ALL'``).
        type: PostgreSQL object type.
        target: Object name, or appropriate SQLAlchemy object (e.g.
                :class:`~sqlalchemy.schema.Table` or a declarative class).
                For large objects, the OID as an :class:`int`.
        grantee: Role to lose privileges, or ``'public'`` for all roles.
        grant_option: Whether to revoke the grant option for these privileges.
        schema: Optional schema, if `target` is a string.
        arg_types: Sequence of argument types for revoking privileges on
                   functions and procedures. E.g. ``('int4', 'int4')`` or ``()``.
                   Leave out ``OUT`` arguments.
                   Names are quoted if necessary, except for
                   :class:`~sqlalchemy.sql.expression.quoted_name` objects with
                   ``quote=False``, which the :mod:`.query` submodule returns.
                   Use one for a type that isn't a single identifier, e.g.
                   ``quoted_name('integer[]', quote=False)`` or
                   ``quoted_name('double precision', quote=False)``.
        quote_subname: Quote subname identifier in privileges, e.g.
                       ``'SELECT (user)'`` -> ``'SELECT ("user")``. This should
                       only be ``False`` if the subname is already a valid
                       identifier.

    .. warning:: When ``grant_option=True``, only the grant option is revoked,
                 not the privilege(s).

    .. seealso:: https://www.postgresql.org/docs/current/static/sql-revoke.html

    """
    return _Revoke(
        privileges,
        type,
        target,
        grantee,
        grant_option=grant_option,
        schema=schema,
        arg_types=arg_types,
        quote_subname=quote_subname,
    )
