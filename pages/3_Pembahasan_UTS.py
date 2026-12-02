import streamlit as st
import math
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="Pembahasan UTS", page_icon="📝", layout="wide")

st.title("📝 Pembahasan UTS Matematika Astronomi")
st.markdown(
    "Masukkan **Nomor Presensi** Anda untuk melihat simulasi 3D bola langit, langkah penyelesaian bertahap, "
    "serta penurunan rumus lengkap dari segitiga bola."
)
st.divider()

# ==========================================
# FUNGSI HELPER UNTUK GRAFIK 3D BOLA LANGIT & BUMI
# ==========================================
def slerp(p0, p1, num=50):
    """Interpolasi spherical linear agar busur segitiga bola melengkung di permukaan bola."""
    p0 = np.array(p0)
    p1 = np.array(p1)
    norm_p0 = np.linalg.norm(p0)
    norm_p1 = np.linalg.norm(p1)
    if norm_p0 == 0 or norm_p1 == 0:
        return np.linspace(p0, p1, num)
    dot = np.dot(p0, p1) / (norm_p0 * norm_p1)
    dot = np.clip(dot, -1.0, 1.0)
    omega = np.arccos(dot)
    if abs(omega) < 1e-3:
        return np.linspace(p0, p1, num)
    t = np.linspace(0, 1, num)
    p = np.sin((1 - t) * omega) / np.sin(omega) * p0[:, None] + np.sin(t * omega) / np.sin(omega) * p1[:, None]
    return p.T

def plot_horizon_sphere(L_deg, alt_deg, A_deg, obj_name):
    fig = go.Figure()

    # 1. Bola Langit Transparan (R = 1.0)
    u = np.linspace(0, 2 * np.pi, 40)
    v = np.linspace(0, np.pi, 40)
    x_sph = np.outer(np.cos(u), np.sin(v))
    y_sph = np.outer(np.sin(u), np.sin(v))
    z_sph = np.outer(np.ones(np.size(u)), np.cos(v))
    fig.add_surface(x=x_sph, y=y_sph, z=z_sph, opacity=0.08, showscale=False, colorscale="Blues", name="Bola Langit")

    # 2. Bola Bumi di Pusat (R = 0.25)
    r_earth = 0.25
    fig.add_surface(
        x=r_earth * x_sph,
        y=r_earth * y_sph,
        z=r_earth * z_sph,
        opacity=0.7,
        showscale=False,
        colorscale="YlGnBu",
        name="Bumi (Pusat)"
    )

    # 3. Horizon (Hz / Ufuk)
    theta = np.linspace(0, 2 * np.pi, 100)
    fig.add_trace(go.Scatter3d(
        x=np.cos(theta), y=np.sin(theta), z=np.zeros_like(theta),
        mode="lines", line=dict(color="lime", width=4), name="Horizon (Hz)"
    ))

    # 4. Ekuator Langit (Eq)
    L_rad = np.radians(L_deg)
    alpha = np.linspace(0, 2 * np.pi, 100)
    x_eq = -np.sin(L_rad) * np.sin(alpha)
    y_eq = np.cos(alpha)
    z_eq = np.cos(L_rad) * np.sin(alpha)
    fig.add_trace(go.Scatter3d(
        x=x_eq, y=y_eq, z=z_eq,
        mode="lines", line=dict(color="blue", width=4, dash="dash"), name="Ekuator Langit (Eq)"
    ))

    # 5. Zenith & Mata Angin
    Z = np.array([0, 0, 1])
    fig.add_trace(go.Scatter3d(
        x=[Z[0]], y=[Z[1]], z=[Z[2]],
        mode="markers+text", marker=dict(color="lime", size=5),
        text=["Zenith (Z)"], textposition="top center", name="Zenith (Z)"
    ))
    fig.add_trace(go.Scatter3d(
        x=[1, 0, -1, 0], y=[0, 1, 0, -1], z=[0, 0, 0, 0],
        mode="text", text=["Utara", "Timur", "Selatan", "Barat"],
        textposition="bottom center", name="Mata Angin"
    ))

    # 6. Kutub Langit (P)
    if L_deg >= 0:
        P = np.array([np.cos(L_rad), 0, np.sin(L_rad)])
        pole_name = "NCP (P)"
    else:
        P = np.array([-np.cos(L_rad), 0, -np.sin(L_rad)])
        pole_name = "SCP (P)"

    fig.add_trace(go.Scatter3d(
        x=[P[0]], y=[P[1]], z=[P[2]],
        mode="markers+text", marker=dict(color="red", size=6),
        text=[pole_name], textposition="top left", name="Kutub (P)"
    ))

    # 7. Posisi Objek (Bintang / Matahari)
    alt_rad = np.radians(alt_deg)
    A_rad = np.radians(A_deg)
    M = np.array([np.cos(alt_rad) * np.cos(A_rad), np.cos(alt_rad) * np.sin(A_rad), np.sin(alt_rad)])
    fig.add_trace(go.Scatter3d(
        x=[M[0]], y=[M[1]], z=[M[2]],
        mode="markers+text", marker=dict(color="orange", size=8),
        text=[obj_name], textposition="middle left", name=obj_name
    ))

    # 8. Tiga Sisi Segitiga Bola P-Z-M
    s_pz = slerp(P, Z)
    s_pm = slerp(P, M)
    s_zm = slerp(Z, M)

    fig.add_trace(go.Scatter3d(x=s_pz[:, 0], y=s_pz[:, 1], z=s_pz[:, 2], mode="lines", line=dict(color="yellow", width=4), name="Sisi P-Z (90° - L)"))
    fig.add_trace(go.Scatter3d(x=s_pm[:, 0], y=s_pm[:, 1], z=s_pm[:, 2], mode="lines", line=dict(color="magenta", width=4), name="Sisi P-M (90° - d)"))
    fig.add_trace(go.Scatter3d(x=s_zm[:, 0], y=s_zm[:, 1], z=s_zm[:, 2], mode="lines", line=dict(color="cyan", width=4), name="Sisi Z-M (90° - h)"))

    fig.update_layout(
        scene=dict(
            xaxis_visible=False, yaxis_visible=False, zaxis_visible=False,
            camera=dict(eye=dict(x=1.5, y=-1.5, z=1.2))
        ),
        margin=dict(l=0, r=0, b=0, t=0),
        height=450
    )
    return fig

