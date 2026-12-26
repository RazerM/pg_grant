from contextlib import suppress
from unittest.mock import Mock

import pytest
from sqlalchemy import text

from pg_grant import NoSuchObjectError
from pg_grant.query import (
    get_all_function_acls,
    get_function_acl,
)

expected_acls = {
    "public": {
        # fun1 has default privileges, so None is returned.
        ("fun1", ("integer",)): None,
        # alice is owner, execute was revoked from public
        ("fun1", ("text",)): ("alice=X/alice",),
        ("fun2", ()): None,
        # The overloads only differ by the order of their arguments.
        ("fun4", ("text", "integer")): ("alice=X/alice",),
        ("fun4", ("integer", "text")): None,
        ("fun5", ('schema1."Mixed%"', "double precision[]", '"char"')): (
            "alice=X/alice",
        ),
    },
}


@pytest.mark.parametrize("signature, acls", expected_acls["public"].items())
def test_get_function_acl_visible(connection, signature, acls):
    """Find visible (i.e. in search path) functions matching ``name``."""
    name, arg_types = signature
    function = get_function_acl(connection, name, arg_types)
    assert function.acl == acls


def test_get_function_acl_canonical_type(connection):
    f1 = get_function_acl(connection, "fun1", ("int4",), "public")
    f2 = get_function_acl(connection, "fun1", ("integer",), "public")
    assert f1 == f2
    assert f1.arg_types == ("integer",)


@pytest.mark.parametrize(
    "name, type_name, canonical_name",
    [
        ("count", "any", '"any"'),
        ("count", '"any"', '"any"'),
        ("array_ndims", "anyarray", "anyarray"),
        ("dsqrt", "float", "double precision"),
        ("isfinite", "timestamptz", "timestamp with time zone"),
    ],
)
def test_canonical_type(connection, name, type_name, canonical_name):
    function = get_function_acl(connection, name, (type_name,), "pg_catalog")
    assert function.arg_types == (canonical_name,)


def test_read_only_transaction(connection):
    connection.execution_options(postgresql_readonly=True)
    assert get_all_function_acls(connection)
    assert get_function_acl(connection, "fun1", ("integer",))


def test_array_agg_in_search_path(connection):
    """PostgreSQL prefers an ``array_agg(text)`` in any schema in the search path
    to its own, which is polymorphic."""
    connection.execute(
        text(
            "CREATE AGGREGATE array_agg(text)"
            " (SFUNC = array_append, STYPE = text[], INITCOND = '{spam}')"
        )
    )
    function = get_function_acl(connection, "fun1", ("integer",))
    assert function.arg_types == ("integer",)


@pytest.mark.parametrize(
    "schema, name, arg_types, acls",
    [
        (schema, name, arg_types, acl)
        for schema, d in expected_acls.items()
        for (name, arg_types), acl in d.items()
    ],
)
def test_get_function_acl_schema(connection, schema, name, arg_types, acls):
    """Find functions  from ``schema`` matching ``name``."""
    function = get_function_acl(connection, name, arg_types, schema)
    assert function.acl == acls


def test_get_all_function_acls(connection):
    """Get all sequences in all schemas."""
    functions = get_all_function_acls(connection)
    schemas = {x.schema for x in functions}
    assert schemas >= {"public", "information_schema", "pg_catalog"}

    tested = 0

    for function in functions:
        if function.schema not in expected_acls:
            continue

        key = (function.name, tuple(function.arg_types))
        print(key)

        if key not in expected_acls[function.schema]:
            continue

        assert function.acl == expected_acls[function.schema][key]
        tested += 1

    assert tested == sum(len(v) for v in expected_acls.values())


@pytest.mark.parametrize(
    "function_name, arg_types",
    [
        (None, ("int4",)),
        ("fun1", None),
    ],
)
def test_missing_args(function_name, arg_types):
    with pytest.raises(TypeError) as exc_info:
        get_function_acl(Mock(), function_name, arg_types)

    msg = "function_name and arg_types must both be specified"
    assert exc_info.value.args[0] == msg


@pytest.mark.parametrize("arg_types", ["a string", {}, 1])
def test_invalid_arg_types_parameter(arg_types):
    with pytest.raises(TypeError) as exc_info:
        get_function_acl(Mock(), "fun1", arg_types)

    msg = "arg_types should be a sequence of strings"
    assert msg in exc_info.value.args[0]


@pytest.mark.parametrize(
    "arg_types",
    [
        (),
        [],
        ["int4"],
        ("int4",),
    ],
)
def test_valid_arg_types_parameter(connection, arg_types):
    with suppress(NoSuchObjectError):
        get_function_acl(connection, "fun1", arg_types)


@pytest.mark.parametrize(
    "function_name, arg_types",
    [
        ("fun3", []),
        ("fun1", ["type1"]),
    ],
)
def test_no_such_object(connection, function_name, arg_types):
    with pytest.raises(NoSuchObjectError):
        get_function_acl(connection, function_name, arg_types)
