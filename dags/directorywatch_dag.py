"""Airflow DAG: crawl directories -> load NPPES on EMR -> match -> score -> publish.

Status: skeleton. Task wiring is final; operators are placeholders until the
EMR cluster and Postgres connection exist.
"""
from datetime import datetime

from airflow import DAG
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import PythonOperator


def _crawl_plannet(**_):
    from directorywatch.crawler.plannet import crawl  # noqa: F401  (endpoints list lives in config)


with DAG(
    dag_id="directorywatch_weekly",
    start_date=datetime(2026, 1, 1),
    schedule="@weekly",  # NPPES weekly incremental; monthly full file handled by a sibling DAG
    catchup=False,
    tags=["directorywatch"],
) as dag:
    crawl = PythonOperator(task_id="crawl_plannet_directories", python_callable=_crawl_plannet)
    load_nppes = EmptyOperator(task_id="emr_nppes_scd2")          # -> EmrAddStepsOperator(spark-submit nppes_scd2.py)
    merge = EmptyOperator(task_id="postgres_scd2_merge")          # -> SQLExecuteQueryOperator(sql/scd2_merge.sql)
    match = EmptyOperator(task_id="validate_and_match_listings")  # Luhn check + name/address match
    score = EmptyOperator(task_id="score_ghost_risk")
    publish = EmptyOperator(task_id="publish_review_queue")

    [crawl, load_nppes >> merge] >> match >> score >> publish