# ==========================================
# INPUT NOMOR PRESENSI
# ==========================================
col_input, _ = st.columns([1, 2])
with col_input:
    x = st.number_input("Masukkan Nomor Presensi [ X ]", min_value=1, max_value=100, value=5, step=1)

st.info(f"Seluruh langkah hitungan, substitusi angka, dan simulasi 3D di bawah ini otomatis menggunakan **[ X ] = {x}**.")

# ==========================================
# TABS SOAL
# ==========================================
tab1, tab2, tab3 = st.tabs(["Soal 1: Napier Kuadran", "Soal 2: Arah Kiblat", "Soal 3: Waktu Maghrib"])

# ------------------------------------------
# TAB 1: SOAL 1 (NAPIER KUADRAN)
# ------------------------------------------
with tab1:
    st.header("Soal 1: Bintang Terbenam di Ufuk Barat (Napier Kuadran)")

    L_deg = -7.0
    d_deg = -(10 + x)

    L_rad = math.radians(L_deg)
    d_rad = math.radians(d_deg)
    tan_L = math.tan(L_rad)
    tan_d = math.tan(d_rad)
    cos_t = -(tan_L * tan_d)
    t_deg = math.degrees(math.acos(cos_t)) if abs(cos_t) <= 1 else 0.0
    t_jam = t_deg / 15.0

    jam_1 = int(t_jam)
    sisa_menit_1 = (t_jam - jam_1) * 60
    menit_1 = int(sisa_menit_1)
    detik_1 = int(round((sisa_menit_1 - menit_1) * 60))

    cos_A = np.clip(math.sin(d_rad) / math.cos(L_rad), -1.0, 1.0)
    A_deg = 360.0 - math.degrees(math.acos(cos_A))

    col1a, col1b = st.columns([1.15, 1])
    with col1a:
        st.markdown(f"**Data Diketahui (Presensi [ X ] = {x}):**")
        st.markdown(
            f"- Lintang tempat ($L$) = `-7° 00'` (`{L_deg:.2f}°`)\n"
            f"- Deklinasi bintang ($d$) = `-(10 + {x})°` = **`{d_deg:.2f}°`**\n"
            f"- Kondisi bintang tepat di ufuk barat: tinggi $h = 0^\\circ$, sehingga jarak *zenith* $z = 90^\\circ$"
        )

        st.divider()
        st.markdown("**Langkah 1: Rumus Napier Kuadran ($z = 90^\\circ$)**")
        st.latex(r"\cos(t) = -\tan(L)\tan(d)")

        st.markdown("**Langkah 2: Hitung Nilai Tangen Lintang dan Deklinasi**")
        st.latex(rf"\tan({L_deg:.0f}^\circ) = {tan_L:+.5f}")
        st.latex(rf"\tan({d_deg:.0f}^\circ) = {tan_d:+.5f}")

        st.markdown("**Langkah 3: Substitusi ke Rumus $\\cos(t)$ dan Cari Sudut Jam ($t$)**")
        st.latex(rf"\cos(t) = -({tan_L:+.5f} \times {tan_d:+.5f}) = {cos_t:+.5f}")
        if abs(cos_t) <= 1.0:
            st.latex(rf"t = \arccos({cos_t:+.5f}) = \mathbf{{{t_deg:.5f}^\circ}}")
            st.latex(rf"\text{{Durasi}} = \frac{{{t_deg:.5f}^\circ}}{{15^\circ/\text{{jam}}}} = {t_jam:.5f}\text{{ jam}} \;({jam_1}\text{{j}}\ {menit_1:02d}\text{{m}}\ {detik_1:02d}\text{{d}})")
            st.success(f"**Hasil Akhir Sudut Jam (t):** `{t_deg:.5f}°` (setara `{t_jam:.5f}` jam atau `{jam_1}j {menit_1:02d}m {detik_1:02d}d` setelah kulminasi)")
        else:
            st.warning("Nilai |cos(t)| > 1 sehingga bintang tidak pernah terbenam/terbit (sirkumpolar).")

    with col1b:
        st.plotly_chart(plot_horizon_sphere(L_deg, 0.0, A_deg, "Bintang"), use_container_width=True)
        st.caption("Visualisasi 3D: Segitiga bola P–Z–M saat bintang tepat berada di lingkaran Horizon (Hz) sebelah barat (z = 90°).")

    with st.expander("🔍 Proses Penurunan Rumus & Development (Soal 1)", expanded=False):
        st.markdown("**1. Unsur Segitiga Bola Astronomis ($P - Z - M$):**")
        st.markdown(
            "- $P$ = Kutub Langit, $Z$ = *Zenith* pengamat, $M$ = Posisi Bintang.\n"
            "- Sisi $PZ = 90^\\circ - L$ (co-lintang pengamat).\n"
            "- Sisi $PM = 90^\\circ - d$ (co-deklinasi bintang).\n"
            "- Sisi $ZM = z$ (jarak *zenith* bintang).\n"
            "- Sudut di kutub $P$ ($\\angle ZPM$) adalah Sudut Jam (**$t$**)."
        )

        st.divider()
        st.markdown("**2. Penerapan Aturan Kosinus Sisi pada Segitiga $PZM$:**")
        st.markdown("Terapkan aturan kosinus terhadap sisi $ZM = z$:")
        st.latex(r"\cos(z) = \cos(90^\circ - L)\cos(90^\circ - d) + \sin(90^\circ - L)\sin(90^\circ - d)\cos(t)")
        st.markdown("Dengan identitas $\\cos(90^\\circ - \\theta) = \\sin\\theta$ dan $\\sin(90^\\circ - \\theta) = \\cos\\theta$, diperoleh:")
        st.latex(r"\cos(z) = \sin(L)\sin(d) + \cos(L)\cos(d)\cos(t)")

        st.divider()
        st.markdown("**3. Kondisi Khusus di Ufuk Barat ($z = 90^\\circ$):**")
        st.markdown("Karena bintang berada tepat di ufuk, jarak *zenith*-nya $z = 90^\\circ$ sehingga $\\cos(90^\\circ) = 0$:")
        st.latex(r"0 = \sin(L)\sin(d) + \cos(L)\cos(d)\cos(t)")
        st.markdown("Pindahkan $\\sin(L)\\sin(d)$ ke ruas kiri lalu bagi kedua ruas dengan $\\cos(L)\\cos(d)$:")
        st.latex(r"\cos(t) = -\frac{\sin(L)\sin(d)}{\cos(L)\cos(d)} = -\tan(L)\tan(d)")

        st.divider()
        st.markdown("**4. Catatan Evaluasi UTS (Hal yang Sering Keliru):**")
        st.markdown(
            "- **Tanda negatif pada $L$ dan $d$:** Karena $L = -7^\\circ$ (LS) dan $d < 0^\\circ$ (DS), hasil kali $\\tan(L)\\tan(d)$ bertanda positif, sehingga $-\\tan(L)\\tan(d)$ menjadi negatif ($t > 90^\\circ$, durasi di atas ufuk lebih dari 6 jam).\n"
            "- **Mode kalkulator:** Pastikan kalkulator dalam mode **DEG** (derajat), bukan RAD."
        )

    st.divider()
    st.subheader("💡 Soal Pendalaman (Latihan Mandiri)")
    st.info(
        "Coba hitung ulang secara manual: Bagaimana jika bintang ini diamati dari kota dengan lintang Utara ($L = +7^\\circ$)? "
        "Apakah nilai $\\cos(t)$ menjadi positif ($t < 90^\\circ$, durasi di atas ufuk lebih singkat dari 6 jam)?"
    )

