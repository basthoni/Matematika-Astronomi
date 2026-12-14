import math
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Pembahasan UAS Trigonometri Bola", page_icon="📐", layout="wide")

st.title("📐 Soal & Pembahasan UAS — Trigonometri Bola")
st.caption("UIN Walisongo Semarang • Evaluasi & Pembahasan Interaktif Berbasis 2 Digit Terakhir NIM")

LK_DEG = 21.4225
BK_DEG = 39.8262


def slerp(p0, p1, num=50):
    p0 = np.array(p0, dtype=float)
    p1 = np.array(p1, dtype=float)
    n0 = np.linalg.norm(p0)
    n1 = np.linalg.norm(p1)
    if n0 == 0 or n1 == 0:
        return np.linspace(p0, p1, num)
    u0 = p0 / n0
    u1 = p1 / n1
    dot = float(np.clip(np.dot(u0, u1), -1.0, 1.0))
    omega = math.acos(dot)
    if abs(omega) < 1e-5:
        return np.linspace(u0, u1, num)
    ts = np.linspace(0.0, 1.0, num)
    pts = (np.sin((1.0 - ts) * omega)[:, None] * u0[None, :] + np.sin(ts * omega)[:, None] * u1[None, :]) / math.sin(omega)
    return pts


def hitung_soal_1(x: int, y: int):
    a_deg = 45.0 + 2.0 * x
    b_deg = 40.0 + 2.0 * y
    C_deg = 60.0 + float(x + y)

    a_rad, b_rad, C_rad = map(math.radians, (a_deg, b_deg, C_deg))
    s1 = math.cos(a_rad) * math.cos(b_rad)
    s2 = math.sin(a_rad) * math.sin(b_rad) * math.cos(C_rad)
    cos_c = float(np.clip(s1 + s2, -1.0, 1.0))
    c_rad = math.acos(cos_c)
    c_deg = math.degrees(c_rad)

    sin_A = float(np.clip((math.sin(a_rad) * math.sin(C_rad)) / math.sin(c_rad), -1.0, 1.0))
    sin_B = float(np.clip((math.sin(b_rad) * math.sin(C_rad)) / math.sin(c_rad), -1.0, 1.0))
    A_deg = math.degrees(math.asin(sin_A))
    B_deg = math.degrees(math.asin(sin_B))
    E_deg = (A_deg + B_deg + C_deg) - 180.0

    return {
        "x": x, "y": y,
        "a_deg": a_deg, "b_deg": b_deg, "C_deg": C_deg,
        "s1": s1, "s2": s2, "cos_c": cos_c,
        "c_deg": c_deg, "sin_c": math.sin(c_rad),
        "sin_A": sin_A, "A_deg": A_deg,
        "sin_B": sin_B, "B_deg": B_deg,
        "E_deg": E_deg,
    }


