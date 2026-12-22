"""Conferência mínima depois do deploy: o executor enxerga o catálogo do ambiente. Troque pelas conferências do seu projeto."""
import sys

from pyspark.sql import SparkSession

catalogo = sys.argv[1]
spark = SparkSession.builder.getOrCreate()
schemas = [r[0] for r in spark.sql(f"SHOW SCHEMAS IN `{catalogo}`").collect() if r[0] != "information_schema"]
if not schemas:
    sys.exit(f"o executor não enxerga nenhum schema em {catalogo}")
print(f"{len(schemas)} schemas visíveis em {catalogo}")
