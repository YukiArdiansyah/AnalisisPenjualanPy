import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import numpy as np
import tkinter as tk
from tkinter import filedialog, simpledialog, messagebox

# --- Konfigurasi Default Kolom CSV ---
# Ganti dengan nama kolom yang sesuai di CSV Anda
# penjualan akan diberikan perbulan dan akan di analisisis sesuai data yang akan diberikan kepada manusia
DEFAULT_COLUMN_DATE = 'Tanggal'
DEFAULT_COLUMN_SALES = 'Total' # Asumsi 'Total' adalah nilai penjualan
DEFAULT_COLUMN_COST = 'Harga' # Asumsi 'Harga' adalah biaya per unit
DEFAULT_COLUMN_QUANTITY = 'Jumlah Order' # Kolom untuk jumlah produk yang terjual
DEFAULT_CSV_DELIMITER = ';' # Asumsi delimiter adalah semicolon (;)

# --- Fungsi Utama Analisis ---
def analyze_sales_and_margin(csv_path, col_date, col_sales, col_cost=None, col_quantity=None, interval_months=1, delimiter=';'):
    """
    Menganalisis data penjualan dari file CSV untuk mendapatkan total penjualan
    dan margin keuntungan setiap bulan/interval.

    Args:
        csv_path (str): Path lengkap ke file CSV.
        col_date (str): Nama kolom tanggal di CSV.
        col_sales (str): Nama kolom penjualan di CSV.
        col_cost (str, optional): Nama kolom biaya di CSV. Default None.
        col_quantity (str, optional): Nama kolom jumlah order di CSV (jika biaya per unit). Default None.
        interval_months (int): Interval analisis bulanan (1, 2, atau 3).
        delimiter (str): Delimiter CSV.

    Returns:
        tuple: (DataFrame hasil analisis, DataFrame penjualan terbaik, DataFrame margin terbaik)
    """
    try:
        df = pd.read_csv(csv_path, sep=delimiter) 
    except FileNotFoundError:
        messagebox.showerror("Error", f"File '{csv_path}' tidak ditemukan.")
        return None, None, None
    except Exception as e:
        messagebox.showerror("Error", f"Error saat membaca file CSV: {e}")
        return None, None, None

    # --- Data Cleaning dan Preprocessing ---
    required_cols = [col_date, col_sales]
    if col_cost:
        required_cols.append(col_cost)
    if col_quantity:
        required_cols.append(col_quantity)

    for col in required_cols:
        if col not in df.columns:
            messagebox.showerror("Error", f"Kolom '{col}' tidak ditemukan di file CSV Anda.\nKolom yang tersedia: {df.columns.tolist()}")
            return None, None, None

    # Konversi kolom tanggal ke format datetime
    try:
        df['Parsed_Date'] = pd.to_datetime(df[col_date], format='%d/%m/%Y', errors='coerce')
        if df['Parsed_Date'].isnull().all():
             df['Parsed_Date'] = pd.to_datetime(df[col_date], format='%Y-%m-%d', errors='coerce')
        if df['Parsed_Date'].isnull().all():
             df['Parsed_Date'] = pd.to_datetime(df[col_date], format='%Y-%m', errors='coerce')
        if df['Parsed_Date'].isnull().all():
             df['Parsed_Date'] = pd.to_datetime(df[col_date], format='%m/%d/%Y', errors='coerce')
        if df['Parsed_Date'].isnull().all():
            messagebox.showerror("Error", f"Gagal mengurai kolom tanggal '{col_date}'. Pastikan format tanggal konsisten.")
            return None, None, None
    except Exception as e:
        messagebox.showerror("Error", f"Error saat mengurai kolom tanggal '{col_date}': {e}")
        return None, None, None

    # Konversi kolom penjualan dan biaya ke numerik
    df[col_sales] = pd.to_numeric(df[col_sales], errors='coerce').fillna(0)
    if col_cost:
        df[col_cost] = pd.to_numeric(df[col_cost], errors='coerce').fillna(0)
    if col_quantity:
        df[col_quantity] = pd.to_numeric(df[col_quantity], errors='coerce').fillna(0)

    # Hapus baris dengan nilai NaN di kolom penting setelah konversi
    df.dropna(subset=['Parsed_Date', col_sales], inplace=True)
    if col_cost:
        df.dropna(subset=[col_cost], inplace=True)
    if col_quantity:
        df.dropna(subset=[col_quantity], inplace=True)

    # --- Penentuan Interval Analisis ---
    if interval_months == 1:
        df['Interval'] = df['Parsed_Date'].dt.to_period('M')
    elif interval_months == 2:
        # Untuk interval 2 bulan, kita bisa group berdasarkan tahun dan setiap 2 bulan
        df['Year'] = df['Parsed_Date'].dt.year
        df['Month_Group'] = (df['Parsed_Date'].dt.month - 1) // interval_months
        df['Interval'] = df['Year'].astype(str) + '-' + (df['Month_Group'] * interval_months + 1).astype(str).str.zfill(2)
        df['Interval'] = pd.to_datetime(df['Interval']).dt.to_period('M') # Konversi ke Period untuk sorting
    elif interval_months == 3:
        # Untuk interval 3 bulan (kuartal)
        df['Year'] = df['Parsed_Date'].dt.year
        df['Quarter'] = df['Parsed_Date'].dt.quarter
        df['Interval'] = df['Year'].astype(str) + '-Q' + df['Quarter'].astype(str)
        df['Interval'] = pd.to_datetime(df['Interval'].str.replace('Q', '') + '-01').dt.to_period('Q') # Konversi ke Period untuk sorting
    else:
        messagebox.showerror("Error", "Interval analisis tidak valid. Pilih 1, 2, atau 3 bulan.")
        return None, None, None

    # --- Perhitungan Penjualan dan Margin per Interval ---
    interval_summary = df.groupby('Interval').agg(
        Total_Penjualan=(col_sales, 'sum')
    ).reset_index()

    if col_cost and col_quantity:
        df['Total_Biaya_Produk'] = df[col_cost] * df[col_quantity]
        interval_summary['Total_Biaya'] = df.groupby('Interval')['Total_Biaya_Produk'].sum().values
    elif col_cost:
        interval_summary['Total_Biaya'] = df.groupby('Interval')[col_cost].sum().values
    else:
        interval_summary['Total_Biaya'] = 0

    interval_summary['Profit'] = interval_summary['Total_Penjualan'] - interval_summary['Total_Biaya']
    
    if col_cost:
        interval_summary['Margin_Persen'] = (interval_summary['Profit'] / interval_summary['Total_Penjualan']) * 100
        interval_summary['Margin_Persen'] = interval_summary['Margin_Persen'].replace([np.inf, -np.inf], np.nan).fillna(0)
    else:
        interval_summary['Margin_Persen'] = np.nan

    # Urutkan berdasarkan interval
    interval_summary['Interval'] = interval_summary['Interval'].astype(str)
    interval_summary = interval_summary.sort_values('Interval').reset_index(drop=True)

    # --- Hasil Terbaik ---
    best_sales_interval = interval_summary.loc[interval_summary['Total_Penjualan'].idxmax()]
    best_margin_interval = None
    if col_cost:
        best_margin_interval = interval_summary.loc[interval_summary['Margin_Persen'].idxmax()]

    return interval_summary, best_sales_interval, best_margin_interval

