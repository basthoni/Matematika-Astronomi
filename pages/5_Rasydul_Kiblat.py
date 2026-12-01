import streamlit as st
import datetime
import json
import math
import urllib.request
import urllib.error
import numpy as np
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="Rasydul Kiblat Harian", page_icon="🧭", layout="wide")

st.title("🧭 Perhitungan & Simulasi Rasydul Kiblat Harian")
st.markdown(
    "Aplikasi trigonometri bola untuk menentukan **jam bayangan kiblat harian** melalui penyelesaian persamaan "
    "$a\\cos t + b\\sin t = c$, lengkap dengan penurunan dari segitiga bola **P–Z–M** dan visualisasi 3D."
)
st.divider()

# Koordinat Ka'bah (Masjidil Haram, Makkah)
L_KABAH = 21.4225   # 21° 25' 21" LU
B_KABAH = 39.8262   # 39° 49' 34" BT

# ==========================================
# FUNGSI HELPER ASTRONOMI, 3D & GSHEET
# ==========================================
def slerp(p0, p1, num=50):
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

def estimasi_solar_params(tanggal_obj):
    """Menghitung estimasi Deklinasi (d) [derajat] dan Equation of Time (e) [menit] dari tanggal."""
    hari_ke = tanggal_obj.timetuple().tm_yday
    gamma = 2.0 * math.pi * (hari_ke - 1) / 365.0

    d_rad = (
        0.006918
        - 0.399912 * math.cos(gamma)
        + 0.070257 * math.sin(gamma)
        - 0.006758 * math.cos(2 * gamma)
        + 0.000907 * math.sin(2 * gamma)
        - 0.002697 * math.cos(3 * gamma)
        + 0.001480 * math.sin(3 * gamma)
    )
    d_deg = math.degrees(d_rad)

    eot_menit = 229.18 * (
        0.000075
        + 0.001868 * math.cos(gamma)
        - 0.032077 * math.sin(gamma)
        - 0.014615 * math.cos(2 * gamma)
        - 0.040849 * math.sin(2 * gamma)
    )
    return d_deg, eot_menit, hari_ke

def norm_t_deg(deg):
    deg = (deg + 180.0) % 360.0 - 180.0
    return 180.0 if abs(deg + 180.0) < 1e-9 else deg

