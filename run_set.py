# Plot SET (°C) comfort band using the unified solver-based API.

from pythermalcomfort.models import set_tmp   # adjust if your version differs
from pmv_contours import plot_t_rh_chart
import matplotlib.pyplot as plt

def main():
    fig, ax = plot_t_rh_chart(
        set_tmp,
        metric="set",
        #thresholds=(23.0, 27.0),   # adjust per your references
        t_range=(16, 36),
        rh_range=(0, 100),
        rh_points=141,
        met=1.2, clo=0.5, vr=0.1, tr=None,
        limit_inputs=False,
        title="SET — Comfort Region (solver-based)",
        figsize=(7, 5), dpi=120,
        fill_color=None, line_color="black", line_style="--", alpha=0.6,
        save_path=None,            # e.g. "outputs/set_region.png"
    )
    plt.show()

if __name__ == "__main__":
    main()
