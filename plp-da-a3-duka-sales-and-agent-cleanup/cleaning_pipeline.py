"""Reusable cleaning pipeline for the mobile-money agent transaction extract."""
import numpy as np
import pandas as pd


def clean_agent_data(txns, agents):
    """Audit, standardise, clean and enrich transactions.

    Parameters
    ----------
    txns : pandas.DataFrame
        Raw transaction extract containing txn_id, agent_id, txn_type, amount,
        and txn_date.
    agents : pandas.DataFrame
        Agent register containing unique agent_id, county and onboarded.

    Returns
    -------
    tuple[pandas.DataFrame, list[dict]]
        Cleaned transaction data and an auditable list of cleaning actions.
    """
    log = []
    audit = []
    raw = txns.copy()
    out = txns.copy()

    def record(issue, dimension, column, count, action):
        audit.append({"issue": issue, "dimension": dimension,
                      "column": column, "rows_affected": int(count)})
        log.append({"step": issue, "dimension": dimension,
                    "column": column, "rows_affected": int(count),
                    "action": action})

    # Uniqueness: transaction IDs are the business key; retain first occurrence.
    dup_mask = out.duplicated(subset=["txn_id"], keep="first")
    record("Duplicate transaction IDs", "Uniqueness", "txn_id",
           dup_mask.sum(), "Kept the first row for each txn_id.")
    out = out.loc[~dup_mask].copy()

    # Consistency: normalise whitespace/case to the two allowed categories.
    raw_type = out["txn_type"].astype("string")
    norm_type = raw_type.str.strip().str.lower()
    type_map = {"deposit": "Deposit", "withdrawal": "Withdrawal"}
    invalid_type = norm_type.isna() | ~norm_type.isin(type_map)
    changed_type = (raw_type != norm_type).fillna(False) | (
        norm_type.map(type_map).astype("string") != raw_type
    ).fillna(False)
    record("Transaction type inconsistent casing/spacing",
           "Consistency", "txn_type", changed_type.sum(),
           "Trimmed whitespace and mapped case-insensitive values to Deposit or Withdrawal.")
    if invalid_type.any():
        record("Unrecognised transaction type", "Validity", "txn_type",
               invalid_type.sum(), "Excluded rows with no valid transaction type.")
        out = out.loc[~invalid_type].copy()
        norm_type = out["txn_type"].astype("string").str.strip().str.lower()
    out["txn_type"] = norm_type.map(type_map)

    # Validity: amount parsing; default pandas NA parsing catches N/A as missing.
    amount_text = out["amount"].astype("string").str.replace(",", "", regex=False).str.strip()
    amount_num = pd.to_numeric(amount_text, errors="coerce")
    missing_raw = out["amount"].isna()
    invalid_raw = (~missing_raw) & amount_num.isna()
    record("Missing amount", "Completeness", "amount", missing_raw.sum(),
           "Flagged missing amounts and median-imputed after excluding invalids.")
    record("Non-numeric amount", "Validity", "amount", invalid_raw.sum(),
           "Converted invalid strings to missing, then median-imputed.")
    out["amount"] = amount_num.astype(float)
    out["amount_imputed"] = out["amount"].isna()
    median_amount = out["amount"].median()
    out["amount"] = out["amount"].fillna(median_amount)

    # Validity: accept ISO and slash-separated dates; coerce any unparseable values.
    original_dates = out["txn_date"].astype("string").str.strip()
    slash_dates = original_dates.str.contains("/", na=False)
    record("Non-ISO date separators", "Validity", "txn_date", slash_dates.sum(),
           "Replaced slash separators with hyphens before parsing.")
    date_text = original_dates.str.replace("/", "-", regex=False)
    parsed_date = pd.to_datetime(date_text, format="%Y-%m-%d", errors="coerce")
    bad_dates = parsed_date.isna()
    record("Unparseable transaction dates", "Validity", "txn_date", bad_dates.sum(),
           "Excluded rows only if the normalised date still could not be parsed.")
    out["txn_date"] = parsed_date
    if bad_dates.any():
        out = out.loc[~bad_dates].copy()

    # Outlier flag: IQR fences computed on numeric amounts before imputation is
    # preferable; here imputed values are median and cannot create high outliers.
    q1, q3 = out["amount"].quantile([0.25, 0.75])
    iqr = q3 - q1
    lower_fence, upper_fence = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    out["is_outlier"] = (out["amount"] < lower_fence) | (out["amount"] > upper_fence)
    record("IQR outlier flags", "Accuracy", "amount", out["is_outlier"].sum(),
           f"Flagged values outside [{lower_fence:.2f}, {upper_fence:.2f}]; retained for investigation.")

    # Merge: left join preserves all valid transactions; unknown agents remain explicit.
    agent_lookup = agents[["agent_id", "county"]].drop_duplicates("agent_id")
    before_merge = len(out)
    out = out.merge(agent_lookup, on="agent_id", how="left", validate="many_to_one",
                    indicator=True)
    unknown = out["_merge"].eq("left_only")
    record("Transactions with unknown agent IDs", "Referential integrity",
           "agent_id", unknown.sum(),
           "Used a left join to preserve transactions; county remains missing for unknown agents.")
    out = out.drop(columns="_merge")
    out["txn_date"] = pd.to_datetime(out["txn_date"]).dt.strftime("%Y-%m-%d")
    out = out.reset_index(drop=True)

    # Attach compact metadata useful to callers without changing required return shape.
    out.attrs["audit_table"] = audit
    out.attrs["merge_input_rows"] = before_merge
    out.attrs["unknown_agent_rows"] = int(unknown.sum())
    out.attrs["iqr_fences"] = (float(lower_fence), float(upper_fence))
    return out, log
