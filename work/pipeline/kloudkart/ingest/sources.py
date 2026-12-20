"""Read the raw exports with explicit schemas and map both eras of each
source onto one curated vocabulary. Built-in functions only.

Which file belongs to which contract is decided by its footer, not by its
folder name or a hard-coded date, so an export in an unexpected shape cannot
be read under the wrong schema.
"""
from __future__ import annotations

import datetime as dt
import glob
import os

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from . import contracts, schemas

ACCRA = "Africa/Accra"   # promotions and naive timestamps are Accra wall-clock (UTC+0, no DST)

EVENT_TYPES = {  # raw value -> curated value
    "page_view": "view", "view": "view",
    "search": "search",
    "cart_add": "cart_add", "add_to_cart": "cart_add",
    "wishlist": "wishlist",
    "purchase": "purchase",
}

# ----------------------------------------------------------------- file lists
def _month_bounds(month: str) -> tuple[dt.date, dt.date]:
    y, m = map(int, month.split("-"))
    start = dt.date(y, m, 1)
    end = dt.date(y + (m == 12), m % 12 + 1, 1)
    return start, end


def click_dirs(root: str, month: str | None, late_days: int) -> list[str]:
    """Arrival folders that can hold events whose event time is in `month`."""
    base = os.path.join(root, "clickstream")
    dirs = sorted(glob.glob(os.path.join(base, "year=*", "month=*"))
                  + glob.glob(os.path.join(base, "ingest_date=*")))
    if month is None:
        return dirs
    start, end = _month_bounds(month)
    last_arrival = end + dt.timedelta(days=late_days)
    keep = []
    for d in dirs:
        name = d[len(base) + 1:]
        if name.startswith("ingest_date="):
            day = dt.date.fromisoformat(name.split("=")[1])
            if start <= day < last_arrival:
                keep.append(d)
        else:  # year=YYYY/month=MM, one folder per arrival month
            y = int(name[5:9])
            m = int(name.split("month=")[1])
            first = dt.date(y, m, 1)
            if start <= first < last_arrival:
                keep.append(d)
    return keep


def order_dirs(root: str, month: str | None) -> list[str]:
    """Export folders that can hold lines for orders placed in `month`: any
    export dated after the month began (re-exports can come weeks later)."""
    dirs = sorted(glob.glob(os.path.join(root, "orders", "export_date=*")))
    if month is None:
        return dirs
    start, _ = _month_bounds(month)
    return [d for d in dirs if dt.date.fromisoformat(d.rsplit("=", 1)[1]) > start]


def classify(files: list[str], families: list[str]) -> dict[str, list[str]]:
    """Assign each file to the one contract its footer matches; any file that
    matches none stops the run (contracts.ContractViolation)."""
    out = {f: [] for f in families}
    unmatched = []
    for f in files:
        got = [(n, str(t)) for n, t in contracts._footer(f)[1]]
        got_d = dict(got)
        for fam in families:
            want = contracts.CONTRACTS[fam]
            if all(got_d.get(c) == t for c, t in want):
                out[fam].append(f)
                break
        else:
            unmatched.append(f)
    if unmatched:
        # Report against the closest contract, column by column.
        best = {}
        for f in unmatched:
            got_d = dict(contracts._footer(f)[1])
            fam = max(families, key=lambda fm: sum(got_d.get(c) == t
                                                   for c, t in contracts.CONTRACTS[fm]))
            best.setdefault(fam, []).append(f)
        for fam, fs in best.items():
            contracts.check(fam, fs)          # raises with the details
    for fam, fs in out.items():
        if fs:
            contracts.check(fam, fs)          # records ignored extra columns
    return out


# ------------------------------------------------------------------- readers
def _read(spark: SparkSession, schema, files: list[str]) -> DataFrame:
    if not files:
        return spark.createDataFrame([], schema).withColumn("source_file", F.lit(None).cast("string"))
    return (spark.read.schema(schema).parquet(*files)
            .withColumn("source_file", F.col("_metadata.file_path")))


def _accra_to_utc(col):
    """Naive Accra wall-clock -> UTC instant. Accra is UTC+0 with no DST, so
    this is the identity today; it is written out so nobody has to know that."""
    return F.to_utc_timestamp(col.cast("timestamp"), ACCRA)


def _event_type(col):
    m = F.create_map([F.lit(x) for kv in EVENT_TYPES.items() for x in kv])
    return m[col]


def _tag_ids(df: DataFrame, tag: str, cols: list[str]) -> DataFrame:
    """Volume tests stack independent generator copies whose ids collide; ids of
    every copy after the first get a prefix (and customers an offset)."""
    if not tag:
        return df
    for c in cols:
        df = df.withColumn(c, F.concat(F.lit(tag), F.col(c)))
    return df.withColumn("customer_id", F.col("customer_id") + F.lit(int(tag[1:-1]) * 10**9))


def roots(data_root: str) -> list[str]:
    """KK_DATA_ROOT may list several copies (comma-separated) for volume tests."""
    return [r for r in data_root.split(",") if r]


def read_events(spark: SparkSession, root: str, month: str | None, late_days: int):
    """Raw clickstream rows in the curated vocabulary, before de-duplication.
    Returns (dataframe, contract summaries)."""
    parts, fam = [], {"click_legacy": [], "click_platform": []}
    for i, r in enumerate(roots(root)):
        df, f = _read_events_one(spark, r, month, late_days)
        parts.append(_tag_ids(df, f"r{i}-" if i else "", ["event_id", "session_id", "order_id"]))
        for k in fam:
            fam[k] += f[k]
    out = parts[0]
    for p in parts[1:]:
        out = out.unionByName(p)
    return out, fam


