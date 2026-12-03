# === Combined Snow Quality Score ===

# Identify the snow measurements
fresh_col = df.columns[5]  # Daily change in snow depth

# 1. SLR score (40%)
df["SLR_score"] = (df["SLR"] / 20 * 100).clip(0, 100)

# 2. Total snow depth score (30%)
df["depth_score"] = (
    df[snwd_col] / 40 * 100
).clip(0, 100)

# 3. Fresh snowfall score (30%)
df["fresh_score"] = (
    df[fresh_col].clip(lower=0) / 12 * 100
).clip(0, 100)

# 4. Calculate the combined score
df["quality_score"] = (
    0.40 * df["SLR_score"] +
    0.30 * df["depth_score"] +
    0.30 * df["fresh_score"]
)

# Do not score stations with missing measurements
required = ["SLR", snwd_col, fresh_col]
df.loc[df[required].isna().any(axis=1), "quality_score"] = np.nan

# 5. Classify overall snow conditions
def classify_quality(score):
    if pd.isna(score):
        return "No data"
    elif score >= 75:
        return "Excellent"
    elif score >= 55:
        return "Good"
    elif score >= 35:
        return "Average"
    else:
        return "Poor"

df["quality_rating"] = df["quality_score"].apply(classify_quality)

# 6. Display results, highest score first
results = df[
    [name_col, "SLR", snwd_col, fresh_col,
     "quality_score", "quality_rating"]
].sort_values("quality_score", ascending=False)

print(results.head(15).to_string(index=False))

# 7. Save results
df.to_csv("colorado_snow_quality.csv", index=False)