# ------------------------------------------
# TAB 2: SOAL 2 (ARAH KIBLAT & JARAK)
# ------------------------------------------
with tab2:
    st.header("Soal 2: Jarak Terpendek & Arah Kiblat (Segitiga Terestrial P–Z–K)")

    L_z = -7.25
    B_z = 109 + x
    L_k = 21.41667
    B_k = 39.81667
    delta_B = B_z - B_k

    L_z_rad = math.radians(L_z)
    L_k_rad = math.radians(L_k)
    delta_B_rad = math.radians(delta_B)

    sin_Lz = math.sin(L_z_rad)
    sin_Lk = math.sin(L_k_rad)
    cos_Lz = math.cos(L_z_rad)
    cos_Lk = math.cos(L_k_rad)
    cos_dB = math.cos(delta_B_rad)

    cos_c = (sin_Lz * sin_Lk) + (cos_Lz * cos_Lk * cos_dB)
    c_deg = math.degrees(math.acos(cos_c))
    sin_c = math.sin(math.radians(c_deg))
    jarak_km = c_deg * 111.11

    sin_dB = math.sin(delta_B_rad)
    tan_Lk = math.tan(L_k_rad)
    pembilang = sin_dB
    penyebut = (cos_Lz * tan_Lk) - (sin_Lz * cos_dB)
    tan_Q = pembilang / penyebut
    Q_deg = abs(math.degrees(math.atan(tan_Q)))
    UTS = 360.0 - Q_deg

    # Perhitungan pembanding dengan Aturan Sinus
    sin_Q = (cos_Lk * sin_dB) / sin_c
    Q_sin_deg = math.degrees(math.asin(np.clip(sin_Q, -1.0, 1.0)))
    UTS_sin = 360.0 - Q_sin_deg

    col2a, col2b = st.columns([1.15, 1])
    with col2a:
        st.markdown(f"**Data Diketahui (Presensi [ X ] = {x}):**")
        st.markdown(
            f"- Koordinat Masjid ($Z$): $L_Z = -7^\\circ 15'$ (`{L_z:.2f}°`), $B_Z = (109 + {x})^\\circ = \\mathbf{{{B_z}^\\circ\\text{{ BT}}}}$\n"
            f"- Koordinat Ka'bah ($K$): $L_K = 21^\\circ 25'$ LU (`{L_k:.5f}°`), $B_K = 39^\\circ 49'$ BT (`{B_k:.5f}°`)\n"
            f"- Selisih Bujur ($\\Delta B = B_Z - B_K$): `{B_z}° - {B_k:.5f}°` = **`{delta_B:.5f}°`**"
        )

        st.divider()
        st.markdown("**Bagian A: Menghitung Jarak Terpendek Masjid ke Ka'bah**")
        st.latex(r"\cos(c) = \sin(L_Z)\sin(L_K) + \cos(L_Z)\cos(L_K)\cos(\Delta B)")
        st.latex(rf"\cos(c) = ({sin_Lz:+.5f})({sin_Lk:+.5f}) + ({cos_Lz:.5f})({cos_Lk:.5f})({cos_dB:+.5f})")
        st.latex(rf"\cos(c) = {cos_c:+.5f} \implies c = \arccos({cos_c:+.5f}) = \mathbf{{{c_deg:.5f}^\circ}}")
        st.latex(rf"\text{{Jarak}} = {c_deg:.5f}^\circ \times 111,11\text{{ km/}}^\circ = \mathbf{{{jarak_km:.2f}\text{{ km}}}}")
        st.success(f"**Jarak ke Makkah:** `{jarak_km:.2f} km` (busur lingkaran besar $c = {c_deg:.5f}^\\circ$)")

        st.divider()
        st.markdown("**Bagian B: Menghitung Sudut Kiblat ($Q$) & Azimut Utara Sejati (UTS)**")
        st.latex(r"\tan(Q) = \frac{\sin(\Delta B)}{\cos(L_Z)\tan(L_K) - \sin(L_Z)\cos(\Delta B)}")
        st.latex(rf"\tan(Q) = \frac{{{sin_dB:+.5f}}}{{{penyebut:+.5f}}} = {tan_Q:+.5f}")
        st.latex(rf"Q = \arctan({abs(tan_Q):.5f}) = \mathbf{{{Q_deg:.5f}^\circ}} \;\text{{(Barat dari Utara)}}")
        st.latex(rf"\text{{UTS}} = 360^\circ - {Q_deg:.5f}^\circ = \mathbf{{{UTS:.5f}^\circ}}")
        st.success(f"**Arah Kiblat:** `{Q_deg:.5f}°` dari Utara ke Barat, atau Azimut **`{UTS:.5f}°`** (U–T–S–B)")

    with col2b:
        fig_globe = go.Figure(go.Scattergeo(
            lat=[L_z, L_k], lon=[B_z, B_k], mode="markers+lines",
            line=dict(width=3, color="red"), marker=dict(size=8, color="blue"),
            text=["Lokasi Masjid (Z)", "Ka'bah / Makkah (K)"], textposition="top center"
        ))
        fig_globe.update_geos(projection_type="orthographic", showcountries=True, center=dict(lat=10, lon=70))
        fig_globe.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=420)
        st.plotly_chart(fig_globe, use_container_width=True)
        st.caption("Proyeksi Globe 3D: Garis merah menunjukkan busur lingkaran besar (Great Circle) terpendek dari Masjid ke Ka'bah.")

    with st.expander("🔍 Proses Penurunan Rumus & Development (Soal 2)", expanded=False):
        st.markdown("**1. Konsep Segitiga Bola Terestrial ($P - Z - K$):**")
        st.markdown(
            "- $P$ = Kutub Utara Bumi, $Z$ = Posisi Masjid, $K$ = Kota Makkah (Ka'bah).\n"
            "- Sisi $PZ = 90^\\circ - L_Z$ (co-lintang Masjid).\n"
            "- Sisi $PK = 90^\\circ - L_K$ (co-lintang Makkah).\n"
            "- Sisi $ZK = c$ (jarak sudut lingkaran besar antara Masjid dan Ka'bah).\n"
            "- Sudut di kutub $P$ adalah Selisih Bujur ($\\Delta B = B_Z - B_K$), dan sudut di Masjid $Z$ adalah sudut Kiblat (**$Q$**)."
        )

        st.divider()
        st.markdown("**2. Penurunan Rumus Jarak Sudut ($c$) — Aturan Kosinus Sisi:**")
        st.markdown("Gunakan Aturan Kosinus Sisi pada segitiga bola $PZK$:")
        st.latex(r"\cos(c) = \cos(PZ)\cos(PK) + \sin(PZ)\sin(PK)\cos(\Delta B)")
        st.markdown("Karena $\\cos(90^\\circ - L) = \\sin(L)$ dan $\\sin(90^\\circ - L) = \\cos(L)$, persamaannya menjadi:")
        st.latex(r"\cos(c) = \sin(L_Z)\sin(L_K) + \cos(L_Z)\cos(L_K)\cos(\Delta B)")
        st.markdown("Setelah sudut $c$ (dalam derajat) ditemukan, jarak permukaan Bumi dihitung dengan mengalikan $1^\\circ \\approx 111,11\\text{ km}$.")

        st.divider()
        st.markdown("**3. Asal-Usul Rumus Azimut Kiblat ($\tan Q$) dari Aturan Kosinus & Aturan Sinus:**")
        st.markdown("Rumus $\\tan(Q)$ bukan rumus hafalan terpisah, melainkan gabungan **Aturan Kosinus Sisi** dan **Aturan Sinus** pada segitiga bola $PZK$:")

        st.markdown("*Tahap 3a — Terapkan Aturan Kosinus terhadap sisi $PK = 90^\\circ - L_K$:*")
        st.latex(r"\cos(PK) = \cos(PZ)\cos(c) + \sin(PZ)\sin(c)\cos(Q)")
        st.latex(r"\sin(L_K) = \sin(L_Z)\cos(c) + \cos(L_Z)\sin(c)\cos(Q)")
        st.latex(r"\cos(L_Z)\sin(c)\cos(Q) = \sin(L_K) - \sin(L_Z)\cos(c)")

        st.markdown("*Tahap 3b — Substitusikan $\\cos(c)$ dari Langkah 2 lalu sederhanakan dengan identitas $1 - \\sin^2 L_Z = \\cos^2 L_Z$:*")
        st.latex(r"\cos(L_Z)\sin(c)\cos(Q) = \sin(L_K) - \sin(L_Z)\bigl[\sin(L_Z)\sin(L_K) + \cos(L_Z)\cos(L_K)\cos(\Delta B)\bigr]")
        st.latex(r"\cos(L_Z)\sin(c)\cos(Q) = \sin(L_K)\cos^2(L_Z) - \sin(L_Z)\cos(L_Z)\cos(L_K)\cos(\Delta B)")
        st.markdown("Bagi kedua ruas dengan $\\cos(L_Z)$, diperoleh **Persamaan (A)**:")
        st.latex(r"\sin(c)\cos(Q) = \cos(L_Z)\sin(L_K) - \sin(L_Z)\cos(L_K)\cos(\Delta B)")

        st.markdown("*Tahap 3c — Gunakan Aturan Sinus pada segitiga $PZK$ untuk memperoleh **Persamaan (B)**:*")
        st.latex(r"\frac{\sin(Q)}{\sin(PK)} = \frac{\sin(\Delta B)}{\sin(c)} \implies \sin(c)\sin(Q) = \cos(L_K)\sin(\Delta B)")

        st.markdown("*Tahap 3d — Bagi Persamaan (B) dengan Persamaan (A) untuk membentuk $\\tan(Q)$:*")
        st.latex(r"\tan(Q) = \frac{\sin(c)\sin(Q)}{\sin(c)\cos(Q)} = \frac{\cos(L_K)\sin(\Delta B)}{\cos(L_Z)\sin(L_K) - \sin(L_Z)\cos(L_K)\cos(\Delta B)}")
        st.markdown("Bagi pembilang dan penyebut dengan $\\cos(L_K)$ (karena $\\sin L_K / \\cos L_K = \\tan L_K$), sehingga lahir rumus baku:")
        st.latex(r"\tan(Q) = \frac{\sin(\Delta B)}{\cos(L_Z)\tan(L_K) - \sin(L_Z)\cos(\Delta B)}")
        st.markdown("Karena Masjid berada di sebelah timur Makkah ($B_Z > B_K$), arah Kiblat berada di kuadran Barat Laut sehingga Azimut Utara Sejati adalah:")
        st.latex(r"\text{UTS} = 360^\circ - Q")

        st.divider()
        st.markdown("**4. Alternatif Perhitungan dengan Aturan Sinus ($\sin Q$) & Pembuktian Angka:**")
        st.markdown(
            "Jika jarak sudut $c$ sudah dihitung lebih dulu pada Bagian A, kita juga dapat langsung menggunakan **Persamaan (B)** (Aturan Sinus):"
        )
        st.latex(r"\sin(Q) = \frac{\cos(L_K)\sin(\Delta B)}{\sin(c)}")
        st.markdown(f"Dengan memasukkan data presensi **[ X ] = {x}** ($c = {c_deg:.5f}^\\circ$, sehingga $\\sin c = {sin_c:.5f}$):")
        st.latex(rf"\sin(Q) = \frac{{{cos_Lk:.5f} \times {sin_dB:+.5f}}}{{{sin_c:.5f}}} = {sin_Q:+.5f}")
        st.latex(rf"Q = \arcsin({abs(sin_Q):.5f}) = \mathbf{{{Q_sin_deg:.5f}^\circ}} \implies \text{{UTS}} = \mathbf{{{UTS_sin:.5f}^\circ}}")
        st.markdown(
            "Hasilnya **persis sama** (`293.75772°` untuk `[ X ] = 5`) dengan rumus $\\tan(Q)$."
        )

        st.divider()
        st.markdown("**5. Mengapa Ilmu Falak Tetap Memilih Rumus $\\tan(Q)$? (Catatan Evaluasi UTS):**")
        st.markdown(
            "- **Aturan Sinus rawan ambigu kuadran ($\sin Q = \sin(180^\circ - Q)$):** Di Indonesia ($L_Z < L_K$), sudut Kiblat dari Utara selalu lancip ($Q < 90^\\circ$) sehingga tombol $\\arcsin$ memberi hasil benar. Namun untuk kota di sebelah utara Makkah ($L_Z > 21,42^\\circ$ LU, misal Cairo, Istanbul, atau London), Kiblat condong ke Selatan–Barat ($Q > 90^\\circ$) sehingga $\\arcsin$ keliru menghasilkan sudut lancip komplemennya, sedangkan rumus $\\tan(Q)$ otomatis bertanda negatif sebagai penanda kuadran Selatan.\n"
            "- **Bebas dari galat pembulatan antara:** Rumus $\\tan(Q)$ langsung memakai koordinat dasar ($L_Z, L_K, \\Delta B$) tanpa bergantung pada ketelitian pembulatan sudut jarak $c$.\n"
            "- **Kesalahan umum UTS lainnya:** Lupa mengalikan sudut $c$ (derajat) dengan $111,11\\text{ km}$ saat menghitung jarak, serta keliru mengalikan tanda minus pada $-\\sin(L_Z)\\cos(\\Delta B)$ saat $L_Z$ bernilai negatif (LS)."
        )

    st.divider()
    st.subheader("💡 Soal Pendalaman (Latihan Mandiri)")
    st.info(
        "Coba hitung Arah Kiblat untuk masjid di Jayapura (Papua) yang berada di Bujur $140^\\circ$ BT ($L_Z \\approx -2,53^\\circ$). "
        "Bandingkan nilai Azimut-nya dengan Semarang: apakah bergeser semakin ke Utara atau semakin ke Barat?"
    )