def format_jam(jam_desimal):
    jam_desimal = jam_desimal % 24.0
    total_detik = int(round(jam_desimal * 3600))
    j = (total_detik // 3600) % 24
    m = (total_detik % 3600) // 60
    d = total_detik % 60
    return f"{j:02d}:{m:02d}:{d:02d}"

def format_durasi_t(t_deg):
    tanda = "-" if t_deg < 0 else "+"
    total_detik = int(round((abs(t_deg) / 15.0) * 3600))
    j = total_detik // 3600
    m = (total_detik % 3600) // 60
    d = total_detik % 60
    return f"{tanda}{j:02d}j {m:02d}m {d:02d}d"

def hitung_azimut_kiblat(L_deg, B_deg):
    """Menghitung Azimut Kiblat dari Utara searah jarum jam (0° - 360°)."""
    L_rad = math.radians(L_deg)
    LK_rad = math.radians(L_KABAH)
    dB_rad = math.radians(B_KABAH - B_deg)

    y = math.sin(dB_rad)
    x = math.cos(L_rad) * math.tan(LK_rad) - math.sin(L_rad) * math.cos(dB_rad)
    aq_deg = math.degrees(math.atan2(y, x)) % 360.0
    return aq_deg, y, x

def posisi_matahari_dari_t(L_deg, d_deg, t_deg):
    """Menghitung tinggi (h) dan azimut (A dari Utara searah jarum jam) dari sudut jam t."""
    L_rad = math.radians(L_deg)
    d_rad = math.radians(d_deg)
    t_rad = math.radians(t_deg)

    sin_h = math.sin(L_rad) * math.sin(d_rad) + math.cos(L_rad) * math.cos(d_rad) * math.cos(t_rad)
    sin_h = max(-1.0, min(1.0, sin_h))
    h_deg = math.degrees(math.asin(sin_h))

    y = -math.cos(d_rad) * math.sin(t_rad)
    x = math.cos(L_rad) * math.sin(d_rad) - math.sin(L_rad) * math.cos(d_rad) * math.cos(t_rad)
    A_deg = math.degrees(math.atan2(y, x)) % 360.0
    return h_deg, A_deg

def hitung_rasydul_kiblat(L_deg, d_deg, aq_deg, meridian_pass_jam):
    """Menyelesaikan a cos(t) + b sin(t) = c untuk rasydul kiblat harian."""
    L_rad = math.radians(L_deg)
    d_rad = math.radians(d_deg)
    aq_rad = math.radians(aq_deg)

    a = math.sin(L_rad) * math.sin(aq_rad)
    b = -math.cos(aq_rad)
    c = math.cos(L_rad) * math.tan(d_rad) * math.sin(aq_rad)

    R = math.hypot(a, b)
    u_deg = math.degrees(math.atan2(b, a))
    rasio = c / R if R > 1e-12 else float("nan")

    hasil = {
        "a": a, "b": b, "c": c,
        "R": R, "u_deg": u_deg, "rasio": rasio,
        "solusi": []
    }

    if abs(rasio) <= 1.0:
        delta_deg = math.degrees(math.acos(rasio))
        t1 = norm_t_deg(u_deg + delta_deg)
        t2 = norm_t_deg(u_deg - delta_deg)
        hasil["delta_deg"] = delta_deg

        kandidat = [t1] if abs(norm_t_deg(t1 - t2)) < 1e-6 else [t1, t2]
        for idx, t_val in enumerate(kandidat, start=1):
            h_val, A_val = posisi_matahari_dari_t(L_deg, d_deg, t_val)
            A_bayangan = (A_val + 180.0) % 360.0
            selisih_aq = abs(((A_val - aq_deg + 180.0) % 360.0) - 180.0)
            if selisih_aq < 1.0:
                relasi = "Matahari Searah Kiblat (Bayangan Berlawanan 180°)"
                tipe = "searah"
            else:
                relasi = "Ujung Bayangan Searah Kiblat (Matahari Berlawanan 180°)"
                tipe = "bayangan"

            jam_lokal = meridian_pass_jam + (t_val / 15.0)
            hasil["solusi"].append({
                "akar": f"Solusi {idx}",
                "t_deg": t_val,
                "jam_desimal": jam_lokal,
                "jam_str": format_jam(jam_lokal),
                "h_deg": h_val,
                "A_matahari": A_val,
                "A_bayangan": A_bayangan,
                "relasi": relasi,
                "tipe": tipe,
                "teramati": h_val > 0.0
            })
        hasil["solusi"].sort(key=lambda item: item["t_deg"])
    return hasil

def kirim_ke_gsheet(payload_dict):
    webhook_url = st.secrets.get("gsheet_webhook_url", "").strip()
    if not webhook_url:
        return False, "URL Google Sheet belum dikonfigurasi pada st.secrets['gsheet_webhook_url']."
    try:
        data_bytes = json.dumps(payload_dict).encode("utf-8")
        req = urllib.request.Request(
            webhook_url,
            data=data_bytes,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            status_code = resp.getcode()
        if 200 <= status_code < 300:
            return True, "Data percobaan berhasil dicatat ke Google Sheets."
        return False, f"Respons server tidak terduga (HTTP {status_code})."
    except (urllib.error.URLError, TimeoutError, Exception) as exc:
        return False, f"Gagal mengirim ke Google Sheets: {exc}"

def plot_bola_langit_rasydul(L_deg, aq_deg, solusi_list):
    """Visualisasi 3D Bola Langit dengan segitiga bola P-Z-M lengkap, busur A_Q, dan sudut jam t."""
    fig = go.Figure()

    u = np.linspace(0, 2 * np.pi, 40)
    v = np.linspace(0, np.pi, 40)
    x_sph = np.outer(np.cos(u), np.sin(v))
    y_sph = np.outer(np.sin(u), np.sin(v))
    z_sph = np.outer(np.ones(np.size(u)), np.cos(v))
    fig.add_surface(x=x_sph, y=y_sph, z=z_sph, opacity=0.07, showscale=False, colorscale="Blues", name="Bola Langit")

    r_earth = 0.24
    fig.add_surface(x=r_earth * x_sph, y=r_earth * y_sph, z=r_earth * z_sph, opacity=0.75, showscale=False, colorscale="YlGnBu", name="Bumi")

    theta = np.linspace(0, 2 * np.pi, 120)
    fig.add_trace(go.Scatter3d(
        x=np.cos(theta), y=np.sin(theta), z=np.zeros_like(theta),
        mode="lines", line=dict(color="lime", width=4), name="Horizon (Hz)"
    ))

    L_rad = np.radians(L_deg)
    fig.add_trace(go.Scatter3d(
        x=-np.sin(L_rad) * np.sin(theta), y=np.cos(theta), z=np.cos(L_rad) * np.sin(theta),
        mode="lines", line=dict(color="royalblue", width=3, dash="dash"), name="Ekuator Langit"
    ))

    # Meridian lokal (Utara - Zenith - Selatan - Nadir)
    fig.add_trace(go.Scatter3d(
        x=np.cos(theta), y=np.zeros_like(theta), z=np.sin(theta),
        mode="lines", line=dict(color="rgba(148,163,184,0.45)", width=2, dash="dot"),
        name="Meridian Pengamat"
    ))

    Z = np.array([0.0, 0.0, 1.0])
    fig.add_trace(go.Scatter3d(
        x=[0], y=[0], z=[1], mode="markers+text",
        marker=dict(color="lime", size=5), text=["Zenith (Z)"], textposition="top center", name="Zenith (Z)"
    ))
    fig.add_trace(go.Scatter3d(
        x=[1, 0, -1, 0], y=[0, 1, 0, -1], z=[0, 0, 0, 0],
        mode="text", text=["Utara (0°)", "Timur (90°)", "Selatan (180°)", "Barat (270°)"],
        textposition="bottom center", showlegend=False
    ))

    if L_deg >= 0:
        P = np.array([np.cos(L_rad), 0.0, np.sin(L_rad)])
        pole_name = "NCP (P)"
    else:
        P = np.array([-np.cos(L_rad), 0.0, -np.sin(L_rad)])
        pole_name = "SCP (P)"
    fig.add_trace(go.Scatter3d(
        x=[P[0]], y=[P[1]], z=[P[2]], mode="markers+text",
        marker=dict(color="red", size=6), text=[pole_name], textposition="top left", name="Kutub (P)"
    ))

    # Sisi 1 Segitiga Bola: Busur PZ (90° - |L|)
    s_pz = slerp(P, Z, 50)
    fig.add_trace(go.Scatter3d(
        x=s_pz[:, 0], y=s_pz[:, 1], z=s_pz[:, 2],
        mode="lines", line=dict(color="hotpink", width=5),
        name="Sisi PZ (90° - L)"
    ))

    # Busur Azimut Kiblat A_Q di Horizon dari Utara searah jarum jam
    az_arc = np.linspace(0.0, math.radians(aq_deg), 80)
    fig.add_trace(go.Scatter3d(
        x=1.015 * np.cos(az_arc), y=1.015 * np.sin(az_arc), z=np.zeros_like(az_arc),
        mode="lines", line=dict(color="#fde047", width=5),
        name=f"Busur Azimut A_Q ({aq_deg:.1f}°)"
    ))

    # Lingkaran Vertikal Kiblat di ufuk & busur melewati Zenith (Z)
    aq_rad = math.radians(aq_deg)
    H_q = np.array([math.cos(aq_rad), math.sin(aq_rad), 0.0])
    H_opp = np.array([-math.cos(aq_rad), -math.sin(aq_rad), 0.0])
    arc_q = slerp(H_opp, Z, 40)
    arc_q2 = slerp(Z, H_q, 40)
    arc_full = np.vstack([arc_q, arc_q2])
    fig.add_trace(go.Scatter3d(
        x=arc_full[:, 0], y=arc_full[:, 1], z=arc_full[:, 2],
        mode="lines", line=dict(color="gold", width=3.5, dash="longdash"),
        name="Lingkaran Vertikal Kiblat"
    ))
    fig.add_trace(go.Scatter3d(
        x=[H_q[0]], y=[H_q[1]], z=[0.0], mode="markers+text",
        marker=dict(color="gold", size=6), text=["Arah Kiblat"], textposition="top center", showlegend=False
    ))

    # Plot posisi Matahari M serta melengkapi segitiga bola P-Z-M (sisi PM & sisi ZM)
    warna_sol = ["#38bdf8", "#fb923c"]
    solusi_terurut = sorted(solusi_list, key=lambda x: not x["teramati"])
    for idx, sol in enumerate(solusi_terurut):
        alt_rad = math.radians(sol["h_deg"])
        A_rad = math.radians(sol["A_matahari"])
        M = np.array([math.cos(alt_rad) * math.cos(A_rad), math.cos(alt_rad) * math.sin(A_rad), math.sin(alt_rad)])
        status_tag = "Siang" if sol["teramati"] else "Malam"
        label_m = f"{sol['jam_str']} ({status_tag}, h={sol['h_deg']:.1f}°)"
        warna = "#fb923c" if sol["teramati"] else "#38bdf8"

        fig.add_trace(go.Scatter3d(
            x=[M[0]], y=[M[1]], z=[M[2]], mode="markers+text",
            marker=dict(color=warna, size=8 if sol["teramati"] else 6),
            text=[label_m], textposition="middle left", name=label_m
        ))

        # Sisi 2 Segitiga Bola: Busur PM (90° - d)
        s_pm = slerp(P, M, 50)
        fig.add_trace(go.Scatter3d(
            x=s_pm[:, 0], y=s_pm[:, 1], z=s_pm[:, 2],
            mode="lines", line=dict(color=warna, width=4 if sol["teramati"] else 2.5, dash="dot"),
            name="Sisi PM (90° - d)" if idx == 0 else None,
            showlegend=(idx == 0)
        ))

        # Sisi 3 Segitiga Bola: Busur ZM (z = 90° - h) pada bidang vertikal Kiblat
        s_zm = slerp(Z, M, 50) * 1.008
        fig.add_trace(go.Scatter3d(
            x=s_zm[:, 0], y=s_zm[:, 1], z=s_zm[:, 2],
            mode="lines", line=dict(color=warna, width=4.5 if sol["teramati"] else 2.5),
            name="Sisi ZM (90° - h)" if idx == 0 else None,
            showlegend=(idx == 0)
        ))

        # Busur kecil sudut jam t di sekitar Kutub P untuk solusi siang
        if sol["teramati"]:
            p_z_arc = slerp(P, Z, 30)
            p_m_arc = slerp(P, M, 30)
            busur_t = slerp(p_z_arc[6], p_m_arc[6], 25)
            fig.add_trace(go.Scatter3d(
                x=busur_t[:, 0], y=busur_t[:, 1], z=busur_t[:, 2],
                mode="lines", line=dict(color="#f43f5e", width=4),
                name=f"Sudut Jam t ({sol['t_deg']:+.1f}°)"
            ))

    fig.update_layout(
        scene=dict(
            xaxis_visible=False, yaxis_visible=False, zaxis_visible=False,
            camera=dict(eye=dict(x=1.55, y=-1.55, z=1.15))
        ),
        margin=dict(l=0, r=0, b=0, t=0),
        height=470
    )
    return fig

def plot_kompas_bayangan_2d(aq_deg, solusi_aktif):
    """Diagram 2D tampak atas (bidang datar) arah Kiblat vs arah sinar Matahari dan bayangan tongkat."""
    fig = go.Figure()

    ang = np.linspace(0, 2 * np.pi, 200)
    fig.add_trace(go.Scatter(
        x=np.sin(ang), y=np.cos(ang),
        mode="lines", line=dict(color="#64748b", width=2), showlegend=False
    ))

    for txt, x_pos, y_pos in [("U (0°)", 0, 1.13), ("T (90°)", 1.16, 0), ("S (180°)", 0, -1.14), ("B (270°)", -1.16, 0)]:
        fig.add_annotation(x=x_pos, y=y_pos, text=txt, showarrow=False, font=dict(color="#cbd5e1", size=12))

    aq_rad = math.radians(aq_deg)
    fig.add_trace(go.Scatter(
        x=[0, math.sin(aq_rad)], y=[0, math.cos(aq_rad)],
        mode="lines+markers", line=dict(color="#facc15", width=4),
        marker=dict(size=8, color="#facc15"),
        name=f"Arah Kiblat ({aq_deg:.2f}°)"
    ))

    if solusi_aktif is not None:
        h_rad = math.radians(max(solusi_aktif["h_deg"], 5.0))
        panjang_bay = min(0.95, max(0.30, 0.55 / math.tan(h_rad)))
        ab_rad = math.radians(solusi_aktif["A_bayangan"])
        am_rad = math.radians(solusi_aktif["A_matahari"])

        fig.add_trace(go.Scatter(
            x=[0, panjang_bay * math.sin(ab_rad)],
            y=[0, panjang_bay * math.cos(ab_rad)],
            mode="lines+markers", line=dict(color="#fb7185", width=6),
            marker=dict(size=8, color="#fb7185"),
            name=f"Bayangan Gnomon ({solusi_aktif['A_bayangan']:.2f}°)"
        ))

        fig.add_trace(go.Scatter(
            x=[0, 0.85 * math.sin(am_rad)],
            y=[0, 0.85 * math.cos(am_rad)],
            mode="lines+markers", line=dict(color="#38bdf8", width=2.5, dash="dash"),
            marker=dict(size=7, color="#38bdf8"),
            name=f"Arah Matahari ({solusi_aktif['A_matahari']:.2f}°)"
        ))

    fig.add_trace(go.Scatter(
        x=[0], y=[0], mode="markers",
        marker=dict(size=10, color="#f8fafc", line=dict(color="#0f172a", width=2)),
        name="Tongkat / Gnomon"
    ))

    fig.update_layout(
        xaxis=dict(range=[-1.35, 1.35], visible=False, scaleanchor="y", scaleratio=1),
        yaxis=dict(range=[-1.30, 1.30], visible=False),
        height=440,
        margin=dict(l=10, r=10, t=10, b=90),
        legend=dict(orientation="h", yanchor="top", y=-0.05, xanchor="center", x=0.5, font=dict(size=11))
    )
    return fig

# ==========================================
# PANEL INPUT PARAMETER
# ==========================================
st.subheader("1️⃣ Parameter Lokasi & Data Matahari")
c1, c2, c3 = st.columns(3)
with c1:
    L_deg = st.number_input("Lintang Tempat (L) [°]", value=-6.98, step=0.1, format="%.2f", help="Negatif untuk Lintang Selatan (Semarang -6.98°)")
with c2:
    B_deg = st.number_input("Bujur Tempat (B) [° BT]", value=110.42, step=0.1, format="%.2f", help="Semarang ~ 110.42° BT")
with c3:
    mode_solar = st.radio("Mode Data Matahari (d & e)", options=["Otomatis dari Tanggal", "Input Manual"], horizontal=True)

if mode_solar == "Otomatis dari Tanggal":
    col_tgl1, col_tgl2, col_tgl3 = st.columns([1.2, 1, 1])
    with col_tgl1:
        tgl_pilih = st.date_input("Pilih Tanggal Pengamatan", value=datetime.date.today())
    d_deg, eot_menit, hari_ke = estimasi_solar_params(tgl_pilih)
    with col_tgl2:
        st.metric("Deklinasi Matahari (d)", f"{d_deg:+.4f}°", help=f"Hari ke-{hari_ke} dalam tahun")
    with col_tgl3:
        st.metric("Equation of Time (e)", f"{eot_menit:+.2f} menit")
else:
    col_m1, col_m2 = st.columns(2)
    with col_m1:
        d_deg = st.number_input("Deklinasi Matahari (d) [°]", value=-21.63, step=0.5, format="%.4f")
    with col_m2:
        eot_menit = st.number_input("Equation of Time (e) [menit]", value=11.40, step=0.5, format="%.2f")

bujur_daerah = st.selectbox(
    "Zona Waktu Standar",
    options=[105.0, 120.0, 135.0],
    format_func=lambda x: f"WIB ({x:.0f}° BT)" if x == 105 else (f"WITA ({x:.0f}° BT)" if x == 120 else f"WIT ({x:.0f}° BT)")
)

# Perhitungan inti
aq_deg, y_aq, x_aq = hitung_azimut_kiblat(L_deg, B_deg)
aq_barat_utara = (360.0 - aq_deg) % 360.0
koreksi_eot_jam = -(eot_menit / 60.0)
koreksi_bujur_jam = (bujur_daerah - B_deg) / 15.0
meridian_pass_jam = 12.0 + koreksi_eot_jam + koreksi_bujur_jam

hasil_rk = hitung_rasydul_kiblat(L_deg, d_deg, aq_deg, meridian_pass_jam)
solusi_siang = [s for s in hasil_rk["solusi"] if s["teramati"]]

m1, m2, m3 = st.columns(3)
with m1:
    st.metric("Azimut Kiblat (U–T–S–B)", f"{aq_deg:.4f}°", f"{aq_barat_utara:.2f}° Barat dari Utara" if aq_deg > 180 else f"{aq_deg:.2f}° Timur dari Utara")
with m2:
    st.metric("Kulminasi Atas (Meridian Pass)", format_jam(meridian_pass_jam))
with m3:
    if solusi_siang:
        s_utama = solusi_siang[0]
        st.metric("Rasydul Kiblat Teramati (Siang)", s_utama["jam_str"], f"h = {s_utama['h_deg']:.2f}°")
    else:
        st.metric("Rasydul Kiblat Teramati (Siang)", "Tidak Ada", "Semua akar di bawah ufuk")

# ==========================================
# TABS MATERI & SIMULASI
# ==========================================
tab_rumus, tab_visual, tab_istiwa, tab_eksperimen = st.tabs([
    "📐 1. Penurunan Rumus & Hitungan",
    "🌐 2. Visualisasi 3D & Bayangan",
    "🕋 3. Komparasi Istiwa A'zam",
    "🧪 4. Eksperimen Mandiri Mahasiswa"
])

# ------------------------------------------
# TAB 1: PENURUNAN RUMUS & LANGKAH HITUNG
# ------------------------------------------
with tab_rumus:
    st.header("Penurunan Rumus Rasydul Kiblat Harian (Segitiga Bola P–Z–M)")

    with st.expander("📖 Asal-Usul Matematis dari Segitiga Bola P–Z–M pada Bola Langit", expanded=True):
        st.markdown(
            "**1. Unsur Segitiga Bola P–Z–M:**\n"
            "- **Titik sudut:** $P$ (Kutub Langit Utara/NCP), $Z$ (*Zenith* pengamat), dan $M$ (pusat Matahari).\n"
            "- **Tiga sisi busur:** $PZ = 90^\\circ - L$ (komplemen lintang), $PM = 90^\\circ - d$ (komplemen deklinasi), dan $ZM = z = 90^\\circ - h$ (jarak *zenith*).\n"
            "- **Sudut di Kutub ($\\angle ZPM = t$):** Sudut jam Matahari ($t < 0$ di timur/pagi, $t > 0$ di barat/sore).\n"
            "- **Sudut di *Zenith* ($\\angle PZM$):** $A_\\odot$ saat di timur ($t < 0$) atau $360^\\circ - A_\\odot$ saat di barat ($t > 0$), dengan $A_\\odot$ diukur dari Utara searah jarum jam."
        )

        st.markdown("**2. Asal-Usul Persamaan 1 (Aturan Kosinus Sisi terhadap $PM$ dan $ZM$):**")
        st.latex(r"""
        \begin{aligned}
        \cos(PM) &= \cos(PZ)\cos(ZM) + \sin(PZ)\sin(ZM)\cos(\angle PZM) \\
        \sin d &= \sin L \sin h + \cos L \cos h \cos A_\odot \\
        \cos L \cos h \cos A_\odot &= \sin d - \sin L(\sin L \sin d + \cos L \cos d \cos t) \\
        \cos L \cos h \cos A_\odot &= \sin d \cos^2 L - \sin L \cos L \cos d \cos t \\
        \cos h \cos A_\odot &= \cos L \sin d - \sin L \cos d \cos t
        \end{aligned}
        """)

        st.markdown("**3. Asal-Usul Persamaan 2 (Aturan Sinus Segitiga Bola P–Z–M):**")
        st.latex(r"""
        \begin{aligned}
        \frac{\sin(ZM)}{\sin(\angle ZPM)} &= \frac{\sin(PM)}{\sin(\angle PZM)} \implies \frac{\cos h}{-\sin t} = \frac{\cos d}{\sin A_\odot} \\
        \cos h \sin A_\odot &= -\cos d \sin t
        \end{aligned}
        """)

    st.markdown("**Langkah 1: Menentukan Azimut Kiblat ($A_Q$) dari Utara Searah Jarum Jam**")
    st.latex(r"\tan A_Q = \frac{\sin(B_K - B)}{\cos L \tan L_K - \sin L \cos(B_K - B)}")
    st.latex(
        rf"A_Q = \operatorname{{atan2}}({y_aq:+.5f},\; {x_aq:+.5f}) = \mathbf{{{aq_deg:.4f}^\circ}}"
    )

    st.markdown("**Langkah 2: Membentuk Persamaan $a\\cos t + b\\sin t = c$ pada Bola Langit**")
    st.markdown(
        "Dengan mensubstitusikan syarat lintas vertikal Kiblat $A_\\odot = A_Q$ (atau $A_Q \\pm 180^\\circ$) ke dalam dua persamaan bola langit di atas lalu mengeliminasi $\\cos h$ dan $\\cos d$:"
    )
    st.latex(r"""
    \begin{aligned}
    (\cos L \sin d - \sin L \cos d \cos t)\sin A_Q &= (-\cos d \sin t)\cos A_Q \\
    (\cos L \tan d - \sin L \cos t)\sin A_Q &= -\sin t \cos A_Q
    \end{aligned}
    """)
    st.latex(r"\underbrace{(\sin L \sin A_Q)}_{a}\cos t + \underbrace{(-\cos A_Q)}_{b}\sin t = \underbrace{\cos L \tan d \sin A_Q}_{c}")

    st.latex(
        r"\begin{aligned}"
        + rf"a &= \sin({L_deg:.2f}^\circ)\sin({aq_deg:.4f}^\circ) = {hasil_rk['a']:+.6f} \\"
        + rf"b &= -\cos({aq_deg:.4f}^\circ) = {hasil_rk['b']:+.6f} \\"
        + rf"c &= \cos({L_deg:.2f}^\circ)\tan({d_deg:.4f}^\circ)\sin({aq_deg:.4f}^\circ) = {hasil_rk['c']:+.6f}"
        + r"\end{aligned}"
    )

    st.markdown("**Langkah 3: Penyelesaian dengan Metode Sudut Bantu ($u$)**")
    st.markdown("Mengubah $a = R\\cos u$ dan $b = R\\sin u$ sehingga $a\\cos t + b\\sin t = R\\cos(t - u) = c$:")
    st.latex(r"""
    \begin{aligned}
    R &= \sqrt{a^2 + b^2}, \qquad u = \operatorname{atan2}(b, a) \\
    \cos(t - u) &= \frac{c}{R} \implies t_{1,2} = u \pm \arccos\left(\frac{c}{R}\right)
    \end{aligned}
    """)

    if abs(hasil_rk["rasio"]) <= 1.0:
        st.latex(
            r"\begin{aligned}"
            + rf"R &= \sqrt{{({hasil_rk['a']:+.6f})^2 + ({hasil_rk['b']:+.6f})^2}} = {hasil_rk['R']:.6f} \\"
            + rf"u &= \operatorname{{atan2}}({hasil_rk['b']:+.6f},\; {hasil_rk['a']:+.6f}) = {hasil_rk['u_deg']:.4f}^\circ \\"
            + rf"\cos(t - u) &= \frac{{{hasil_rk['c']:+.6f}}}{{{hasil_rk['R']:.6f}}} = {hasil_rk['rasio']:+.6f} \\"
            + rf"\Delta &= \arccos({hasil_rk['rasio']:+.6f}) = {hasil_rk['delta_deg']:.4f}^\circ"
            + r"\end{aligned}"
        )

        st.markdown("**Langkah 4: Evaluasi Kedua Akar Sudut Jam & Pemeriksaan Ketinggian Matahari ($h$)**")
        df_solusi = pd.DataFrame([
            {
                "Kandidat": s["akar"],
                "Sudut Jam (t)": f"{s['t_deg']:+.4f}° ({format_durasi_t(s['t_deg'])})",
                "Waktu Lokal": s["jam_str"],
                "Tinggi Matahari (h)": f"{s['h_deg']:+.2f}°",
                "Azimut Matahari": f"{s['A_matahari']:.2f}°",
                "Arah Bayangan": f"{s['A_bayangan']:.2f}°",
                "Status Pengamatan": "✅ Teramati (Di Atas Ufuk)" if s["teramati"] else "❌ Malam / Di Bawah Ufuk",
                "Keterangan Geometri": s["relasi"]
            }
            for s in hasil_rk["solusi"]
        ])
        st.dataframe(df_solusi, use_container_width=True, hide_index=True)

        if solusi_siang:
            s_ok = solusi_siang[0]
            st.success(
                f"**Kesimpulan Pengamatan:** Pada tanggal ini, rasydul kiblat yang dapat diamati terjadi pada pukul "
                f"**`{s_ok['jam_str']}`** ($h = {s_ok['h_deg']:.2f}^\\circ$). {s_ok['relasi']}."
            )
        else:
            st.warning("Pada lintang dan deklinasi ini, kedua akar matematis terjadi saat Matahari berada di bawah horizon ($h \\le 0^\\circ$).")
    else:
        st.error(
            f"Nilai $|c / R| = {abs(hasil_rk['rasio']):.4f} > 1$, sehingga persamaan tidak memiliki solusi riil pada tanggal dan lintang tersebut."
        )

# ------------------------------------------
# TAB 2: VISUALISASI 3D & BAYANGAN
# ------------------------------------------
with tab_visual:
    st.header("Visualisasi Bola Langit 3D & Arah Bayangan di Tanah")
    col_v1, col_v2 = st.columns([1.15, 1])

    with col_v1:
        st.plotly_chart(plot_bola_langit_rasydul(L_deg, aq_deg, hasil_rk["solusi"]), use_container_width=True)
        st.caption(
            "Segitiga bola P–Z–M pada bola langit: Sisi PZ (merah muda) di meridian, Sisi PM (putus-putus) dari Kutub ke Matahari, "
            "dan Sisi ZM (tebal) berimpit dengan Lingkaran Vertikal Kiblat (emas) pada azimut A_Q."
        )

    with col_v2:
        s_pilih = solusi_siang[0] if solusi_siang else (hasil_rk["solusi"][0] if hasil_rk["solusi"] else None)
        st.plotly_chart(plot_kompas_bayangan_2d(aq_deg, s_pilih), use_container_width=True)
        if s_pilih and s_pilih["teramati"]:
            if s_pilih["tipe"] == "bayangan":
                st.info(
                    f"**Panduan Praktik Lapangan (`{s_pilih['jam_str']}`):**\n"
                    f"Matahari berada di arah `{s_pilih['A_matahari']:.2f}°` (seberang Kiblat), sehingga **bayangan tongkat tegak menunjuk langsung ke arah Kiblat** (`{s_pilih['A_bayangan']:.2f}°`)."
                )
            else:
                st.info(
                    f"**Panduan Praktik Lapangan (`{s_pilih['jam_str']}`):**\n"
                    f"Matahari berada tepat di atas arah Kiblat (`{s_pilih['A_matahari']:.2f}°`), sehingga **garis bayangan dari ujung bayangan menuju pangkal tongkat** adalah arah Kiblat."
                )
        else:
            st.warning("Tidak ada bayangan Matahari yang dapat diamati di atas ufuk untuk parameter saat ini.")

# ------------------------------------------
# TAB 3: KOMPARASI ISTIWA A'ZAM
# ------------------------------------------
with tab_istiwa:
    st.header("Perbandingan Rasydul Kiblat Harian vs. Istiwa A'zam (Global)")
    st.markdown(
        "Selain rasydul kiblat harian yang waktunya berubah setiap hari mengikuti pergerakan deklinasi Matahari ($d$), "
        "terdapat dua momen istimewa dalam setahun ketika deklinasi Matahari hampir sama dengan lintang Ka'bah ($d \\approx L_K = +21,42^\\circ$), "
        "yaitu sekitar **27/28 Mei** dan **15/16 Juli** (*Istiwa A'zam* / *Global Rashdul Qibla*)."
    )

    df_banding = pd.DataFrame([
        {
            "Aspek Perbandingan": "Waktu Terjadi",
            "Rasydul Kiblat Harian": "Setiap hari (berubah-ubah sesuai deklinasi d)",
            "Istiwa A'zam (Global Rashdul Qibla)": "2 kali setahun (27/28 Mei & 15/16 Juli)"
        },
        {
            "Aspek Perbandingan": "Posisi Matahari Saat Momen",
            "Rasydul Kiblat Harian": "Berada pada lingkaran vertikal Kiblat pengamat (A_☉ = A_Q atau A_Q ± 180°)",
            "Istiwa A'zam (Global Rashdul Qibla)": "Berada tepat di atas Zenith Ka'bah (kulminasi atas di Makkah)"
        },
        {
            "Aspek Perbandingan": "Metode Perhitungan",
            "Rasydul Kiblat Harian": "Menyelesaikan a cos t + b sin t = c dengan sudut bantu u",
            "Istiwa A'zam (Global Rashdul Qibla)": "Mengonversi waktu kulminasi Makkah (12:00 LMT + EoT) ke zona waktu lokal"
        },
        {
            "Aspek Perbandingan": "Cakupan Wilayah Pengamatan",
            "Rasydul Kiblat Harian": "Lokal (berbeda jam untuk tiap kota)",
            "Istiwa A'zam (Global Rashdul Qibla)": "Serentak di seluruh belahan Bumi yang sedang mengalami siang hari"
        }
    ])
    st.table(df_banding)

    tgl_istiwa_1 = datetime.date(tgl_pilih.year if mode_solar == "Otomatis dari Tanggal" else 2026, 5, 28)
    tgl_istiwa_2 = datetime.date(tgl_pilih.year if mode_solar == "Otomatis dari Tanggal" else 2026, 7, 16)
    st.subheader(f"Simulasi Istiwa A'zam untuk Koordinat ({L_deg:.2f}°, {B_deg:.2f}° BT)")
    rows_ist = []
    for label_ist, tgl_ist in [("Istiwa A'zam I (28 Mei)", tgl_istiwa_1), ("Istiwa A'zam II (16 Juli)", tgl_istiwa_2)]:
        d_ist, e_ist, _ = estimasi_solar_params(tgl_ist)
        kulm_makkah_lokal = 12.0 - (e_ist / 60.0) + ((bujur_daerah - B_KABAH) / 15.0)
        t_ist_deg = (kulm_makkah_lokal - (12.0 - e_ist / 60.0 + (bujur_daerah - B_deg) / 15.0)) * 15.0
        h_ist, A_ist = posisi_matahari_dari_t(L_deg, d_ist, t_ist_deg)
        rows_ist.append({
            "Peristiwa": label_ist,
            "Deklinasi (d)": f"{d_ist:+.2f}°",
            "Jam Standar Lokal": format_jam(kulm_makkah_lokal),
            "Tinggi Matahari (h)": f"{h_ist:+.2f}°",
            "Status di Lokasi Ini": "Teramati (Siang)" if h_ist > 0 else "Malam (Di bawah ufuk)"
        })
    st.dataframe(pd.DataFrame(rows_ist), use_container_width=True, hide_index=True)

# ------------------------------------------
# TAB 4: EKSPERIMEN MANDIRI MAHASISWA
# ------------------------------------------
with tab_eksperimen:
    st.header("🧪 Tugas Eksperimen Mandiri Mahasiswa")
    st.info(
        "1. **Perubahan Pagi vs. Sore Sepanjang Tahun:** Bandingkan hasil Rasydul Kiblat di Semarang (`-6.98°, 110.42° BT`) pada tanggal **30 November** (deklinasi selatan) dengan **1 Juni** (deklinasi utara). Pada masing-masing tanggal, akar mana yang berada di atas ufuk ($h > 0^\\circ$) dan bagaimana arah bayangannya terhadap Kiblat?\n"
        "2. **Pengaruh Bujur pada Lintang Sama:** Ubah Bujur Tempat dari `110.42° BT` (Semarang) menjadi `106.82° BT` (Jakarta) pada tanggal yang sama. Mengapa nilai Azimut Kiblat ($A_Q$) dan jam rasydul kiblat keduanya ikut bergeser?\n"
        "3. **Uji Kasus Tanpa Solusi ($|c/R| > 1$):** Masukkan Lintang Tempat `+65° LU` (lintang tinggi) dengan Deklinasi `-22°`. Amati nilai rasio $c/R$ dan jelaskan makna geometrisnya pada bola langit."
    )

    st.divider()
    st.subheader("✍️ Form Catatan Percobaan & Pembukaan Kunci Jawaban")

    if "rk_eksperimen_dicoba" not in st.session_state:
        st.session_state["rk_eksperimen_dicoba"] = False

    col_id1, col_id2 = st.columns(2)
    with col_id1:
        nama_mhs = st.text_input("Nama Mahasiswa", key="rk_nama", placeholder="Contoh: Ahmad Fauzi")
    with col_id2:
        presensi_mhs = st.text_input("No. Presensi / NIM", key="rk_nim", placeholder="Contoh: 12")

    jawaban_rk = st.text_area(
        "Ringkasan Hasil Eksperimen Anda (1–3 poin):",
        key="rk_jawaban",
        placeholder="Tuliskan analisis perbandingan 30 Nov vs 1 Juni, efek pergeseran bujur Semarang-Jakarta, dan kondisi |c/R| > 1..."
    )

    if st.button("📤 Kirim Percobaan & Buka Kunci Jawaban", key="rk_submit"):
        if not nama_mhs.strip() or not presensi_mhs.strip() or not jawaban_rk.strip():
            st.warning("Mohon lengkapi **Nama Mahasiswa**, **No. Presensi/NIM**, dan **Ringkasan Hasil Eksperimen** terlebih dahulu.")
        else:
            payload = {
                "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "materi": "Rasydul Kiblat Harian",
                "nama": nama_mhs.strip(),
                "presensi_nim": presensi_mhs.strip(),
                "lintang": L_deg,
                "bujur": B_deg,
                "deklinasi": round(d_deg, 4),
                "azimut_kiblat": round(aq_deg, 4),
                "jawaban_eksperimen": jawaban_rk.strip()
            }
            terkirim, pesan_gsheet = kirim_ke_gsheet(payload)
            st.session_state["rk_eksperimen_dicoba"] = True
            if terkirim:
                st.success(pesan_gsheet)
            else:
                st.info(f"Kunci jawaban dibuka untuk sesi Anda. *(Catatan rekap: {pesan_gsheet})*")

    if st.session_state["rk_eksperimen_dicoba"]:
        with st.expander("🔑 Kunci Jawaban & Pembahasan Tugas Eksperimen", expanded=True):
            st.markdown(
                "**1. Perbandingan 30 November vs. 1 Juni di Semarang:**\n"
                "- **30 November ($d \\approx -21,6^\\circ$):** Matahari melintas di langit selatan, sehingga akar yang teramati ($h > 0^\\circ$) terjadi pada **pagi hari (~08:41 WIB)** saat Matahari berada di tenggara ($A_\\odot \\approx 114,5^\\circ$) dan **ujung bayangan menunjuk langsung ke arah Kiblat** ($294,5^\\circ$).\n"
                "- **1 Juni ($d \\approx +22,0^\\circ$):** Matahari melintas di langit utara, sehingga akar yang teramati terjadi pada **sore hari (~16:15 WIB)** saat Matahari berada tepat di arah Kiblat ($A_\\odot \\approx 294,5^\\circ$) dan bayangan mengarah berlawanan $180^\\circ$ ke tenggara.\n\n"
                "**2. Pergeseran Semarang (`110,42° BT`) ke Jakarta (`106,82° BT`):**\n"
                "- Karena Jakarta lebih dekat ke bujur Ka'bah (`39,83° BT`), selisih bujur $\\Delta B$ mengecil sehingga azimut kiblat $A_Q$ berubah sedikit (dari `294,50°` menjadi `295,15°`), sekaligus waktu kulminasi lokal Jakarta terjadi ~14,4 menit lebih lambat dalam zona WIB.\n\n"
                "**3. Kondisi Lintang Tinggi (`+65° LU`, $d = -22^\\circ$):**\n"
                "- Nilai $|c/R| > 1$ karena pada lintang dan musim tersebut lintas harian Matahari selalu berada rendah di selatan dan tidak pernah memotong lingkaran vertikal Kiblat di atas maupun di bawah horizon."
            )
