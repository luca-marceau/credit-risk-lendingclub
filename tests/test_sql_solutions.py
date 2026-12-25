"""Every query of docs/private/sql_interview_solutions.md must run on the project tables."""
import re

import pytest

from credit_risk.db import ROOT, connect
from credit_risk.features import FEATURES_PQ, register_views

SOLUTIONS = ROOT / "docs" / "private" / "sql_interview_solutions.md"
pytestmark = pytest.mark.skipif(not (FEATURES_PQ.exists() and SOLUTIONS.exists()), reason="needs `make features` and the solutions file")


def _queries():
    if not SOLUTIONS.exists():
        return []
    text = SOLUTIONS.read_text()
    return re.findall(r"### (Q\d+)[^\n]*\n.*?```sql\n(.*?)```", text, flags=re.S)


@pytest.fixture(scope="module")
def con():
    c = connect()
    register_views(c)
    return c


@pytest.mark.parametrize("name,query", _queries())
def test_solution_runs(con, name, query):
    result = con.execute(query).fetchall()
    assert len(result) > 0, f"{name} returned no rows"