def hitung_soal_2(x: int, y: int):
    L_deg = -10.0 + 1.5 * x
    B_deg = 96.0 + 4.5 * y
    dB_deg = BK_DEG - B_deg

    L_rad, B_rad, LK_rad, BK_rad, dB_rad = map(math.radians, (L_deg, B_deg, LK_DEG, BK_DEG, dB_deg))

    # Jarak busur kiblat d_Q (sisi KZ)
    dq_s1 = math.sin(L_rad) * math.sin(LK_rad)
    dq_s2 = math.cos(L_rad) * math.cos(LK_rad) * math.cos(dB_rad)
    cos_dQ = float(np.clip(dq_s1 + dq_s2, -1.0, 1.0))
    dQ_rad = math.acos(cos_dQ)
    dQ_deg = math.degrees(dQ_rad)
    sin_dQ = math.sin(dQ_rad)

    # 1. Aturan Sinus
    sin_AQ = float(np.clip((math.sin(dB_rad) * math.cos(LK_rad)) / sin_dQ, -1.0, 1.0))
    AQ_sin_raw = math.degrees(math.asin(sin_AQ))
    AQ_sin = (AQ_sin_raw + 360.0) % 360.0

    # 2. Aturan Kosinus
    cos_AQ_num = math.sin(LK_rad) - math.sin(L_rad) * cos_dQ
    cos_AQ_den = math.cos(L_rad) * sin_dQ
    cos_AQ = float(np.clip(cos_AQ_num / cos_AQ_den, -1.0, 1.0))
    AQ_cos_raw = math.degrees(math.acos(cos_AQ))
    AQ_cos = (360.0 - AQ_cos_raw) if dB_deg < 0 else AQ_cos_raw

    # 3. Aturan Tangen
    Y = math.sin(dB_rad)
    X_s1 = math.cos(L_rad) * math.tan(LK_rad)
    X_s2 = math.sin(L_rad) * math.cos(dB_rad)
    X = X_s1 - X_s2
    AQ_tan_raw = math.degrees(math.atan2(Y, X))
    AQ_tan = AQ_tan_raw % 360.0

    return {
        "x": x, "y": y,
        "L_deg": L_deg, "B_deg": B_deg, "dB_deg": dB_deg,
        "dq_s1": dq_s1, "dq_s2": dq_s2, "cos_dQ": cos_dQ,
        "dQ_deg": dQ_deg, "sin_dQ": sin_dQ,
        "sin_AQ": sin_AQ, "AQ_sin_raw": AQ_sin_raw, "AQ_sin": AQ_sin,
        "cos_AQ_num": cos_AQ_num, "cos_AQ_den": cos_AQ_den,
        "cos_AQ": cos_AQ, "AQ_cos_raw": AQ_cos_raw, "AQ_cos": AQ_cos,
        "Y": Y, "X_s1": X_s1, "X_s2": X_s2, "X": X,
        "AQ_tan_raw": AQ_tan_raw, "AQ_tan": AQ_tan,
    }


def plot_segitiga_abc(s1_data):
    u = np.linspace(0, 2 * np.pi, 36)
    v = np.linspace(0, np.pi, 24)
    xs = np.outer(np.cos(u), np.sin(v))
    ys = np.outer(np.sin(u), np.sin(v))
    zs = np.outer(np.ones_like(u), np.cos(v))

    C_pt = np.array([0.25, -0.35, 0.90])
    C_pt /= np.linalg.norm(C_pt)
    A_pt = np.array([-0.55, -0.65, 0.52])
    A_pt /= np.linalg.norm(A_pt)
    B_pt = np.array([-0.15, 0.35, 0.92])
    B_pt /= np.linalg.norm(B_pt)

    busur_a = slerp(B_pt, C_pt, 50) * 1.01
    busur_b = slerp(A_pt, C_pt, 50) * 1.01
    busur_c = slerp(A_pt, B_pt, 50) * 1.01

    fig = go.Figure()
    fig.add_surface(x=xs, y=ys, z=zs, opacity=0.10, showscale=False, colorscale="Blues", name="Bola Satuan")
    fig.add_trace(go.Scatter3d(x=busur_a[:, 0], y=busur_a[:, 1], z=busur_a[:, 2], mode="lines", line=dict(color="#f97316", width=5), name=f"Sisi a ({s1_data['a_deg']:.0f}°)"))
    fig.add_trace(go.Scatter3d(x=busur_b[:, 0], y=busur_b[:, 1], z=busur_b[:, 2], mode="lines", line=dict(color="#22c55e", width=5), name=f"Sisi b ({s1_data['b_deg']:.0f}°)"))
    fig.add_trace(go.Scatter3d(x=busur_c[:, 0], y=busur_c[:, 1], z=busur_c[:, 2], mode="lines", line=dict(color="#38bdf8", width=5), name=f"Sisi c ({s1_data['c_deg']:.2f}°)"))

    pts = np.vstack([A_pt, B_pt, C_pt]) * 1.02
    fig.add_trace(go.Scatter3d(
        x=pts[:, 0], y=pts[:, 1], z=pts[:, 2],
        mode="markers+text", marker=dict(size=6, color="#facc15"),
        text=["A", "B", f"C ({s1_data['C_deg']:.0f}°)"], textposition="top center", name="Titik Sudut"
    ))
    fig.update_layout(
        scene=dict(xaxis_visible=False, yaxis_visible=False, zaxis_visible=False, camera=dict(eye=dict(x=1.2, y=-1.3, z=1.1))),
        margin=dict(l=0, r=0, t=0, b=0), height=360
    )
    return fig


