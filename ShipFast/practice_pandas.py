import pandas as pd

from shipfast.cleaning import read_shipments
from shipfast.parsing import parse_weight
from shipfast.parsing import parse_datetime



df = read_shipments("data/shipments.csv")
print("1) o'lcham (qator, ustun):", df.shape)
print(df.head(3))
print("ustunlar:", list(df.columns))


status = df["status"]
print("\n2) turi:", type(status).__name__)
print(status.value_counts().head(6))


clean_status = df["status"].str.strip().str.lower().str.replace("-", "_").str.replace(" ", "_")
print("\n3) tozalangandan keyin:")
print(clean_status.value_counts().head(6))


mask = df["shipment_id"].str.strip() == ""
print("\n4) id'si bo'sh qatorlar:", mask.sum())
print(df[mask].head(2)[["shipment_id", "status"]])
ok = df[~mask & (df["currency"].str.strip().str.upper() == "USD")]
print("id bor VA valyuta USD:", len(ok))


df["row"] = range(1, len(df) + 1)
print("\n5)", df[["row", "shipment_id"]].head(3))


def safe_weight(text):
    try:
        return parse_weight(text)
    except ValueError:
        return "ERROR"
df["w"] = df["weight_kg"].map(safe_weight)
print("\n6)", df[["weight_kg", "w"]].head(4))
print("parse qilib bo'lmagan og'irliklar:", (df["w"] == "ERROR").sum())


df["sid"] = df["shipment_id"].str.strip()
dups = df[df["sid"] == "SF-027404"][["row", "sid", "status", "updated_at"]]
print("\n7) bitta jo'natmaning versiyalari:\n", dups)
latest = (df.sort_values(["sid", "updated_at", "row"])
            .drop_duplicates(subset="sid", keep="last"))
print("oxirgi versiya:\n", latest[latest["sid"] == "SF-027404"][["row", "sid", "status", "updated_at"]])
print("jami qator:", len(df), "-> noyob id:", len(latest))


rejects = []
for rec in df.head(5).to_dict("records"):
    if rec["w"] == "ERROR":
        rejects.append({"row": rec["row"], "shipment_id": rec["sid"], "reason": "BAD_WEIGHT"})
rejects.append({"row": 99, "shipment_id": "SF-X", "reason": "DEMO"})
print("\n8)", pd.DataFrame(rejects, columns=["row", "shipment_id", "reason"]))


print("\n9)", df.groupby(df["carrier_code"].str.strip().str.upper()).size())


print((df["currency"].str.strip().str.upper() == "KZT").sum())


print(df["origin_city"].str.strip().str.casefold().value_counts().head(5))

def bad_dt(text):
    try:
        parse_datetime(text)
        return False
    except ValueError:
        return True

print(df["created_at"].map(bad_dt).sum())