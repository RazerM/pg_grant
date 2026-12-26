import pytest

from pg_grant import NoSuchObjectError
from pg_grant.query import get_all_foreign_server_acls, get_foreign_server_acl

expected_acls = {
    # server1 has default privileges, so None is returned.
    "server1": None,
    # alice is owner, bob was granted usage
    "server2": ("alice=U/alice", "bob=U/alice"),
}


@pytest.mark.parametrize("name, acls", expected_acls.items())
def test_get_foreign_server_acl(connection, name, acls):
    """Find foreign servers matching ``name``."""
    foreign_server = get_foreign_server_acl(connection, name)
    assert foreign_server.acl == acls


def test_get_all_foreign_server_acls(connection):
    """Get all foreign servers."""
    foreign_servers = get_all_foreign_server_acls(connection)

    tested = 0

    for foreign_server in foreign_servers:
        if foreign_server.name not in expected_acls:
            continue

        assert foreign_server.acl == expected_acls[foreign_server.name]
        tested += 1

    assert tested == len(expected_acls)


def test_no_such_object(connection):
    with pytest.raises(NoSuchObjectError):
        get_foreign_server_acl(connection, "eggs")