def plot_pzk(s2_data):
    u = np.linspace(0, 2 * np.pi, 36)
    v = np.linspace(0, np.pi, 24)
    xs = np.outer(np.cos(u), np.sin(v))
    ys = np.outer(np.sin(u), np.sin(v))
    zs = np.outer(np.ones_like(u), np.cos(v))

    theta = np.linspace(0, 2 * np.pi, 100)
    P_pt = np.array([0.0, 0.0, 1.0])

    lat_k = math.radians(LK_DEG)
    lon_k = math.radians(BK_DEG - 96.0) * 0.6
    K_pt = np.array([math.cos(lat_k) * math.cos(lon_k), math.cos(lat_k) * math.sin(lon_k), math.sin(lat_k)])

    lat_z = math.radians(s2_data["L_deg"])
    lon_z = math.radians(s2_data["B_deg"] - 96.0) * 0.6
    Z_pt = np.array([math.cos(lat_z) * math.cos(lon_z), math.cos(lat_z) * math.sin(lon_z), math.sin(lat_z)])

    pz_arc = slerp(P_pt, Z_pt, 50) * 1.01
    pk_arc = slerp(P_pt, K_pt, 50) * 1.01
    zk_arc = slerp(Z_pt, K_pt, 50) * 1.01

    fig = go.Figure()
    fig.add_surface(x=xs, y=ys, z=zs, opacity=0.10, showscale=False, colorscale="Blues", name="Bola Bumi")
    fig.add_trace(go.Scatter3d(x=np.cos(theta), y=np.sin(theta), z=np.zeros_like(theta), mode="lines", line=dict(color="#64748b", width=3, dash="dash"), name="Ekuator (0°)"))
    fig.add_trace(go.Scatter3d(x=pz_arc[:, 0], y=pz_arc[:, 1], z=pz_arc[:, 2], mode="lines", line=dict(color="#f43f5e", width=5), name="PZ (90° - L)"))
    fig.add_trace(go.Scatter3d(x=pk_arc[:, 0], y=pk_arc[:, 1], z=pk_arc[:, 2], mode="lines", line=dict(color="#22c55e", width=5), name="PK (90° - LK)"))
    fig.add_trace(go.Scatter3d(x=zk_arc[:, 0], y=zk_arc[:, 1], z=zk_arc[:, 2], mode="lines", line=dict(color="#facc15", width=5), name=f"ZK = dQ ({s2_data['dQ_deg']:.2f}°)"))

    pts = np.vstack([P_pt, Z_pt, K_pt]) * 1.02
    fig.add_trace(go.Scatter3d(
        x=pts[:, 0], y=pts[:, 1], z=pts[:, 2],
        mode="markers+text", marker=dict(size=6, color="#38bdf8"),
        text=["P (Kutub U)", f"Z ({s2_data['L_deg']:+.1f}°)", "K (Ka'bah)"], textposition="top center", name="Titik P, Z, K"
    ))
    fig.update_layout(
        scene=dict(xaxis_visible=False, yaxis_visible=False, zaxis_visible=False, camera=dict(eye=dict(x=1.35, y=-1.25, z=1.05))),
        margin=dict(l=0, r=0, t=0, b=0), height=360
    )
    return fig


# ==========================================
# PANEL INPUT PARAMETER NIM
# ==========================================
st.subheader("1. Parameter 2 Digit Terakhir NIM (x, y)")
col_in1, col_in2, col_in3 = st.columns([1, 1, 1.5])
with col_in1:
    x_digit = st.selectbox("Digit kedua dari belakang (x)", options=list(range(10)), index=3)
with col_in2:
    y_digit = st.selectbox("Digit paling belakang (y)", options=list(range(10)), index=4)
with col_in3:
    tampilkan_kunci = st.toggle("Tampilkan Kunci Jawaban & Pembahasan", value=True)

