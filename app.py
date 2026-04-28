import streamlit as st
import pandas as pd
import time
import itertools
import plotly.graph_objects as go
import numpy as np
from datetime import datetime

# KONFIGURASI UI
st.set_page_config(
    page_title="HikeOptima Pro | Solusi Optimasi Pendakian",
    page_icon="🧗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CUSTOM CSS
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .main {
        background-color: #0b0e14;
        color: #e0e6ed;
    }

    section[data-testid="stSidebar"] {
        background-color: #121620 !important;
        border-right: 1px solid #2d333d;
    }

    .metric-card {
        background: linear-gradient(135deg, #1a1f2c 0%, #121620 100%);
        border: 1px solid #2d333d;
        border-radius: 12px;
        padding: 24px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        transition: all 0.3s ease;
    }
    
    .metric-card:hover {
        border-color: #4f46e5;
        transform: translateY(-2px);
    }

    .metric-label {
        color: #94a3b8;
        font-size: 0.85rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 8px;
    }

    .metric-value {
        color: #ffffff;
        font-size: 1.8rem;
        font-weight: 700;
    }

    .metric-delta {
        font-size: 0.9rem;
        margin-top: 4px;
    }

    .status-badge {
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        display: inline-block;
    }
    
    .badge-success { background-color: rgba(16, 185, 129, 0.1); color: #10b981; border: 1px solid #10b981; }
    .badge-warning { background-color: rgba(245, 158, 11, 0.1); color: #f59e0b; border: 1px solid #f59e0b; }

    .stButton>button {
        width: 100%;
        border-radius: 8px;
        height: 48px;
        font-weight: 600;
        background: #4f46e5;
        border: none;
        color: white;
        transition: all 0.2s ease;
    }
    
    .stButton>button:hover {
        background: #4338ca;
        box-shadow: 0 0 15px rgba(79, 70, 229, 0.4);
    }

    .analysis-panel {
        background: #121620;
        border-radius: 12px;
        padding: 20px;
        margin-top: 20px;
        border-left: 4px solid #4f46e5;
    }

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
    """, unsafe_allow_html=True)

# FUNGSI CORE

def load_data():
    try:
        df = pd.read_csv('dataset.csv')
        df['nama'] = df['nama'].str.strip().str.replace('"', '')
        for col in ['berat', 'nilai', 'prioritas']:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
        return df
    except Exception:
        return None

def run_greedy(df, capacity):
    items = df.copy()
    items['rasio'] = (items['nilai'] * items['prioritas']) / items['berat']
    items = items.sort_values(by='rasio', ascending=False)
    
    selected = []
    current_w = 0
    total_v = 0
    logs = []
    
    for _, item in items.iterrows():
        if current_w + item['berat'] <= capacity:
            selected.append(item.to_dict())
            current_w += item['berat']
            total_v += item['nilai']
            logs.append({"Barang": item['nama'], "Status": "Dipilih", "Alasan": f"Muat (Sisa: {capacity-current_w}kg)"})
        else:
            logs.append({"Barang": item['nama'], "Status": "Dilewati", "Alasan": "Kapasitas tidak cukup"})
            
    return {"items": selected, "weight": current_w, "value": total_v, "logs": logs}

def run_brute_force(df, capacity):
    items_list = df.to_dict('records')
    n = len(items_list)
    best_v = -1
    best_combo = []
    count = 0
    history = []
    
    for r in range(n + 1):
        for combo in itertools.combinations(items_list, r):
            count += 1
            w = sum(i['berat'] for i in combo)
            if w <= capacity:
                v = sum(i['nilai'] for i in combo)
                if v > best_v:
                    best_v = v
                    best_combo = combo
                    history.append({
                        "Iterasi Ke": count,
                        "Jumlah Item": r,
                        "Total Berat": w,
                        "Total Nilai": v,
                        "Update Terakhir": combo[-1]['nama'] if combo else "N/A"
                    })
    
    # Membuat log pengambilan (Breakdown)
    best_names = [item['nama'] for item in best_combo]
    breakdown = []
    for item in items_list:
        if item['nama'] in best_names:
            breakdown.append({
                "Barang": item['nama'],
                "Status": "Terpilih (Optimal)",
                "Alasan": "Bagian dari kombinasi nilai tertinggi"
            })
        else:
            breakdown.append({
                "Barang": item['nama'],
                "Status": "Ditinggalkan",
                "Alasan": "Tidak memaksimalkan nilai atau melebihi kapasitas"
            })
                    
    return {
        "items": list(best_combo), 
        "weight": sum(item['berat'] for item in best_combo) if best_combo else 0, 
        "value": best_v if best_v != -1 else 0, 
        "iterations": count,
        "history": history,
        "breakdown": breakdown
    }

# KOMPONEN UI

def draw_metric(label, value, delta=None, color="#ffffff"):
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value" style="color: {color}">{value}</div>
            {f'<div class="metric-delta">{delta}</div>' if delta else ''}
        </div>
    """, unsafe_allow_html=True)

# APLIKASI UTAMA

def main():
    # Judul
    st.markdown("<h1 style='margin-bottom: 0;'>HikeOptima Pro</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94a3b8; font-size: 1.1rem;'>Strategi Optimasi Knapsack untuk Perlengkapan Gunung</p>", unsafe_allow_html=True)
    
    # Sidebar
    st.sidebar.markdown("### Konfigurasi Sistem")
    capacity = st.sidebar.slider("Kapasitas Maksimum (kg)", 5, 100, 30)
    st.sidebar.markdown("---")
    
    # Inisialisasi Otomatis
    if 'dataset' not in st.session_state:
        st.session_state.dataset = load_data()
    
    if 'results' not in st.session_state:
        st.session_state.results = None

    run_btn = st.sidebar.button("Jalankan Analisis")

    if st.session_state.dataset is not None:
        if run_btn:
            with st.spinner("Menghitung permutasi optimal..."):
                t1 = time.perf_counter()
                g_res = run_greedy(st.session_state.dataset, capacity)
                t2 = time.perf_counter()
                
                t3 = time.perf_counter()
                bf_res = run_brute_force(st.session_state.dataset, capacity)
                t4 = time.perf_counter()
                
                st.session_state.results = {
                    "greedy": g_res, "bf": bf_res,
                    "g_time": (t2-t1)*1000, "bf_time": (t4-t3)*1000
                }

        # Tampilan Hasil
        if st.session_state.results:
            res = st.session_state.results
            g, bf = res['greedy'], res['bf']
            
            # Baris 1: KPI Utama
            st.markdown("### Ringkasan Performa")
            kpi1, kpi2, kpi3, kpi4 = st.columns(4)
            
            diff = bf['value'] - g['value']
            accuracy = (g['value'] / bf['value'] * 100) if bf['value'] > 0 else 100
            
            with kpi1:
                draw_metric("Nilai Optimal", bf['value'], "Maksimum Absolut", "#10b981")
            with kpi2:
                delta_text = f"<span style='color: {'#10b981' if diff == 0 else '#ef4444'}'>{'-' if diff == 0 else f'Selisih -{diff}'} dari optimal</span>"
                draw_metric("Nilai Greedy", g['value'], delta_text, "#4f46e5")
            with kpi3:
                draw_metric("Akurasi Algoritma", f"{accuracy:.1f}%", "Greedy vs BF")
            with kpi4:
                status = "OPTIMAL" if diff == 0 else "SUB-OPTIMAL"
                badge_class = "badge-success" if diff == 0 else "badge-warning"
                draw_metric("Integritas Hasil", status, f"<span class='status-badge {badge_class}'>{status}</span>")

            st.markdown("<div style='margin: 40px 0;'></div>", unsafe_allow_html=True)

            # Baris 2: Perbandingan Keputusan
            st.markdown("### Perbandingan Keputusan")
            tab1, tab2, tab3 = st.tabs(["Item Terpilih", "Analisis Waktu", "Data Mentah"])
            
            with tab1:
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("<p style='font-weight: 600; color: #4f46e5;'>Pilihan Greedy</p>", unsafe_allow_html=True)
                    st.table(pd.DataFrame(g['items'])[['nama', 'berat', 'nilai']])
                with c2:
                    st.markdown("<p style='font-weight: 600; color: #10b981;'>Pilihan Brute Force</p>", unsafe_allow_html=True)
                    st.table(pd.DataFrame(bf['items'])[['nama', 'berat', 'nilai']])
            
            with tab2:
                st.markdown("#### Latensi Eksekusi")
                fig_time = go.Figure()
                fig_time.add_trace(go.Bar(
                    x=['Greedy', 'Brute Force'],
                    y=[res['g_time'], res['bf_time']],
                    marker_color=['#4f46e5', '#10b981'],
                    text=[f"{res['g_time']:.3f}ms", f"{res['bf_time']:.1f}ms"],
                    textposition='auto',
                ))
                fig_time.update_layout(
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    font_color='#94a3b8',
                    margin=dict(l=0, r=0, t=30, b=0),
                    height=300,
                    yaxis_type="log",
                    yaxis_title="Waktu (ms) - Skala Log"
                )
                st.plotly_chart(fig_time, use_container_width=True)

            with tab3:
                st.dataframe(st.session_state.dataset, use_container_width=True)

            st.markdown("<div style='margin: 40px 0;'></div>", unsafe_allow_html=True)

            # Baris 3: Log Eksekusi
            st.markdown("### Log Eksekusi")
            log_tabs = st.tabs(["Log Greedy", "Proses Brute Force (Milestones)", "Log Akhir Brute Force"])
            with log_tabs[0]:
                st.dataframe(pd.DataFrame(g['logs']), use_container_width=True, hide_index=True)
            with log_tabs[1]:
                st.markdown("<p style='font-size: 0.85rem; color: #94a3b8;'>Riwayat penemuan kombinasi terbaik (milestones) selama proses pencarian:</p>", unsafe_allow_html=True)
                st.dataframe(pd.DataFrame(bf['history']), use_container_width=True, hide_index=True)
            with log_tabs[2]:
                st.markdown("<p style='font-size: 0.85rem; color: #94a3b8;'>Status akhir setiap barang berdasarkan perhitungan solusi optimal (Brute Force):</p>", unsafe_allow_html=True)
                st.dataframe(pd.DataFrame(bf['breakdown']), use_container_width=True, hide_index=True)
            st.markdown("<div style='margin: 40px 0;'></div>", unsafe_allow_html=True)

            # Baris 4: Analisis Cerdas (Enhanced)
            st.markdown("### Analisis Cerdas dan Laporan Teknis")
            
            n_items = len(st.session_state.dataset)
            speed_ratio = res['bf_time']/res['g_time']
            accuracy = (g['value'] / bf['value'] * 100) if bf['value'] > 0 else 100
            
            st.markdown(f"""
            <div class="analysis-panel">
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 30px;">
                    <div>
                        <h4 style="color: #4f46e5; margin-top: 0;">Efisiensi Komputasi</h4>
                        <p style="font-size: 0.95rem; line-height: 1.6;">
                            Algoritma <b>Greedy</b> beroperasi dengan kompleksitas <i>O(N log N)</i> karena hanya memerlukan proses pengurutan (sorting) satu kali. 
                            Dalam pengujian ini, Greedy <b>{speed_ratio:.1f}x lebih cepat</b> dibandingkan Brute Force.
                            <br><br>
                            Sebaliknya, <b>Brute Force</b> bekerja dengan kompleksitas eksponensial <i>O(2ⁿ)</i>. Dengan <b>{n_items} item</b>, sistem harus mengevaluasi 
                            <b>{bf['iterations']:,} kemungkinan kombinasi</b>. Jika jumlah barang bertambah menjadi 30, Brute Force akan membutuhkan waktu ribuan kali lebih lama, 
                            sementara Greedy akan tetap stabil dalam hitungan milidetik.
                        </p>
                    </div>
                    <div>
                        <h4 style="color: #10b981; margin-top: 0;">Kualitas Solusi (Optimalitas)</h4>
                        <p style="font-size: 0.95rem; line-height: 1.6;">
                            Tingkat akurasi Greedy pada skenario ini adalah <b>{accuracy:.1f}%</b>. 
                            {f"Terdapat <b>selisih {diff} poin</b> (kerugian peluang) antara hasil praktis (Greedy) dan hasil teoritis maksimal (Brute Force)." if diff > 0 else "Greedy berhasil menemukan titik optimalitas mutlak, membuktikan bahwa rasio bobot-skor pada dataset ini sangat efektif."}
                            <br><br>
                            <b>Pemanfaatan Kapasitas:</b> Strategi ini mengisi <b>{g['weight']/capacity*100:.1f}%</b> dari total kapasitas {capacity}kg. 
                            Hal ini menunjukkan seberapa padat algoritma dapat mengalokasikan ruang yang tersedia untuk memaksimalkan nilai utilitas perlengkapan.
                        </p>
                    </div>
                </div>
                <hr style="border-color: #2d333d; margin: 25px 0;">
                <div style="background: rgba(79, 70, 229, 0.1); padding: 20px; border-radius: 8px; border: 1px solid rgba(79, 70, 229, 0.2);">
                    <h4 style="margin-top: 0; color: #ffffff;">Rekomendasi Strategis</h4>
                    <p style="font-size: 1rem; margin-bottom: 0;">
                        {'<b>Gunakan Brute Force:</b> Karena selisih nilai ditemukan dan jumlah item masih di bawah 25, Brute Force adalah pilihan bijak untuk memastikan tidak ada perlengkapan krusial yang tertinggal.' if diff > 0 else '<b>Gunakan Greedy:</b> Karena hasilnya identik dengan Brute Force namun jauh lebih cepat, Greedy adalah pemenang mutlak untuk dataset ini. Anda mendapatkan hasil terbaik tanpa beban komputasi.'}
                    </p>
                </div>
            </div>
            """, unsafe_allow_html=True)

        else:
            # Tampilan Awal (Dataset langsung tampil)
            st.markdown("<div style='margin: 40px 0;'></div>", unsafe_allow_html=True)
            st.markdown("### Dataset Perlengkapan Tersedia")
            st.markdown("<p style='color: #94a3b8;'>Data dimuat secara otomatis dari dataset.csv. Sesuaikan kapasitas di sidebar dan jalankan analisis.</p>", unsafe_allow_html=True)
            st.dataframe(st.session_state.dataset, use_container_width=True, height=600)
    else:
        st.error("Gagal memuat dataset. Pastikan 'dataset.csv' tersedia.")

if __name__ == "__main__":
    main()