# ------------------------------------------
# TAB 3: SOAL 3 (WAKTU MAGHRIB)
# ------------------------------------------
with tab3:
    st.header("Soal 3: Perhitungan Awal Waktu Maghrib (Segitiga P–Z–M)")

    d_deg = -(15 + (x / 60.0))
    L_deg = -6.5
    h_deg = -1.0

    d_rad = math.radians(d_deg)
    L_rad = math.radians(L_deg)
    h_rad = math.radians(h_deg)

    sin_h = math.sin(h_rad)
    sin_L = math.sin(L_rad)
    sin_d = math.sin(d_rad)
    cos_L = math.cos(L_rad)
    cos_d = math.cos(d_rad)

    pembilang_m = sin_h - (sin_L * sin_d)
    penyebut_m = cos_L * cos_d
    cos_t = pembilang_m / penyebut_m
    t_deg = math.degrees(math.acos(cos_t))
    t_jam = t_deg / 15.0

    jam = int(t_jam)
    sisa_menit = (t_jam - jam) * 60
    menit = int(sisa_menit)
    detik = int(round((sisa_menit - menit) * 60))

    total_detik_maghrib = (11 * 3600 + 45 * 60) + (jam * 3600 + menit * 60 + detik)
    m_jam = (total_detik_maghrib // 3600) % 24
    m_menit = (total_detik_maghrib % 3600) // 60
    m_detik = total_detik_maghrib % 60

    cos_A = np.clip((sin_d - (sin_L * sin_h)) / (cos_L * math.cos(h_rad)), -1.0, 1.0)
    A_deg = 360.0 - math.degrees(math.acos(cos_A))

    col3a, col3b = st.columns([1.15, 1])
    with col3a:
        st.markdown(f"**Data Diketahui (Presensi [ X ] = {x}):**")
        st.markdown(
            f"- Deklinasi Matahari ($d$) = `-(15° {x}')` = **`{d_deg:.5f}°`**\n"
            f"- Lintang tempat ($L$) = `-6° 30'` = **`{L_deg:.2f}°`**\n"
            f"- Tinggi Matahari saat Maghrib ($h$) = **`{h_deg:.1f}°`** (memperhitungkan refraksi & semi-diameter)\n"
            f"- Waktu kulminasi / Zuhur acuan = **`11:45:00 WIB`**"
        )

        st.divider()
        st.markdown("**Langkah 1: Rumus Sudut Jam Matahari ($t$)**")
        st.latex(r"\cos(t) = \frac{\sin(h) - \sin(L)\sin(d)}{\cos(L)\cos(d)}")

        st.markdown("**Langkah 2: Substitusi Nilai Sinus dan Kosinus**")
        st.latex(rf"\cos(t) = \frac{{{sin_h:+.5f} - ({sin_L:+.5f} \times {sin_d:+.5f})}}{{{cos_L:.5f} \times {cos_d:.5f}}}")
        st.latex(rf"\cos(t) = \frac{{{pembilang_m:+.5f}}}{{{penyebut_m:.5f}}} = {cos_t:+.5f}")

        st.markdown("**Langkah 3: Konversi Sudut Jam ($t$) ke Satuan Waktu**")
        st.latex(rf"t = \arccos({cos_t:+.5f}) = \mathbf{{{t_deg:.5f}^\circ}}")
        st.latex(rf"\Delta T = \frac{{{t_deg:.5f}^\circ}}{{15^\circ/\text{{jam}}}} = {t_jam:.5f}\text{{ jam}} = \mathbf{{{jam:02d}:{menit:02d}:{detik:02d}}}")

        st.markdown("**Langkah 4: Penjumlahan dengan Waktu Kulminasi (`11:45:00 WIB`)**")
        st.latex(rf"T_{{\text{{Maghrib}}}} = 11:45:00 + {jam:02d}:{menit:02d}:{detik:02d} = \mathbf{{{m_jam:02d}:{m_menit:02d}:{m_detik:02d}\text{{ WIB}}}}")
        st.success(f"**Waktu Maghrib:** `{m_jam:02d}:{m_menit:02d}:{m_detik:02d} WIB`")

    with col3b:
        st.plotly_chart(plot_horizon_sphere(L_deg, -1.0, A_deg, "Matahari"), use_container_width=True)
        st.caption("Visualisasi 3D: Segitiga bola P–Z–M saat Matahari berada 1° di bawah Horizon barat (h = -1°, z = 91°).")

    with st.expander("🔍 Proses Penurunan Rumus & Development (Soal 3)", expanded=False):
        st.markdown("**1. Unsur Segitiga Bola Astronomis ($P - Z - M$):**")
        st.markdown(
            "- $P$ = Kutub Langit, $Z$ = *Zenith* pengamat, $M$ = Pusat Matahari.\n"
            "- Sisi $PZ = 90^\\circ - L$ (co-lintang pengamat).\n"
            "- Sisi $PM = 90^\\circ - d$ (co-deklinasi Matahari).\n"
            "- Sisi $ZM = z = 90^\\circ - h$ (jarak *zenith* Matahari saat ketinggian $h$)."
        )

        st.divider()
        st.markdown("**2. Penerapan Aturan Kosinus Sisi terhadap Sisi $ZM$:**")
        st.latex(r"\cos(90^\circ - h) = \cos(90^\circ - L)\cos(90^\circ - d) + \sin(90^\circ - L)\sin(90^\circ - d)\cos(t)")
        st.markdown("Dengan menyederhanakan komplemen sudut ($\\cos(90^\\circ - \\theta) = \\sin\\theta$ dan $\\sin(90^\\circ - \\theta) = \\cos\\theta$):")
        st.latex(r"\sin(h) = \sin(L)\sin(d) + \cos(L)\cos(d)\cos(t)")

        st.divider()
        st.markdown("**3. Isolasi Variabel Sudut Jam ($t$):**")
        st.latex(r"\cos(t) = \frac{\sin(h) - \sin(L)\sin(d)}{\cos(L)\cos(d)}")
        st.markdown(
            "- Sudut jam $t$ dibagi $15^\\circ$ untuk memperoleh selang waktu dari kulminasi atas menuju terbenam.\n"
            "- Karena Maghrib terjadi **setelah** kulminasi atas (sisi barat), selang waktu tersebut **ditambahkan** ke waktu kulminasi acuan (`11:45:00 WIB`)."
        )

        st.divider()
        st.markdown("**4. Catatan Evaluasi UTS (Hal yang Sering Keliru):**")
        st.markdown(
            "- **Konversi desimal jam ke menit dan detik:** Sisa desimal jam dikalikan $60$ untuk mendapat menit, lalu sisa desimal menit dikalikan $60$ lagi untuk mendapat detik (bukan langsung dibaca sebagai menit).\n"
            "- **Tanda tinggi Maghrib $h = -1^\\circ$:** Karena berada di bawah ufuk, $\\sin(-1^\\circ) = -0,01745$ bertanda negatif."
        )

    st.divider()
    st.subheader("💡 Soal Pendalaman (Latihan Mandiri)")
    st.info(
        "Berdasarkan logika yang sama, coba hitung **Waktu Terbit Matahari (Syuruq)**. "
        "Jika saat terbit tinggi matahari juga diasumsikan $h = -1^\\circ$ di ufuk Timur, pukul berapakah matahari terbit jika selang waktu tersebut **dikurangkan** dari Waktu Kulminasi (`11:45:00 WIB`)?"
    )