data1 = hitung_soal_1(x_digit, y_digit)
data2 = hitung_soal_2(x_digit, y_digit)

st.info(
    f"**NIM Akhir `...{x_digit}{y_digit}` → $x = {x_digit}$, $y = {y_digit}$**\n\n"
    f"- **Soal 1:** $a = {data1['a_deg']:.0f}^\\circ$, $b = {data1['b_deg']:.0f}^\\circ$, $C = {data1['C_deg']:.0f}^\\circ$\n\n"
    f"- **Soal 2:** $L = {data2['L_deg']:+.2f}^\\circ$, $B = {data2['B_deg']:.2f}^\\circ\\text{{ BT}}$"
)

# ==========================================
# TABS SOAL & PEMBAHASAN
# ==========================================
tab1, tab2, tab_rekap = st.tabs([
    "🔺 Soal 1: Segitiga Bola Sembarang",
    "🧭 Soal 2: Azimut Kiblat (3 Rumus & Dev. tan)",
    "📊 Rekap 100 Kombinasi NIM (00–99)"
])

with tab1:
    st.header("Soal 1: Geometri Segitiga Bola Sembarang (Bobot 50%)")
    st.markdown(
        "Diketahui sebuah segitiga bola sembarang $ABC$ pada permukaan bola satuan dengan panjang busur dua sisi dan besar sudut apitnya:\n\n"
        f"- $a = (45 + 2x)^\\circ = \\mathbf{{{data1['a_deg']:.0f}^\\circ}}$\n"
        f"- $b = (40 + 2y)^\\circ = \\mathbf{{{data1['b_deg']:.0f}^\\circ}}$\n"
        f"- $C = (60 + x + y)^\\circ = \\mathbf{{{data1['C_deg']:.0f}^\\circ}}$\n\n"
        "- **a.** Tuliskan nilai $a$, $b$, dan $C$ sesuai NIM Anda, lalu gambarlah geometri segitiga bola $ABC$ tersebut pada permukaan bola satuan lengkap dengan busur lingkaran besar sisi $a, b, c$ dan titik sudut $A, B, C$!\n\n"
        "- **b.** Hitung panjang busur sisi ketiga $c$ menggunakan aturan yang sesuai pada segitiga bola!\n\n"
        "- **c.** Hitung besar sudut $A$ dan sudut $B$!\n\n"
        "- **d.** Hitung ekses sferis (kelebihan sudut bola) $E = (A + B + C) - 180^\\circ$ pada segitiga bola tersebut, lalu jelaskan secara singkat mengapa jumlah ketiga sudut dalam segitiga bola selalu lebih besar dari $180^\\circ$!"
    )

    if tampilkan_kunci:
        st.divider()
        st.subheader("Pembahasan Soal 1")
        c_g1, c_h1 = st.columns([1, 1.2])
        with c_g1:
            st.plotly_chart(plot_segitiga_abc(data1), use_container_width=True)
            st.caption("Acuan gambar geometri segitiga bola $ABC$: sisi $a$ di hadapan $A$, sisi $b$ di hadapan $B$, dan sisi $c$ di hadapan $C$.")
        with c_h1:
            st.markdown("**b. Panjang busur sisi ketiga $c$ (Aturan Kosinus Sisi):**")
            st.latex(
                rf"\cos c = \cos({data1['a_deg']:.0f}^\circ)\cos({data1['b_deg']:.0f}^\circ) + "
                rf"\sin({data1['a_deg']:.0f}^\circ)\sin({data1['b_deg']:.0f}^\circ)\cos({data1['C_deg']:.0f}^\circ) = "
                rf"{data1['s1']:.6f} + {data1['s2']:.6f} = \mathbf{{{data1['cos_c']:.6f}}}"
            )
            st.latex(rf"c = \arccos({data1['cos_c']:.6f}) = \mathbf{{{data1['c_deg']:.4f}^\circ}}")

            st.markdown("**c. Besar sudut $A$ dan sudut $B$ (Aturan Sinus):**")
            st.latex(
                rf"\sin A = \frac{{\sin({data1['a_deg']:.0f}^\circ)\sin({data1['C_deg']:.0f}^\circ)}}{{\sin({data1['c_deg']:.4f}^\circ)}} = "
                rf"\mathbf{{{data1['sin_A']:.6f}}} \implies A = \mathbf{{{data1['A_deg']:.4f}^\circ}}"
            )
            st.latex(
                rf"\sin B = \frac{{\sin({data1['b_deg']:.0f}^\circ)\sin({data1['C_deg']:.0f}^\circ)}}{{\sin({data1['c_deg']:.4f}^\circ)}} = "
                rf"\mathbf{{{data1['sin_B']:.6f}}} \implies B = \mathbf{{{data1['B_deg']:.4f}^\circ}}"
            )

            st.markdown("**d. Ekses sferis $E$:**")
            st.latex(
                rf"E = ({data1['A_deg']:.4f}^\circ + {data1['B_deg']:.4f}^\circ + {data1['C_deg']:.0f}^\circ) - 180^\circ = \mathbf{{{data1['E_deg']:.4f}^\circ}}"
            )
            st.markdown(
                "Segitiga bola dibentuk oleh tiga busur lingkaran besar pada permukaan bola yang melengkung cembung ke luar.\n\n"
                "Kelengkungan positif permukaan bola membuat sisi-sisi segitiga melebar sehingga jumlah ketiga sudut dalamnya selalu lebih besar dari $180^\\circ$."
            )

