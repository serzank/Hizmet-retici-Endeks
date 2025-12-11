import streamlit as st
import pandas as pd
import numpy as np

# --- 1. SAYFA AYARLARI ---
st.set_page_config(page_title="TAV H-ÜFE Analiz (Search)", layout="wide", page_icon="✈️")

# --- 2. VERİ ÇEKME ---
@st.cache_data(ttl=60) 
def get_data():
    try:
        # Google Sheet Linkiniz
        sheet_url = "https://docs.google.com/spreadsheets/d/e/2PACX-1vRKKPo73sRdzL227kxw9PRvtd6teIyu74v0bw4NCZUCDmJBXgKxZ3AHYmD4zrkalxVgkOSc1lK6p7PF/pub?output=csv"
        
        df = pd.read_csv(sheet_url)
        df.columns = df.columns.str.strip()
        df = df.dropna(how='all')
        
        # Tarih Formatı (Yıl-Ay-Gün)
        df['Tarih'] = pd.to_datetime(df['Tarih'], format='%Y-%m-%d', errors='coerce')
        df = df.dropna(subset=['Tarih'])
        df['Donem'] = df['Tarih'].dt.strftime('%Y-%m')
        
        # Sayısal Dönüşüm
        for col in df.columns:
            if col not in ['Tarih', 'Donem']:
                df[col] = df[col].astype(str).str.replace(',', '.')
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        return df

    except Exception as e:
        st.error(f"Veri hatası: {e}")
        return pd.DataFrame()

df = get_data()

# --- 3. ARAYÜZ ---
if df.empty:
    st.error("Veri yüklenemedi.")
else:
    df = df.sort_values('Tarih')
    
    st.sidebar.header("⚙️ Parametreler")
    
    # --- YENİ EKLENEN ARAMA VE FİLTRELEME ALANI ---
    # Tüm sektörlerin ham listesi
    tum_sektorler = [col for col in df.columns if col not in ['Tarih', 'Donem']]
    
    st.sidebar.markdown("### 1. Sektör Seçimi")
    
    # Arama Kutusu
    arama_kelimesi = st.sidebar.text_input("🔍 Sektör Ara (Örn: Güvenlik, Bina)", "")
    
    # Listeyi Filtreleme Mantığı
    # Eğer arama kutusu boşsa hepsini göster, doluysa filtrele
    if arama_kelimesi:
        filtrelenmis_liste = [s for s in tum_sektorler if arama_kelimesi.lower() in s.lower()]
    else:
        filtrelenmis_liste = tum_sektorler
        
    # Eğer arama sonucunda hiçbir şey bulunamazsa uyarı ver
    if not filtrelenmis_liste:
        st.sidebar.warning("Aranan kriterde sektör bulunamadı.")
        secilen_sektor = None
    else:
        # Filtrelenmiş listeyi kutuya koyuyoruz
        secilen_sektor = st.sidebar.selectbox("📋 Listeden Seçiniz", filtrelenmis_liste)
    
    st.sidebar.markdown("---")
    
    # --- DÖNEM SEÇİMİ (Eğer sektör seçildiyse devam et) ---
    if secilen_sektor:
        st.sidebar.markdown("### 2. Dönem Seçimi")
        period_list = df['Donem'].unique().tolist()
        
        if len(period_list) > 0:
            idx_end = len(period_list) - 1
            idx_start = max(0, len(period_list) - 13)
            
            start_period = st.sidebar.selectbox("Başlangıç Dönemi", period_list, index=idx_start)
            end_period = st.sidebar.selectbox("Bitiş Dönemi", period_list, index=idx_end)
            
            if start_period > end_period:
                st.warning("Hata: Başlangıç tarihi bitiş tarihinden sonra olamaz.")
            else:
                try:
                    # HESAPLAMA MOTORU
                    row_start = df[df['Donem'] == start_period]
                    row_end = df[df['Donem'] == end_period]
                    
                    if not row_start.empty and not row_end.empty:
                        val_start = row_start[secilen_sektor].values[0]
                        val_end = row_end[secilen_sektor].values[0]
                        
                        if pd.notna(val_start) and pd.notna(val_end) and val_start != 0:
                            degisim = ((val_end - val_start) / val_start) * 100
                            katsayi = val_end / val_start
                            
                            # --- SONUÇ PANELİ ---
                            st.title(f"📊 {secilen_sektor}")
                            
                            col1, col2, col3 = st.columns(3)
                            col1.metric("Başlangıç Endeksi", f"{val_start:.2f}")
                            col2.metric("Bitiş Endeksi", f"{val_end:.2f}")
                            col3.metric("Toplam Artış", f"% {degisim:.2f}", delta=f"{degisim:.2f}%")
                            
                            st.divider()
                            
                            c1, c2 = st.columns([2, 1])
                            
                            with c1:
                                st.subheader("📈 Tarihsel Değişim")
                                mask = (df['Donem'] >= start_period) & (df['Donem'] <= end_period)
                                # Tablo Gösterimi
                                st.dataframe(df.loc[mask, ['Tarih', secilen_sektor]], use_container_width=True)
                                
                            with c2:
                                st.subheader("📝 Fiyat Farkı Notu")
                                st.success(f"""
                                **Katsayı:** {katsayi:.5f}
                                
                                *Kullanım:*
                                Eski Fiyat x {katsayi:.5f}
                                = Yeni Fiyat
                                """)
                        else:
                            st.error("Seçilen tarihlerde veri eksik.")
                    else:
                        st.error("Veri bulunamadı.")
                except Exception as e:
                    st.error(f"Hata: {e}")