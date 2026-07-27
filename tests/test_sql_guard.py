from app.sql.sql_guard import SqlGuard


def test_sql_guard_allows_read_only_select_with_limit() -> None:
    result = SqlGuard().validate(
        "SELECT e.experience_id, e.name FROM experience e JOIN place pl ON pl.experience_id = e.experience_id JOIN `user` u ON u.user_id = 1 LIMIT 10;"
    )

    assert result.valid is True
    assert result.sql is not None
    assert result.errors == []


def test_sql_guard_rejects_write_statement() -> None:
    result = SqlGuard().validate("DELETE FROM post WHERE post_id = 1;")

    assert result.valid is False
    assert result.sql is None
    assert "Only SELECT statements are allowed." in result.errors
    assert "Forbidden SQL keyword: delete." in result.errors


def test_sql_guard_rejects_multiple_statements() -> None:
    result = SqlGuard().validate("SELECT * FROM place LIMIT 10; DROP TABLE `user`;")

    assert result.valid is False
    assert result.sql is None
    assert "Multiple SQL statements are not allowed." in result.errors
    assert "Forbidden SQL keyword: drop." in result.errors


def test_sql_guard_rejects_forbidden_column() -> None:
    result = SqlGuard().validate("SELECT email FROM `user` LIMIT 10;")

    assert result.valid is False
    assert result.sql is None
    assert "Forbidden column: email." in result.errors


def test_sql_guard_rejects_unknown_table() -> None:
    result = SqlGuard().validate("SELECT id FROM payments LIMIT 10;")

    assert result.valid is False
    assert result.sql is None
    assert "Unknown table: payments." in result.errors


def test_sql_guard_rejects_unknown_table_alias() -> None:
    result = SqlGuard().validate(
        "SELECT p.experience_id, e.name "
        "FROM `user` u "
        "JOIN couple c ON u.user_id = c.user_left "
        "JOIN post ps ON c.couple_id = ps.couple_id "
        "JOIN experience e ON ps.experience_id = e.experience_id "
        "JOIN place pl ON e.experience_id = pl.experience_id "
        "LIMIT 10;"
    )

    assert result.valid is False
    assert result.sql is None
    assert "Unknown table alias: p." in result.errors


def test_sql_guard_requires_limit() -> None:
    result = SqlGuard().validate("SELECT experience_id, name FROM experience;")

    assert result.valid is False
    assert result.sql is None
    assert "LIMIT clause is required." in result.errors
