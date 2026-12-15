"""Thin wrapper over Django's MySQL backend; see the package docstring."""

import pymysql

# Django checks the mysqlclient version; report one it accepts.
pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()

from django.db.backends.mysql import base as mysql_base  # noqa: E402
from django.db.backends.mysql.features import DatabaseFeatures as MySQLFeatures  # noqa: E402
from django.utils.functional import cached_property  # noqa: E402


class DatabaseFeatures(MySQLFeatures):
    @cached_property
    def minimum_database_version(self):
        if self.connection.mysql_is_mariadb:
            return (10, 4)
        return super().minimum_database_version

    @cached_property
    def can_return_columns_from_insert(self):
        # INSERT ... RETURNING arrived in MariaDB 10.5.0; Django 5.2 assumes it.
        if self.connection.mysql_is_mariadb:
            return self.connection.mysql_version >= (10, 5)
        return super().can_return_columns_from_insert


class DatabaseWrapper(mysql_base.DatabaseWrapper):
    features_class = DatabaseFeatures
