import oracledb as _oracledb
from django.db.backends.oracle.base import (
    DatabaseWrapper as OracleDatabaseWrapper,
)
from django.db.backends.oracle.features import (
    DatabaseFeatures as OracleDatabaseFeatures,
)

from lms_api.oracle_db import init_oracle_client

# python-oracledb 26+ defines Binary as a wrapper function returning bytes(value),
# whereas Django 5.1 passes Database.Binary into isinstance(). Assigning bytes preserves both.
if not isinstance(getattr(_oracledb, "Binary", bytes), type):
    _oracledb.Binary = bytes


class DatabaseFeatures(OracleDatabaseFeatures):
    # Support Oracle 11g (11.1+) in addition to 19c/21c+
    minimum_database_version = (11, 1)


class DatabaseWrapper(OracleDatabaseWrapper):
    features_class = DatabaseFeatures

    def get_new_connection(self, conn_params):
        init_oracle_client()
        return super().get_new_connection(conn_params)