with tab2:
    st.header("Soal 2: Geometri Bola, Penurunan Rumus Tangen, & Perbandingan 3 Aturan Azimut Kiblat (Bobot 50%)")
    st.markdown(
        f"Diketahui koordinat Ka'bah adalah $L_K = {LK_DEG:.4f}^\\circ\\text{{ LU}}$ ($21^\\circ 25' 21''\\text{{ LU}}$) dan $B_K = {BK_DEG:.4f}^\\circ\\text{{ BT}}$ ($39^\\circ 49' 34''\\text{{ BT}}$).\n\n"
        f"Untuk NIM akhir `...{x_digit}{y_digit}`, koordinat pengamat $Z$ adalah:\n\n"
        f"- $L = (-10,0 + 1,5x)^\\circ = \\mathbf{{{data2['L_deg']:+.2f}^\\circ}}$\n"
        f"- $B = (96,0 + 4,5y)^\\circ\\text{{ BT}} = \\mathbf{{{data2['B_deg']:.2f}^\\circ\\text{{ BT}}}}$\n\n"
        "- **a.** Tuliskan nilai koordinat pengamat $(L, B)$ sesuai NIM Anda, lalu gambarlah geometri bola terestrial ($P - Z - K$) lengkap dengan Ekuator ($0^\\circ$), Kutub Utara ($P$), $Z$, $K$, busur $PZ$, $PK$, $ZK = d_Q$, sudut kutub $\\Delta B = B_K - B$, dan Azimut Kiblat $A_Q$!\n\n"
        "- **b.** Lakukan proses penurunan (*development*) langkah demi langkah dari segitiga bola $PZK$ (menggunakan Aturan Sinus dan Aturan Kosinus / Lima Unsur pada segitiga bola) untuk membuktikan rumus praktis tangen Azimut Kiblat ($\\tan A_Q$)!\n\n"
        "- **c.** Hitung nilai Azimut Kiblat ($A_Q$) dalam skala kompas $0^\\circ\\text{–}360^\\circ$ untuk koordinat Anda menggunakan **Aturan Sinus**, **Aturan Kosinus**, dan **Aturan Tangen**!\n\n"
        "- **d.** Jelaskan perbandingan hasil dan karakteristik ketiga aturan tersebut ($\\sin$, $\\cos$, dan $\\tan$) dalam penentuan kuadran sudut ($0^\\circ\\text{–}360^\\circ$) serta efisiensi tahapan perhitungannya!"
    )

    if tampilkan_kunci:
        st.divider()
        st.subheader("Pembahasan Soal 2")
        p_g2, p_d2 = st.columns([1, 1.3])
        with p_g2:
            st.plotly_chart(plot_pzk(data2), use_container_width=True)
            st.caption("Acuan gambar geometri bola terestrial $P - Z - K$ lengkap dengan busur $PZ = 90^\\circ - L$, $PK = 90^\\circ - L_K$, dan $ZK = d_Q$ (atau $KZ$).")
        with p_d2:
            st.markdown("**b. Penurunan (*Development*) Lengkap Rumus Tangen Azimut Kiblat:**")
            st.markdown("1. **Aturan Kosinus Sisi untuk busur $KZ$** (dengan $PK = 90^\\circ - L_K$, $PZ = 90^\\circ - L$, dan sudut kutub $P = \\Delta B$):")
            st.latex(r"\cos KZ = \cos PK\cos PZ + \sin PK\sin PZ\cos P \implies \cos KZ = \sin L_K\sin L + \cos L_K\cos L\cos P")

            st.markdown("2. **Aturan Kosinus Sisi untuk busur $PK$** (dengan sudut azimut di pengamat $Z = A_Q$):")
            st.latex(r"\cos PK = \cos KZ\cos PZ + \sin KZ\sin PZ\cos Z \implies \sin L_K = \cos KZ\sin L + \sin KZ\cos L\cos Z")
            st.latex(r"\sin L_K - \cos KZ\sin L = \sin KZ\cos L\cos Z \quad \text{...(Persamaan 3)}")

            st.markdown("3. **Substitusikan $\\cos KZ$ ke Persamaan (3)** dan gunakan identitas $\\sin^2 L + \\cos^2 L = 1 \\implies 1 - \\sin^2 L = \\cos^2 L$:")
            st.latex(r"\sin L_K - (\sin L_K\sin L + \cos L_K\cos L\cos P)\sin L = \sin KZ\cos L\cos Z")
            st.latex(r"\sin L_K(1 - \sin^2 L) - \cos L_K\sin L\cos L\cos P = \sin KZ\cos L\cos Z")
            st.latex(r"\sin L_K\cos^2 L - \cos L_K\sin L\cos L\cos P = \sin KZ\cos L\cos Z")
            st.markdown("Bagi kedua ruas dengan $\\cos L$ ($\\cos L \\ne 0$):")
            st.latex(r"\sin L_K\cos L - \cos L_K\sin L\cos P = \sin KZ\cos Z \quad \text{...(Persamaan 4)}")

            st.markdown("4. **Aturan Sinus pada $\\triangle PZK$** lalu bagi dengan Persamaan (4):")
            st.latex(r"\frac{\sin Z}{\sin PK} = \frac{\sin P}{\sin KZ} \implies \sin Z\sin KZ = \sin P\cos L_K \quad \text{...(Persamaan 5)}")
            st.latex(r"\tan Z = \frac{\sin Z\sin KZ}{\sin KZ\cos Z} = \frac{\sin P\cos L_K}{\sin L_K\cos L - \cos L_K\sin L\cos P}")
            st.markdown("Bagi pembilang dan penyebut dengan $\\cos L_K$ ($\\cos L_K \\ne 0$):")
            st.latex(r"\tan Z = \mathbf{\frac{\sin P}{\tan L_K\cos L - \sin L\cos P}} \quad \text{(Terbukti)}")

        st.markdown("**c. Perhitungan Numerik Menggunakan Ketiga Aturan:**")
        st.latex(rf"\Delta B = {BK_DEG:.4f}^\circ - ({data2['B_deg']:.2f}^\circ) = \mathbf{{{data2['dB_deg']:+.4f}^\circ}}")
        st.latex(
            rf"\cos d_Q = \sin({data2['L_deg']:+.2f}^\circ)\sin({LK_DEG:.4f}^\circ) + "
            rf"\cos({data2['L_deg']:+.2f}^\circ)\cos({LK_DEG:.4f}^\circ)\cos({data2['dB_deg']:+.4f}^\circ) = "
            rf"{data2['dq_s1']:+.6f} + {data2['dq_s2']:+.6f} = \mathbf{{{data2['cos_dQ']:+.6f}}} "
            rf"\implies d_Q = \mathbf{{{data2['dQ_deg']:.4f}^\circ}}"
        )

        col_r1, col_r2, col_r3 = st.columns(3)
        with col_r1:
            st.markdown("**1. Aturan Sinus**")
            st.latex(rf"\sin A_Q = \frac{{\sin({data2['dB_deg']:+.4f}^\circ)\cos({LK_DEG:.4f}^\circ)}}{{\sin({data2['dQ_deg']:.4f}^\circ)}} = \mathbf{{{data2['sin_AQ']:+.6f}}}")
            st.latex(rf"A_Q = {data2['AQ_sin_raw']:+.4f}^\circ + 360^\circ = \mathbf{{{data2['AQ_sin']:.4f}^\circ}}")
        with col_r2:
            st.markdown("**2. Aturan Kosinus**")
            st.latex(rf"\cos A_Q = \frac{{\sin({LK_DEG:.4f}^\circ) - \sin({data2['L_deg']:+.2f}^\circ)\cos({data2['dQ_deg']:.4f}^\circ)}}{{\cos({data2['L_deg']:+.2f}^\circ)\sin({data2['dQ_deg']:.4f}^\circ)}} = \mathbf{{{data2['cos_AQ']:+.6f}}}")
            st.latex(rf"A_Q = 360^\circ - {data2['AQ_cos_raw']:.4f}^\circ = \mathbf{{{data2['AQ_cos']:.4f}^\circ}}")
        with col_r3:
            st.markdown("**3. Aturan Tangen**")
            st.latex(rf"\frac{{Y}}{{X}} = \frac{{{data2['Y']:+.6f}}}{{{data2['X']:+.6f}}}")
            st.latex(rf"A_Q = {data2['AQ_tan_raw']:+.4f}^\circ + 360^\circ = \mathbf{{{data2['AQ_tan']:.4f}^\circ}}")

        st.markdown("**d. Perbandingan Ketiga Aturan ($\\sin$, $\\cos$, dan $\\tan$):**")
        df_comp = pd.DataFrame([
            {"Aspek": "Efisiensi Tahapan", "Aturan Sinus": "Wajib cari d_Q dulu (2 tahap)", "Aturan Kosinus": "Wajib cari d_Q dulu (2 tahap)", "Aturan Tangen": "Langsung 1 tahap tanpa d_Q"},
            {"Aspek": "Penentuan Kuadran (0°–360°)", "Aturan Sinus": "Ambigu (arcsin hanya -90° s.d. +90°)", "Aturan Kosinus": "Perlu cek tanda ΔB (arccos hanya 0°–180°)", "Aturan Tangen": "Unik penuh 0°–360° lewat tanda Y & X"},
        ])
        st.table(df_comp)

