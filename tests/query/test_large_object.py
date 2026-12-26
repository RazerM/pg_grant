import pytest

from pg_grant import NoSuchObjectError
from pg_grant.query import get_all_large_object_acls, get_large_object_acl

expected_acls = {
    # 1001 has default privileges, so None is returned.
    1001: None,
    # alice is owner, bob was granted select
    1002: ("alice=rw/alice", "bob=r/alice"),
}


@pytest.mark.parametrize("oid, acls", expected_acls.items())
def test_get_large_object_acl(connection, oid, acls):
    """Find large objects matching ``oid``."""
    large_object = get_large_object_acl(connection, oid)
    assert large_object.acl == acls


def test_get_all_large_object_acls(connection):
    """Get all large objects."""
    large_objects = get_all_large_object_acls(connection)

    tested = 0

    for large_object in large_objects:
        if large_object.oid not in expected_acls:
            continue

        assert large_object.acl == expected_acls[large_object.oid]
        tested += 1

    assert tested == len(expected_acls)


def test_no_such_object(connection):
    with pytest.raises(NoSuchObjectError):
        get_large_object_acl(connection, 1003)