def _read_events_one(spark: SparkSession, root: str, month: str | None, late_days: int):
    files = contracts.parquet_files(click_dirs(root, month, late_days))
    fam = classify(files, ["click_legacy", "click_platform"])
    leg = _read(spark, schemas.CLICK_LEGACY, fam["click_legacy"]).select(
        "event_id", "session_id", "customer_id", "product_id",
        F.col("event_type").alias("raw_event_type"),
        _accra_to_utc(F.col("event_ts")).alias("event_ts"),
        F.round(F.col("price_ghs"), 2).cast("decimal(12,2)").alias("price_ghs"),
        "device", "city", "referrer", "order_id",
        F.lit(None).cast("string").alias("app_version"),
        F.lit("legacy").alias("source_system"), "source_file")
    plat = _read(spark, schemas.CLICK_PLATFORM, fam["click_platform"]).select(
        "event_id", "session_id",
        F.when(F.col("customer_id") != 0, F.col("customer_id")).alias("customer_id"),
        "product_id",
        F.col("event_type").alias("raw_event_type"),
        F.col("event_ts"),
        (F.col("price_pesewas").cast("decimal(14,0)") / 100).cast("decimal(12,2)").alias("price_ghs"),
        "device", "city", "referrer", "order_id", "app_version",
        F.lit("platform").alias("source_system"), "source_file")
    df = leg.unionByName(plat).withColumn("event_type", _event_type(F.col("raw_event_type")))
    if month is not None:
        start, end = _month_bounds(month)
        df = df.where((F.col("event_ts") >= F.lit(f"{start} 00:00:00").cast("timestamp"))
                      & (F.col("event_ts") < F.lit(f"{end} 00:00:00").cast("timestamp")))
    return df, fam


def read_order_lines(spark: SparkSession, root: str, month: str | None):
    """Raw order lines in the curated vocabulary, before de-duplication and
    before the gateway correction. Folder pruning only (see order_dirs)."""
    parts, fam = [], {"orders_legacy": [], "orders_platform": []}
    for i, r in enumerate(roots(root)):
        df, f = _read_order_lines_one(spark, r, month)
        parts.append(_tag_ids(df, f"r{i}-" if i else "", ["order_id"]))
        for k in fam:
            fam[k] += f[k]
    out = parts[0]
    for p in parts[1:]:
        out = out.unionByName(p)
    return out, fam


def _read_order_lines_one(spark: SparkSession, root: str, month: str | None):
    files = contracts.parquet_files(order_dirs(root, month))
    fam = classify(files, ["orders_legacy", "orders_platform"])
    cols = ["order_id", "line_no", "product_id", "quantity", "unit_price_ghs",
            "discount_ghs", "promo_code", "channel", "city", "status"]
    leg = _read(spark, schemas.ORDERS_LEGACY, fam["orders_legacy"]).select(
        *cols, F.col("customer_id").cast("bigint").alias("customer_id"),
        F.col("customer_id").cast("string").alias("raw_customer_id"),
        "order_ts", "exported_at", "source_file")
    plat = _read(spark, schemas.ORDERS_PLATFORM, fam["orders_platform"]).select(
        *cols,
        F.regexp_extract("customer_id", r"^C(\d{7,})$", 1).cast("bigint").alias("customer_id"),
        F.col("customer_id").alias("raw_customer_id"),
        "order_ts", "exported_at", "source_file")
    df = (leg.unionByName(plat)
          .withColumn("order_ts_recorded", _accra_to_utc(F.col("order_ts"))).drop("order_ts")
          .withColumn("exported_at", _accra_to_utc(F.col("exported_at")))
          .withColumn("export_date", F.to_date(F.regexp_extract(
              "source_file", r"export_date=(\d{4}-\d{2}-\d{2})", 1))))
    # No month filter here: the order time is only final after the gateway
    # correction (curate.py), which can move a line across a month boundary.
    return df, fam


def read_products(spark: SparkSession, root: str) -> DataFrame:
    root = roots(root)[0]   # reference data comes from the first copy
    return spark.read.schema(schemas.PRODUCTS).parquet(os.path.join(root, "reference", "products.parquet"))


def read_promotions(spark: SparkSession, root: str) -> DataFrame:
    root = roots(root)[0]
    raw = (spark.read.schema(schemas.PROMOTIONS_CSV).option("header", True)
           .option("mode", "FAILFAST").csv(os.path.join(root, "reference", "promotions.csv")))
    return raw.select(
        F.trim("promo_code").alias("promo_code"), "promo_name",
        F.trim("category").alias("category"),
        F.col("hero_product_id").cast("int").alias("hero_product_id"),
        F.col("discount_pct").cast("int").alias("discount_pct"),
        _accra_to_utc(F.to_timestamp("starts_at_local", "yyyy-MM-dd HH:mm")).alias("starts_at"),
        _accra_to_utc(F.to_timestamp("ends_at_local", "yyyy-MM-dd HH:mm")).alias("ends_at"))


def read_corrections_csv(spark: SparkSession, path: str) -> DataFrame:
    raw = (spark.read.schema(schemas.CORRECTIONS_CSV).option("header", True)
           .option("mode", "FAILFAST").csv(path))
    return raw.select(
        F.trim("order_id").alias("order_id"),
        F.col("line_no").cast("int").alias("line_no"),
        F.col("correct_discount_ghs").cast("decimal(12,2)").alias("correct_discount_ghs"),
        F.trim("reason").alias("reason"),
        F.to_date("raised_on").alias("raised_on"),
        F.col("line_no").alias("raw_line_no"),
        F.col("correct_discount_ghs").alias("raw_amount"),
        F.lit(path).alias("source_file"))
