from unittest.mock import Mock

import pytest

from pg_grant import NoSuchObjectError
from pg_grant.query import (
    get_all_function_acls,
    get_all_procedure_acls,
    get_function_acl,
    get_procedure_acl,
)

expected_acls = {
    "public": {
        # The overloads differ by the order of their arguments.
        ("proc1", ("integer", "text")): None,
        # alice is owner, execute was revoked from public. This also has an OUT
        # argument, which isn't part of the signature.
        ("proc1", ("text", "integer")): ("alice=X/alice",),
        # These are the types of all arguments, including OUT, of the one above.
        ("proc1", ("text", "integer", "integer")): ("alice=X/alice",),
        ("proc2", ()): None,
    },
}


@pytest.mark.parametrize("signature, acls", expected_acls["public"].items())
def test_get_procedure_acl_visible(connection, signature, acls):
    """Find visible (i.e. in search path) procedures matching ``name``."""
    name, arg_types = signature
    procedure = get_procedure_acl(connection, name, arg_types)
    assert procedure.acl == acls


@pytest.mark.parametrize(
    "schema, name, arg_types, acls",
    [
        (schema, name, arg_types, acl)
        for schema, d in expected_acls.items()
        for (name, arg_types), acl in d.items()
    ],
)
def test_get_procedure_acl_schema(connection, schema, name, arg_types, acls):
    """Find procedures from ``schema`` matching ``name``."""
    procedure = get_procedure_acl(connection, name, arg_types, schema)
    assert procedure.acl == acls


def test_get_all_procedure_acls(connection):
    """Get all procedures in all schemas."""
    procedures = get_all_procedure_acls(connection)

    acls = {
        (procedure.name, procedure.arg_types): procedure.acl
        for procedure in procedures
        if procedure.schema == "public"
    }
    assert acls == expected_acls["public"]


def test_functions_and_procedures_are_separate(connection):
    functions = {function.oid for function in get_all_function_acls(connection)}
    procedures = {procedure.oid for procedure in get_all_procedure_acls(connection)}
    assert functions.isdisjoint(procedures)

    with pytest.raises(NoSuchObjectError):
        get_function_acl(connection, "proc2", ())

    with pytest.raises(NoSuchObjectError):
        get_procedure_acl(connection, "fun2", ())


@pytest.mark.parametrize(
    "procedure_name, arg_types",
    [
        (None, ("int4",)),
        ("proc1", None),
    ],
)
def test_missing_args(procedure_name, arg_types):
    with pytest.raises(TypeError) as exc_info:
        get_procedure_acl(Mock(), procedure_name, arg_types)

    msg = "procedure_name and arg_types must both be specified"
    assert exc_info.value.args[0] == msg


@pytest.mark.parametrize("arg_types", ["a string", {}, 1])
def test_invalid_arg_types_parameter(arg_types):
    with pytest.raises(TypeError) as exc_info:
        get_procedure_acl(Mock(), "proc1", arg_types)

    msg = "arg_types should be a sequence of strings"
    assert msg in exc_info.value.args[0]
