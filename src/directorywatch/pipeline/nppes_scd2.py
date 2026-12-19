"""PySpark job: load an NPPES dissemination file into SCD Type 2 history.

Run on EMR via spark-submit:
    spark-submit nppes_scd2.py --nppes s3://bucket/nppes/npidata_pfile_20240101.csv \
        --file-date 2024-01-01 --jdbc-url jdbc:postgresql://host/dw

Status: written against the NPPES column layout, not yet run on a real file.
"""
from __future__ import annotations

import argparse

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

COLS = {
    "NPI": "npi",
    "Entity Type Code": "entity_type",
    "Provider Last Name (Legal Name)": "last",
    "Provider First Name": "first",
    "Provider Organization Name (Legal Business Name)": "org",
    "Healthcare Provider Taxonomy Code_1": "taxonomy_code",
    "Provider First Line Business Practice Location Address": "address_line",
    "Provider Business Practice Location Address City Name": "city",
    "Provider Business Practice Location Address State Name": "state",
    "Provider Business Practice Location Address Postal Code": "zip",
    "NPI Deactivation Date": "deactivation_date",
}
TRACKED = ["name", "taxonomy_code", "address_line", "city", "state", "zip5", "deactivation_date"]


def read_nppes(spark: SparkSession, path: str) -> DataFrame:
    df = spark.read.option("header", True).csv(path).select([F.col(f"`{k}`").alias(v) for k, v in COLS.items()])
    return (df
            .withColumn("name", F.coalesce(F.col("org"), F.concat_ws(" ", "first", "last")))
            .withColumn("zip5", F.substring("zip", 1, 5))
            .withColumn("deactivation_date", F.to_date("deactivation_date", "MM/dd/yyyy"))
            .withColumn("row_hash", F.sha2(F.concat_ws("|", *[F.coalesce(F.col(c).cast("string"), F.lit("")) for c in TRACKED]), 256))
            .drop("first", "last", "org", "zip"))


def scd2_changes(current: DataFrame, incoming: DataFrame, file_date: str, source: str) -> tuple[DataFrame, DataFrame]:
    """Return (npis_to_close, rows_to_insert)."""
    joined = incoming.alias("n").join(current.alias("c"), "npi", "left")
    changed = joined.where(F.col("c.row_hash").isNull() | (F.col("c.row_hash") != F.col("n.row_hash")))
    to_close = changed.where(F.col("c.row_hash").isNotNull()).select("npi")
    to_insert = (changed.select("npi", *[F.col(f"n.{c}") for c in ["entity_type", *TRACKED, "row_hash"]])
                 .withColumn("valid_from", F.lit(file_date).cast("date"))
                 .withColumn("source_file", F.lit(source)))
    return to_close, to_insert


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nppes", required=True)
    ap.add_argument("--file-date", required=True)
    ap.add_argument("--jdbc-url", required=True)
    a = ap.parse_args()

    spark = SparkSession.builder.appName("nppes_scd2").getOrCreate()
    jdbc = {"url": a.jdbc_url, "driver": "org.postgresql.Driver"}
    current = (spark.read.format("jdbc").options(**jdbc)
               .option("query", "SELECT npi, row_hash FROM dim_provider_history WHERE is_current").load())
    to_close, to_insert = scd2_changes(current, read_nppes(spark, a.nppes), a.file_date, a.nppes)

    # Stage, then close + insert in one transaction on the Postgres side.
    to_close.write.format("jdbc").options(**jdbc).option("dbtable", "stg_provider_close").mode("overwrite").save()
    to_insert.write.format("jdbc").options(**jdbc).option("dbtable", "stg_provider_insert").mode("overwrite").save()
    # The Airflow task then runs sql/scd2_merge.sql (UPDATE ... SET valid_to, is_current=false; INSERT ...).


if __name__ == "__main__":
    main()
