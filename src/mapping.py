from src.db import get_connection


def build_result_table():
    with get_connection() as con:
        con.execute(
            """
            CREATE OR REPLACE TABLE result AS
            WITH scaled AS (
                SELECT model, confidence_level, n_obs, exceptions, exception_rate, p_kupiec, p_chris, p_cc, kupiec_stat, chris_stat, cc_stat,
                    CAST(CEIL(exceptions * 250.0 / NULLIF(n_obs, 0)) AS INTEGER) AS exc_250
                FROM backtest_stats
            )
            SELECT s.model, s.confidence_level, s.n_obs, s.exceptions, s.exception_rate, s.p_kupiec, s.p_chris, s.p_cc, s.kupiec_stat, s.chris_stat, s.cc_stat, s.exc_250,
                z.zone, CURRENT_TIMESTAMP AS created_at
            FROM scaled s
            JOIN basel_zones z
                ON s.exc_250 BETWEEN z.min_exc AND z.max_exc
            ORDER BY s.model, s.confidence_level;
            """
        )
        print("[DEBUG] successfully built result table in db")


if __name__ == "__main__":
    build_result_table()