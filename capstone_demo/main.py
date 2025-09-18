import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib import pyplot as plt
from numpy import polyfit

#from hss import hss_world_rugby
from plots import hss_world_rugby
from pythermalcomfort.models import pmv_ppd

# inputs
v = 1.5
tg_delta = 8

thresholds = [0, 100, 150, 200, 250, 300]
risk_name = ['Low', 'Moderate', 'High', 'Very High', 'Extreme']
colors = ["#0096FF", "#72c66e", "#f6ee54", "#fabd57", "#ee4d55"]

results = []
for t in np.arange(15, 45., .1):
    for rh in range(0, 101, 1):
        try:
            result = hss_world_rugby(tdb=t, rh=rh, v=v, tg=t+tg_delta)
            results.append({
                "t": t,
                "rh": rh,
                "hss": result,
            })
        except ZeroDivisionError as e:
            print(f"Error for t={t}, rh={rh}: {e}")
            continue

df = pd.DataFrame(results)
df["hss_bin"] = pd.cut(
    df["hss"],
    bins=thresholds,
    labels=risk_name,
)
df["hss_bin_value"] = df["hss_bin"].cat.codes
df_pivot = df.pivot(index="rh", columns="t", values="hss_bin_value")
df_pivot.sort_index(ascending=False, inplace=True)

sns.heatmap(df_pivot, cmap="YlOrRd")
plt.tight_layout()
plt.show()

# # ---------

# from pythermalcomfort.models import pmv_ppd_iso
# from pythermalcomfort.models import set_tmp

thresholds = [-10, -5, 0, 5, 10, 15, 30]
risk_name = ['Very Cold', 'Cold', 'Neutral', 'Warm', 'Hot']
#
# thresholds = [-100, -1.5, -0.5, 0.5, 1.5, 2.5, 100]
# risk_name = ['Very Cold', 'Cold', 'Neutral', 'Warm', 'Hot', 'Very Hot']
# colors = ["#0096FF", "#72c66e", "#f6ee54", "#fabd57", "#ee4d55", "#ff0000"]
#
# results = []
# for t in np.arange(10, 36., .1):
#     for rh in range(0, 101, 1):
#         try:
#             result = pmv_ppd(tdb=t, tr=t, rh=rh, vr=0.1, met=1.2, clo=0.5, limit_inputs=False)
#             results.append({
#                 "t": t,
#                 "rh": rh,
#                 "pmv": result['pmv'],
#             })
#         except ZeroDivisionError as e:
#             print(f"Error for t={t}, rh={rh}: {e}")
#             continue
#
# df = pd.DataFrame(results)
# df["pmv_bin"] = pd.cut(
#     df["pmv"],
#     bins=thresholds,
#     labels=risk_name,
# )
# df["pmv_bin_value"] = df["pmv_bin"].cat.codes
# df_pivot = df.pivot(index="rh", columns="t", values="pmv_bin_value")
# df_pivot.sort_index(ascending=False, inplace=True)
#
# sns.heatmap(df_pivot, cmap="rainbow")
# plt.tight_layout()
# plt.show()
#
# # ---------

results = []
for ix, row in df_pivot.iterrows():
    diff = row[row.diff() == 1]
    temps = diff.index.tolist()
    risks = diff.values.tolist()
    print(ix, temps, risks)
    for risk, temp in zip(risks, temps):
        result = {
            "t": temp,
            "rh": ix,
            "risk": risk,
        }
        results.append(result)
df_risk = pd.DataFrame(results)

f, ax = plt.subplots()
y_before = 0
for ix, risk in enumerate(df_risk["risk"].unique()):
    data = df_risk[df_risk["risk"] == risk]
    data.drop_duplicates("t", inplace=True)
    x = np.linspace(0, 100, num=100)
    z = polyfit(data.t.values, data.rh.values, 3)
    y = np.polyval(z, x)
    ax.fill_between(x, y_before, y, alpha=0.9, color=colors[ix])
    y_before = y
    plt.plot(x, y, label=risk, color=colors[ix], linewidth=2)

ax.fill_between(x, y_before, 100, alpha=0.9, color= "#ee4d55")
ax.set(xlabel="Temperature (°C)", ylabel="Relative Humidity (%)", xlim=(15, 45), ylim=(0, 100))
sns.despine()
plt.title(f"v_{v}_tg_{tg_delta}")
plt.tight_layout()
plt.savefig(f"hss_risk_world_rugby_v_{v}_tg_{tg_delta}.png", dpi=300)
plt.show()
