"""
Fiber-Reinforced Concrete Pavement Design
Simplified method — Altoubat, Roesler, Lange & Rieder (2008)
Construction and Building Materials 22, 384-393
"""

import math
import streamlit as st
import pandas as pd

# ── page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FRC Pavement Design",
    page_icon="🏗️",
    layout="wide",
)

# ── minimal CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; }
    .result-box {
        background:#f0f4f8; border-left:4px solid #2c5f8a;
        padding:0.6rem 1rem; border-radius:4px; margin:0.4rem 0;
    }
    .ok   { border-left-color:#2e7d32; background:#f1f8f1; }
    .warn { border-left-color:#c62828; background:#fdf1f1; }
    .section-title {
        font-size:1rem; font-weight:700; color:#2c5f8a;
        border-bottom:2px solid #2c5f8a; padding-bottom:2px; margin-top:1rem;
    }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def result(label, value, unit="", fmt=".3f", ok=None):
    css = "" if ok is None else ("ok" if ok else "warn")
    val_str = f"{value:{fmt}}" if isinstance(value, (int, float)) else str(value)
    st.markdown(
        f'<div class="result-box {css}"><b>{label}:</b> '
        f'<span style="font-size:1.05em">{val_str}</span> {unit}</div>',
        unsafe_allow_html=True,
    )

def pca_allowable(SR):
    """PCA fatigue curve — allowable load repetitions given stress ratio SR."""
    if SR < 0.45:
        return float("inf")
    elif SR <= 0.55:
        return 10 ** (11.737 - 12.077 * SR)
    else:
        denom = SR - 0.4325
        if denom <= 0:
            return 0.0
        return 10 ** (3.268 - 0.0112 / denom)

def westergaard_edge(P_kN, h_m, E_MPa, mu, k_MPa_m, a_m):
    """
    Edge tensile stress (MPa) — Westergaard formula.
    P  : wheel load (kN)
    h  : slab thickness (m)
    E  : elastic modulus (MPa)
    mu : Poisson's ratio
    k  : modulus of subgrade reaction (MPa/m)
    a  : equivalent load contact radius (m)
    """
    l = (E_MPa * h_m**3 / (12 * (1 - mu**2) * k_MPa_m)) ** 0.25
    if a_m <= 0 or l <= 0:
        return 0.0
    sigma = (0.572 * P_kN / h_m**2) * (
        4 * math.log10(l / a_m) + math.log10(a_m) - 0.359
    )          # result in kPa  (P[kN], h[m] → kN/m² = kPa)
    return sigma / 1000   # → MPa

# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR — navigation
# ══════════════════════════════════════════════════════════════════════════════
st.sidebar.title("🏗️ FRC Pavement Design")
st.sidebar.caption("Altoubat et al. (2008)")
page = st.sidebar.radio(
    "Section",
    ["📋 Overview",
     "🧪 Beam Test (Re,3)",
     "📐 Effective MOR",
     "📏 Thickness Design",
     "✅ Full Report"],
)
st.sidebar.markdown("---")
st.sidebar.info(
    "**Valid range:** fiber volume < 0.5 %  \n"
    "Re,3 between **20 % and 50 %**"
)

# ══════════════════════════════════════════════════════════════════════════════
# SHARED STATE — use session_state so values flow between pages
# ══════════════════════════════════════════════════════════════════════════════
defaults = dict(
    # beam geometry
    L_mm=450.0, b_mm=150.0, h_beam_mm=150.0,
    MOR_plain=4.73,
    # beam specimens (list of T values)
    T_vals=[7.80, 8.10, 7.50, 8.40, 7.95],
    # thickness design
    E_MPa=28000.0, mu=0.15, k=54.0,
    P_kN=80.0, N_design=500000.0, a_m=0.15, h_slab_m=0.22,
)
for k_, v_ in defaults.items():
    if k_ not in st.session_state:
        st.session_state[k_] = v_

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 0 — OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
if page == "📋 Overview":
    st.title("Fiber-Reinforced Concrete Pavement Design")
    st.subheader("Simplified method — Altoubat, Roesler, Lange & Rieder (2008)")

    st.markdown("""
    This tool implements the **effective flexural strength approach** for designing
    fiber-reinforced concrete (FRC) pavements proposed in:

    > Altoubat S.A., Roesler J.R., Lange D.A., Rieder K.-A. (2008).
    > *Simplified method for concrete pavement design with discrete structural fibers.*
    > Construction and Building Materials **22**, 384–393.

    ---
    ### Method in 6 steps

    | # | Step | Sheet |
    |---|------|-------|
    | 1 | Measure plain concrete MOR (ASTM C78) | Beam Test |
    | 2 | Run ASTM C1609 beam tests → get toughness area T | Beam Test |
    | 3 | Calculate fe,3 and Re,3 | Beam Test |
    | 4 | Compute effective MOR' = MOR · (1 + Re,3/100) | Effective MOR |
    | 5 | Use MOR' in Westergaard + PCA fatigue design | Thickness Design |
    | 6 | Verify: CF ≤ 100 % | Thickness Design |

    ---
    ### Key equation

    $$MOR' = MOR \\cdot \\left(1 + \\frac{R_{e,3}}{100}\\right)$$

    where **Re,3** (%) is the equivalent flexural strength ratio obtained from
    the ASTM C1609 beam test at 3 mm midspan deflection.

    ---
    ⚠️ **Applicability:** fiber volume fractions < 0.5 % producing Re,3 between 20 % and 50 %.
    """)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — BEAM TEST
# ══════════════════════════════════════════════════════════════════════════════
elif page == "🧪 Beam Test (Re,3)":
    st.title("Beam Test — Equivalent Flexural Strength")
    st.caption("ASTM C1609 — third-point loading")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<div class="section-title">Beam geometry</div>',
                    unsafe_allow_html=True)
        L   = st.number_input("Span L (mm)", value=st.session_state.L_mm,
                               min_value=1.0, step=10.0)
        b   = st.number_input("Width b (mm)", value=st.session_state.b_mm,
                               min_value=1.0, step=10.0)
        hb  = st.number_input("Depth h (mm)", value=st.session_state.h_beam_mm,
                               min_value=1.0, step=10.0)
        MOR = st.number_input("Plain concrete MOR (MPa) — ASTM C78",
                               value=st.session_state.MOR_plain,
                               min_value=0.1, step=0.01, format="%.3f")
        st.session_state.update(L_mm=L, b_mm=b, h_beam_mm=hb, MOR_plain=MOR)

    with col2:
        st.markdown('<div class="section-title">Specimen results</div>',
                    unsafe_allow_html=True)
        st.caption("Enter toughness area T [N·m] for each specimen "
                   "(area under load-deflection curve to δ = 3 mm)")

        n_spec = st.number_input("Number of specimens", min_value=1,
                                  max_value=15, value=len(st.session_state.T_vals),
                                  step=1)
        # resize list
        T_vals = st.session_state.T_vals
        while len(T_vals) < n_spec:
            T_vals.append(T_vals[-1] if T_vals else 8.0)
        T_vals = T_vals[:n_spec]

        new_T = []
        for i in range(n_spec):
            t = st.number_input(f"T — specimen {i+1} (N·m)",
                                 value=float(T_vals[i]),
                                 min_value=0.0, step=0.01,
                                 format="%.3f",
                                 key=f"T_{i}")
            new_T.append(t)
        st.session_state.T_vals = new_T

    # ── calculations ──────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown('<div class="section-title">Results</div>',
                unsafe_allow_html=True)

    if MOR <= 0:
        st.error("MOR must be > 0.")
        st.stop()

    fe3_list = [1000 * T * L / (3 * b * hb**2) for T in new_T]
    Re3_list = [fe3 / MOR * 100 for fe3 in fe3_list]

    df = pd.DataFrame({
        "Specimen": [f"S{i+1}" for i in range(n_spec)],
        "T  (N·m)": [f"{t:.3f}" for t in new_T],
        "fe,3  (MPa)": [f"{f:.3f}" for f in fe3_list],
        "Re,3  (%)": [f"{r:.1f}" for r in Re3_list],
    })
    st.dataframe(df, use_container_width=True, hide_index=True)

    mean_fe3 = sum(fe3_list) / n_spec
    mean_Re3 = sum(Re3_list) / n_spec
    std_Re3  = (sum((x - mean_Re3)**2 for x in Re3_list) / max(n_spec-1, 1)) ** 0.5
    des_Re3  = mean_Re3 - std_Re3

    c1, c2, c3 = st.columns(3)
    with c1:
        result("Mean fe,3", mean_fe3, "MPa")
        result("Std dev fe,3",
               (sum((x-mean_fe3)**2 for x in fe3_list)/max(n_spec-1,1))**0.5,
               "MPa")
    with c2:
        result("Mean Re,3", mean_Re3, "%", fmt=".1f")
        result("Std dev Re,3", std_Re3, "%", fmt=".1f")
    with c3:
        valid = 20 <= des_Re3 <= 50
        result("Design Re,3  (mean − σ)", des_Re3, "%", fmt=".1f",
               ok=valid)
        if not valid:
            st.warning("⚠️ Re,3 outside recommended range 20 %–50 %.")
        else:
            st.success("✔ Re,3 within valid range.")

    # store for downstream pages
    st.session_state["Re3_design"] = des_Re3
    st.session_state["MOR_plain"]  = MOR

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — EFFECTIVE MOR
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📐 Effective MOR":
    st.title("Effective Modulus of Rupture")
    st.latex(r"MOR' = MOR \cdot \left(1 + \frac{R_{e,3}}{100}\right)")

    col1, col2 = st.columns(2)
    with col1:
        MOR = st.number_input("Plain concrete MOR (MPa)",
                               value=st.session_state.MOR_plain,
                               min_value=0.1, step=0.01, format="%.3f")
        Re3 = st.number_input("Design Re,3 (%)",
                               value=float(st.session_state.get("Re3_design", 30.0)),
                               min_value=0.0, max_value=100.0,
                               step=0.1, format="%.1f")
        st.session_state.MOR_plain = MOR
        st.session_state["Re3_design"] = Re3

    MOR_eff = MOR * (1 + Re3 / 100)
    st.session_state["MOR_eff"] = MOR_eff

    with col2:
        st.markdown('<div class="section-title">Results</div>',
                    unsafe_allow_html=True)
        result("MOR (plain concrete)", MOR, "MPa")
        result("Re,3 (design value)", Re3, "%", fmt=".1f")
        result("MOR increase", MOR * Re3 / 100, "MPa")
        valid_range = 20 <= Re3 <= 50
        result("Effective MOR'", MOR_eff, "MPa",
               ok=valid_range)
        if not valid_range:
            st.warning("⚠️ Re,3 outside recommended range 20 %–50 %.")

    st.markdown("---")
    st.markdown('<div class="section-title">Sensitivity table</div>',
                unsafe_allow_html=True)
    rows = []
    for rv in [0, 10, 20, 25, 30, 35, 40, 45, 50, 60]:
        mp = MOR * (1 + rv / 100)
        red = max(0, 1 - (1 / (1 + rv/100)) ** (1/3))
        rows.append({
            "Re,3 (%)": rv,
            "MOR' (MPa)": f"{mp:.3f}",
            "Approx. thickness reduction": f"{red:.1%}",
            "Valid?": "✔" if 20 <= rv <= 50 else ("—" if rv < 20 else "⚠"),
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — THICKNESS DESIGN
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📏 Thickness Design":
    st.title("Thickness Design — Westergaard + PCA Fatigue")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<div class="section-title">Material properties</div>',
                    unsafe_allow_html=True)
        MOR_eff = st.number_input(
            "Effective MOR' (MPa) — from Effective MOR page",
            value=float(st.session_state.get("MOR_eff",
                        st.session_state.MOR_plain * (1 + st.session_state.get("Re3_design", 30)/100))),
            min_value=0.1, step=0.01, format="%.3f")
        E   = st.number_input("Elastic modulus E (MPa)", value=st.session_state.E_MPa,
                               min_value=1000.0, step=500.0)
        mu  = st.number_input("Poisson's ratio μ", value=st.session_state.mu,
                               min_value=0.0, max_value=0.5, step=0.01)
        k   = st.number_input("Subgrade reaction k (MPa/m)", value=st.session_state.k,
                               min_value=1.0, step=1.0)
        st.session_state.update(E_MPa=E, mu=mu, k=k)
        st.session_state["MOR_eff"] = MOR_eff

    with col2:
        st.markdown('<div class="section-title">Load and traffic</div>',
                    unsafe_allow_html=True)
        P   = st.number_input("Wheel load P (kN)", value=st.session_state.P_kN,
                               min_value=1.0, step=1.0)
        N   = st.number_input("Design load repetitions N",
                               value=st.session_state.N_design,
                               min_value=1.0, step=10000.0, format="%.0f")
        a   = st.number_input("Load contact radius a (m)", value=st.session_state.a_m,
                               min_value=0.01, step=0.01, format="%.3f")
        h   = st.number_input("Slab thickness h (m) — adjust until CF ≤ 100 %",
                               value=st.session_state.h_slab_m,
                               min_value=0.05, max_value=1.0,
                               step=0.005, format="%.3f")
        st.session_state.update(P_kN=P, N_design=N, a_m=a, h_slab_m=h)

    # ── calculations ──────────────────────────────────────────────────────────
    l = (E * h**3 / (12 * (1 - mu**2) * k)) ** 0.25
    sigma = westergaard_edge(P, h, E, mu, k, a)
    SR    = sigma / MOR_eff if MOR_eff > 0 else 999
    N_allow = pca_allowable(SR)
    CF    = N / N_allow if N_allow > 0 else float("inf")
    ok    = CF <= 1.0

    st.markdown("---")
    st.markdown('<div class="section-title">Results</div>',
                unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        result("Radius of relative stiffness l", l, "m", fmt=".4f")
        result("Edge tensile stress σ", sigma, "MPa", fmt=".3f")
    with c2:
        result("Stress ratio SR = σ / MOR'", SR, "", fmt=".4f",
               ok=SR < 1.0)
        result("Allowable repetitions N_allow",
               N_allow if N_allow != float("inf") else "∞ (unlimited)", "")
    with c3:
        result("Fatigue consumption CF = N / N_allow",
               CF if CF != float("inf") else ">∞", "",
               fmt=".2%", ok=ok)
        if ok:
            st.success(f"✔ Design valid — CF = {CF:.1%} ≤ 100 %")
        else:
            st.error(f"✘ CF = {CF:.1%} — increase slab thickness h.")

    # ── thickness sweep ────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown('<div class="section-title">Thickness sweep — CF vs h</div>',
                unsafe_allow_html=True)

    h_range = [round(0.10 + i*0.01, 2) for i in range(51)]   # 0.10 → 0.60 m
    rows_sweep = []
    for hh in h_range:
        sig_i  = westergaard_edge(P, hh, E, mu, k, a)
        sr_i   = sig_i / MOR_eff if MOR_eff > 0 else 999
        na_i   = pca_allowable(sr_i)
        cf_i   = N / na_i if na_i > 0 else float("inf")
        rows_sweep.append({
            "h (m)": hh,
            "h (cm)": round(hh*100, 0),
            "σ (MPa)": round(sig_i, 3),
            "SR": round(sr_i, 4),
            "CF (%)": round(cf_i*100, 1),
            "OK?": "✔" if cf_i <= 1.0 else "✘",
        })

    df_sweep = pd.DataFrame(rows_sweep)
    # highlight minimum valid thickness
    min_valid = df_sweep[df_sweep["CF (%)"] <= 100]["h (m)"].min()
    st.caption(f"Minimum valid thickness: **{min_valid*100:.0f} cm** "
               f"({min_valid:.2f} m) for CF ≤ 100 %")
    st.dataframe(df_sweep, use_container_width=True, hide_index=True)

    # store results
    st.session_state["sigma"]   = sigma
    st.session_state["SR"]      = SR
    st.session_state["N_allow"] = N_allow
    st.session_state["CF"]      = CF
    st.session_state["l"]       = l

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — FULL REPORT
# ══════════════════════════════════════════════════════════════════════════════
elif page == "✅ Full Report":
    st.title("Full Design Report")
    st.caption("Altoubat, Roesler, Lange & Rieder (2008) — Construction and Building Materials 22, 384–393")

    # meta
    col1, col2, col3 = st.columns(3)
    with col1:
        project = st.text_input("Project", "")
    with col2:
        prepby  = st.text_input("Prepared by", "")
    with col3:
        rev     = st.text_input("Revision", "A")

    st.markdown("---")

    # pull stored values (with safe fallbacks)
    MOR      = st.session_state.MOR_plain
    Re3      = st.session_state.get("Re3_design", 30.0)
    MOR_eff  = st.session_state.get("MOR_eff", MOR * (1 + Re3/100))
    E        = st.session_state.E_MPa
    mu_v     = st.session_state.mu
    k_v      = st.session_state.k
    P        = st.session_state.P_kN
    N        = st.session_state.N_design
    a        = st.session_state.a_m
    h        = st.session_state.h_slab_m
    sigma    = st.session_state.get("sigma",   westergaard_edge(P, h, E, mu_v, k_v, a))
    SR       = st.session_state.get("SR",      sigma / MOR_eff)
    N_allow  = st.session_state.get("N_allow", pca_allowable(SR))
    CF       = st.session_state.get("CF",      N / N_allow)
    l_val    = st.session_state.get("l",
               (E * h**3 / (12*(1-mu_v**2)*k_v))**0.25)

    c1, c2 = st.columns(2)

    with c1:
        st.markdown('<div class="section-title">1. Material & subgrade inputs</div>',
                    unsafe_allow_html=True)
        df_mat = pd.DataFrame([
            ["Plain concrete MOR",       f"{MOR:.3f}",   "MPa"],
            ["Elastic modulus E",         f"{E:.0f}",     "MPa"],
            ["Poisson's ratio μ",         f"{mu_v:.2f}",  "—"],
            ["Subgrade reaction k",       f"{k_v:.1f}",   "MPa/m"],
        ], columns=["Parameter", "Value", "Unit"])
        st.dataframe(df_mat, use_container_width=True, hide_index=True)

        st.markdown('<div class="section-title">2. Beam test summary</div>',
                    unsafe_allow_html=True)
        df_beam = pd.DataFrame([
            ["Design Re,3",              f"{Re3:.1f}",   "%"],
            ["Effective MOR'",           f"{MOR_eff:.3f}", "MPa"],
            ["MOR increase",             f"{MOR_eff-MOR:.3f}", "MPa"],
        ], columns=["Parameter", "Value", "Unit"])
        st.dataframe(df_beam, use_container_width=True, hide_index=True)

    with c2:
        st.markdown('<div class="section-title">3. Traffic & geometry</div>',
                    unsafe_allow_html=True)
        df_traf = pd.DataFrame([
            ["Wheel load P",              f"{P:.1f}",     "kN"],
            ["Design repetitions N",      f"{N:.0f}",     "—"],
            ["Contact radius a",          f"{a:.3f}",     "m"],
            ["Slab thickness h",          f"{h*100:.1f}", "cm"],
        ], columns=["Parameter", "Value", "Unit"])
        st.dataframe(df_traf, use_container_width=True, hide_index=True)

        st.markdown('<div class="section-title">4. Stress & fatigue</div>',
                    unsafe_allow_html=True)
        df_res = pd.DataFrame([
            ["Relative stiffness l",      f"{l_val:.4f}", "m"],
            ["Edge stress σ",             f"{sigma:.3f}", "MPa"],
            ["Stress ratio SR",           f"{SR:.4f}",    "—"],
            ["Allowable repetitions",     f"{N_allow:.2e}" if N_allow != float("inf") else "∞", "—"],
            ["Fatigue consumption CF",    f"{CF:.1%}",    "—"],
        ], columns=["Parameter", "Value", "Unit"])
        st.dataframe(df_res, use_container_width=True, hide_index=True)

    # ── overall verdict ────────────────────────────────────────────────────────
    st.markdown("---")
    if CF <= 1.0:
        st.success(
            f"✔  **DESIGN VALID** — Slab thickness {h*100:.1f} cm is sufficient.  "
            f"Fatigue consumption CF = {CF:.1%} ≤ 100 %."
        )
    else:
        st.error(
            f"✘  **DESIGN NOT VALID** — CF = {CF:.1%} > 100 %.  "
            f"Increase slab thickness h."
        )

    # ── verification table ─────────────────────────────────────────────────────
    st.markdown('<div class="section-title">5. Verification vs. experimental data (Table 4, paper)</div>',
                unsafe_allow_html=True)
    VER = [
        ("Plain concrete",            139.7, 4.73,  3, 108),
        ("0.32% Synthetic fiber",     131.8, 4.69, 24, 135),
        ("0.48% Synthetic fiber",     131.8, 4.82, 39, 145),
        ("0.35% Hooked-end steel",    131.8, 4.68, 43, 141),
        ("0.50% Crimped steel",       131.8, 5.28, 35, 167),
        ("0.48% Synthetic (edge)",    131.6, 4.82, 39, 126),
    ]
    ver_rows = []
    for name, hmm, mor, re3, exp in VER:
        hm = hmm / 1000
        fcr_plain = 7 * (mor * hm**2 / 6) * 1000   # kN
        fcr_pred  = fcr_plain * (1 + re3/100)
        err = (fcr_pred - exp) / exp * 100
        ver_rows.append({
            "Slab type":        name,
            "h (mm)":           hmm,
            "MOR (MPa)":        f"{mor:.2f}",
            "Re,3 (%)":         re3,
            "Fcr predicted (kN)": f"{fcr_pred:.1f}",
            "Fcr exp. (kN)":    exp,
            "Error (%)":        f"{err:+.1f}",
        })
    st.dataframe(pd.DataFrame(ver_rows), use_container_width=True, hide_index=True)
    st.caption("Negative error = prediction is conservative (safe side).")

    st.markdown("---")
    st.markdown("""
    **Notes and limitations**
    - Method valid for fiber volume fractions < 0.5 % yielding Re,3 between 20 % and 50 %.
    - MOR' captures post-crack toughness within existing linear-elastic design procedures.
    - The PCA fatigue curve is a simplified approximation; verify with project-specific data.
    - Serviceability checks (deflection, subgrade stress, punching shear) must be done separately.
    - Design Re,3 should be derived from sufficient specimens to cover statistical variability.
    """)
