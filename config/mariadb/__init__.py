"""MySQL/MariaDB backend that also accepts XAMPP's MariaDB 10.4.

Django 5.2 requires MariaDB 10.5+, but XAMPP 8.x ships MariaDB 10.4. This app
uses no feature that 10.4 lacks: Django still detects the server's features
from its real version (for example INSERT ... RETURNING is off on 10.4).
PyMySQL (pure Python) stands in for mysqlclient so no C build is needed.
"""
