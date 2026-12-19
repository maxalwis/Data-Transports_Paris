import logging
from contextlib import contextmanager
from time import perf_counter

from psycopg.types.json import Jsonb
from database.connection import get_connection


logger = logging.getLogger(__name__)


def start_run(pipeline_name, stage):
    """Enregistre le debut d'une execution."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO monitoring.pipeline_runs (
                    pipeline_name,
                    stage
                )
                VALUES (%s, %s)
                RETURNING id
            """, (pipeline_name, stage))

            return cur.fetchone()[0]


def finish_run(run_id, status, duration, metrics, error=None):
    """Enregistre le resultat d'une execution."""

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE monitoring.pipeline_runs
                SET finished_at = NOW(),
                    duration_seconds = %s,
                    status = %s,
                    metrics = %s,
                    error_message = %s
                WHERE id = %s
            """, (
                round(duration, 2),
                status,
                Jsonb(metrics),
                error,
                run_id
            ))


@contextmanager
def monitor_run(pipeline_name, stage="etl"):
    """Surveille automatiquement une execution."""

    run_id = start_run(pipeline_name, stage)
    start = perf_counter()
    metrics = {}

    try:
        yield metrics

    except Exception as error:
        try:
            finish_run(
                run_id,
                "FAILED",
                perf_counter() - start,
                metrics,
                str(error)[:2000]
            )
        except Exception:
            logger.exception(
                "Impossible d'enregistrer l'echec du pipeline."
            )

        raise

    else:
        finish_run(
            run_id,
            "SUCCESS",
            perf_counter() - start,
            metrics
        )
