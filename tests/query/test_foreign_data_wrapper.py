import pytest

from pg_grant import NoSuchObjectError
from pg_grant.query import (
    get_all_foreign_data_wrapper_acls,
    get_foreign_data_wrapper_acl,
)

expected_acls = {
    # fdw1 has default privileges, so None is returned.
    "fdw1": None,
    # alice is owner, bob was granted usage with grant option
    "fdw2": ("alice=U/alice", "bob=U*/alice"),
}


@pytest.mark.parametrize("name, acls", expected_acls.items())
def test_get_foreign_data_wrapper_acl(connection, name, acls):
    """Find foreign data wrappers matching ``name``."""
    foreign_data_wrapper = get_foreign_data_wrapper_acl(connection, name)
    assert foreign_data_wrapper.acl == acls


def test_get_all_foreign_data_wrapper_acls(connection):
    """Get all foreign data wrappers."""
    foreign_data_wrappers = get_all_foreign_data_wrapper_acls(connection)

    tested = 0

    for foreign_data_wrapper in foreign_data_wrappers:
        if foreign_data_wrapper.name not in expected_acls:
            continue

        assert foreign_data_wrapper.acl == expected_acls[foreign_data_wrapper.name]
        tested += 1

    assert tested == len(expected_acls)


def test_no_such_object(connection):
    with pytest.raises(NoSuchObjectError):
        get_foreign_data_wrapper_acl(connection, "eggs")