with tab_rekap:
    st.header("Rekap Kunci Jawaban Seluruh 100 Kombinasi NIM (00–99)")
    rows = []
    for xx in range(10):
        for yy in range(10):
            r1 = hitung_soal_1(xx, yy)
            r2 = hitung_soal_2(xx, yy)
            rows.append({
                "NIM (xy)": f"{xx}{yy}",
                "a°": int(r1["a_deg"]),
                "b°": int(r1["b_deg"]),
                "C°": int(r1["C_deg"]),
                "c (°)": round(r1["c_deg"], 4),
                "A (°)": round(r1["A_deg"], 4),
                "B (°)": round(r1["B_deg"], 4),
                "E (°)": round(r1["E_deg"], 4),
                "L (°)": round(r2["L_deg"], 2),
                "B (° BT)": round(r2["B_deg"], 2),
                "d_Q (°)": round(r2["dQ_deg"], 4),
                "A_Q (°)": round(r2["AQ_tan"], 4),
            })
    df_all = pd.DataFrame(rows)
    st.dataframe(df_all, use_container_width=True, hide_index=True)
    st.download_button(
        label="⬇️ Unduh Kunci Jawaban 100 NIM (CSV)",
        data=df_all.to_csv(index=False).encode("utf-8"),
        file_name="kunci_jawaban_uas_trigonometri_bola_00_99.csv",
        mime="text/csv"
    )
