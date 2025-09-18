from pythermalcomfort.models import pmv_ppd_iso  
from pmv_contours import plot_t_rh_chart
import matplotlib.pyplot as plt

def main():
   
    fig, ax = plot_t_rh_chart(
        pmv_ppd_iso,
        metric="pmv",

        
        t_range=(20, 40),
        rh_range=(0, 100),
        rh_points=801,               
        bracket_scan_points=1000,    


        met=1.2, clo=0.5, vr=0.1, tr=None,
        limit_inputs=False,

        
        title="PMV (ISO 7730) — Comfort Region (solver-based)",
        figsize=(7, 5), dpi=120,

        fill_color=None,           
        line_color="black",
        line_style="-",           
        alpha=0.6,

        save_path=None,            
    )
    plt.show()

if __name__ == "__main__":
    main()