# --- Fungsi GUI ---
def run_analysis_gui():
    root = tk.Tk()
    root.withdraw() # Sembunyikan jendela utama Tkinter

    # 1. Pilih File CSV
    csv_path = filedialog.askopenfilename(
        title="Pilih File CSV Penjualan",
        filetypes=[("CSV files", "*.csv")]
    )
    if not csv_path:
        messagebox.showinfo("Info", "Pemilihan file dibatalkan.")
        return

    # 2. Pilih Delimiter
    delimiter = simpledialog.askstring(
        "Input Delimiter",
        "Masukkan delimiter CSV (misal: ',' atau ';'):",
        initialvalue=DEFAULT_CSV_DELIMITER
    )
    if not delimiter:
        messagebox.showinfo("Info", "Input delimiter dibatalkan.")
        return

    # 3. Pilih Interval Analisis
    interval_input = simpledialog.askinteger(
        "Pilih Interval Analisis",
        "Analisis per berapa bulan?\n(1: Bulanan, 2: Dua Bulanan, 3: Kuartalan)",
        minvalue=1, maxvalue=3
    )
    if not interval_input:
        messagebox.showinfo("Info", "Pemilihan interval dibatalkan.")
        return

    # 4. Jalankan Analisis
    monthly_results, best_sales, best_margin = analyze_sales_and_margin(
        csv_path,
        DEFAULT_COLUMN_DATE,
        DEFAULT_COLUMN_SALES,
        DEFAULT_COLUMN_COST,
        DEFAULT_COLUMN_QUANTITY,
        interval_input,
        delimiter
    )

    if monthly_results is not None:
        # --- Tampilkan Hasil Teks ---
        result_text = "--- Hasil Analisis Penjualan dan Margin ---\n"
        result_text += monthly_results.round(2).to_string(index=False) + "\n\n"

        result_text += "--- Penjualan Terbaik ---\n"
        result_text += f"Interval dengan Penjualan Tertinggi: {best_sales['Interval']}\n"
        result_text += f"Total Penjualan: Rp {best_sales['Total_Penjualan']:,.2f}\n\n"

        if best_margin is not None:
            result_text += "--- Margin Terbaik ---\n"
            result_text += f"Interval dengan Margin Persen Tertinggi: {best_margin['Interval']}\n"
            result_text += f"Margin Persen: {best_margin['Margin_Persen']:.2f}%\n"
            result_text += f"Profit: Rp {best_margin['Profit']:,.2f}\n"
        else:
            result_text += "Margin tidak dapat dihitung karena kolom biaya tidak tersedia.\n"

        messagebox.showinfo("Hasil Analisis", result_text)

        # --- Visualisasi Data ---
        plt.style.use('seaborn-v0_8-darkgrid')
        sns.set_palette("viridis")

        interval_label = {1: "Bulanan", 2: "Dua Bulanan", 3: "Kuartalan"}[interval_input]

        # Plot 1: Total Penjualan
        plt.figure(figsize=(12, 6))
        sns.barplot(x='Interval', y='Total_Penjualan', data=monthly_results, palette='Blues_d')
        plt.title(f'Total Penjualan {interval_label}', fontsize=16)
        plt.xlabel(f'Interval ({interval_label})', fontsize=12)
        plt.ylabel('Total Penjualan (Rp)', fontsize=12)
        plt.xticks(rotation=45, ha='right')
        plt.ticklabel_format(style='plain', axis='y')
        plt.grid(axis='y', linestyle='--', alpha=0.7)
        plt.tight_layout()
        plt.show()

        # Plot 2: Margin Keuntungan (jika ada data biaya)
        if best_margin is not None:
            plt.figure(figsize=(12, 6))
            sns.lineplot(x='Interval', y='Margin_Persen', data=monthly_results, marker='o', color='green', linewidth=2)
            plt.title(f'Margin Keuntungan {interval_label} (%)', fontsize=16)
            plt.xlabel(f'Interval ({interval_label})', fontsize=12)
            plt.ylabel('Margin (%)', fontsize=12)
            plt.xticks(rotation=45, ha='right')
            plt.grid(axis='y', linestyle='--', alpha=0.7)
            plt.axhline(y=monthly_results['Margin_Persen'].mean(), color='red', linestyle='--', label=f'Rata-rata Margin: {monthly_results["Margin_Persen"].mean():.2f}%')
            plt.legend()
            plt.tight_layout()
            plt.show()

        # Plot 3: Profit (jika ada data biaya)
        if best_margin is not None:
            plt.figure(figsize=(12, 6))
            sns.barplot(x='Interval', y='Profit', data=monthly_results, palette='Reds_d')
            plt.title(f'Profit {interval_label} (Rp)', fontsize=16)
            plt.xlabel(f'Interval ({interval_label})', fontsize=12)
            plt.ylabel('Profit (Rp)', fontsize=12)
            plt.xticks(rotation=45, ha='right')
            plt.ticklabel_format(style='plain', axis='y')
            plt.grid(axis='y', linestyle='--', alpha=0.7)
            plt.tight_layout()
            plt.show()

# --- Main Program ---
if __name__ == "__main__":
    run_analysis_gui()

