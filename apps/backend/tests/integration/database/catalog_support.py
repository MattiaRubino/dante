"""Expected candidate head, independent of the installed schema and Alembic graph.

Only current-catalog checks share this explicit value. Historical probes
continue to name their original migration and topology.
"""

CANDIDATE_HEAD = "20270101_241"
