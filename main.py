from datetime import datetime, timedelta
from typing import List

import pandas as pd


class ShiftScheduler:
    """
    Sistem penjadwalan shift dengan kriteria:
    - Operasional 24/7 (termasuk weekend)
    - 3 shift per hari: Pagi (07:00-15:00), Siang (15:00-23:00), Malam (23:00-07:00)
    - 1 orang per shift (total 3 orang kerja per hari, 1 orang libur)
    - Rotasi 2 sesi untuk istirahat cukup (pagi->malam, malam->siang, siang->pagi)
    - Shift tetap selama 7 hari, baru berubah di periode berikutnya
    """

    def __init__(self, socs: List[str], start_date: str = None, rotation_cycle: int = 1):
        """
        Args:
            socs: List nama pekerja (minimal 4 orang)
            start_date: Tanggal mulai (format: YYYY-MM-DD)
            start_date: Durasi shift (format: YYYY-MM-DD)
        """
        if len(socs) < 4:
            raise ValueError("Minimal 4 pekerja diperlukan")

        self.workers = socs
        self.num_workers = len(socs)
        self.start_date = datetime.strptime(start_date, "%Y-%m-%d") if start_date else datetime.now()
        self.rotation_cycle = rotation_cycle
        self.shifts = ["Pagi", "Siang", "Malam"]

        # Pola rotasi 2 sesi: Pagi->Malam, Malam->Siang, Siang->Pagi
        self.rotation_pattern = {
            "Pagi": "Malam",
            "Malam": "Siang",
            "Siang": "Pagi"
        }

    def get_working_pattern(self, day_num: int) -> tuple:
        """
        Menentukan pola kerja untuk hari ke-N
        Returns: (is_regular_day, num_workers_on)
        - Regular day (weekday): 3 orang kerja, 1 libur
        - Weekend: tetap 3 orang kerja, 1 libur (operasional 24/7)
        """
        # Semua hari tetap operasional
        return (True, 3)

    def generate_schedule(self, days: int = 56) -> tuple:
        """
        Generate jadwal shift untuk jumlah hari tertentu

        Args:
            days: Jumlah hari yang dijadwalkan (default 56 hari = 4 rotasi lengkap)

        Returns:
            Tuple (schedule_df, pivot_df): DataFrame jadwal detail dan pivot table
        """
        schedule = []

        # Inisialisasi shift awal untuk setiap pekerja
        # Worker 0: Pagi, Worker 1: Siang, Worker 2: Malam, Worker 3: Libur
        worker_current_shift = {}
        shift_assignments = ["Pagi", "Siang", "Malam", "Libur"]
        for i, worker in enumerate(self.workers):
            worker_current_shift[worker] = shift_assignments[i % 4]

        for day in range(days):
            current_date = self.start_date + timedelta(days=day)

            # Assign shift untuk setiap pekerja hari ini
            for worker in self.workers:
                shift = worker_current_shift[worker]

                if shift == "Libur":
                    schedule.append({
                        "Tanggal": current_date.strftime("%Y-%m-%d"),
                        "Hari": current_date.strftime("%A"),
                        "Pekerja": worker,
                        "Shift": "Libur",
                        "Jam": "-",
                        "Hari_ke": day + 1,
                        "Periode": (day // self.rotation_cycle) + 1
                    })
                else:
                    jam = self.get_shift_hours(shift)

                    schedule.append({
                        "Tanggal": current_date.strftime("%Y-%m-%d"),
                        "Hari": current_date.strftime("%A"),
                        "Pekerja": worker,
                        "Shift": shift,
                        "Jam": jam,
                        "Hari_ke": day + 1,
                        "Periode": (day // self.rotation_cycle) + 1
                    })

            # Rotasi shift setiap 5 hari dengan pola 2 sesi
            # Pagi -> Malam, Malam -> Siang, Siang -> Libur, Libur -> Pagi
            if (day + 1) % self.rotation_cycle == 0:
                new_shifts = {}
                for worker in self.workers:
                    current = worker_current_shift[worker]
                    if current == "Pagi":
                        new_shifts[worker] = "Malam"
                    elif current == "Malam":
                        new_shifts[worker] = "Siang"
                    elif current == "Siang":
                        new_shifts[worker] = "Libur"
                    elif current == "Libur":
                        new_shifts[worker] = "Pagi"

                worker_current_shift = new_shifts

        # Buat DataFrame detail
        schedule_df = pd.DataFrame(schedule)

        # Buat pivot table untuk visualisasi
        pivot_data = []
        for day in range(days):
            current_date = self.start_date + timedelta(days=day)
            day_schedule = schedule_df[schedule_df["Hari_ke"] == day + 1]

            pagi = day_schedule[day_schedule["Shift"] == "Pagi"]["Pekerja"].tolist()
            siang = day_schedule[day_schedule["Shift"] == "Siang"]["Pekerja"].tolist()
            malam = day_schedule[day_schedule["Shift"] == "Malam"]["Pekerja"].tolist()
            libur = day_schedule[day_schedule["Shift"] == "Libur"]["Pekerja"].tolist()

            pivot_data.append({
                "Hari_ke": day + 1,
                "Tanggal": current_date.strftime("%Y-%m-%d"),
                "Hari": current_date.strftime("%a"),
                "Periode": (day // self.rotation_cycle) + 1,
                "Pagi (07-15)": pagi[0] if pagi else "-",
                "Siang (15-23)": siang[0] if siang else "-",
                "Malam (23-07)": malam[0] if malam else "-",
                "Libur": ", ".join(libur) if libur else "-"
            })

        pivot_df = pd.DataFrame(pivot_data)

        return schedule_df, pivot_df

    def get_shift_hours(self, shift: str) -> str:
        """Return jam kerja untuk setiap shift"""
        hours = {
            "Pagi": "07:00 - 15:00",
            "Siang": "15:00 - 23:00",
            "Malam": "23:00 - 07:00"
        }
        return hours.get(shift, "-")

    def print_summary(self, df: pd.DataFrame):
        """Cetak ringkasan jadwal"""
        print("\n" + "="*80)
        print("RINGKASAN JADWAL SHIFT")
        print("="*80)

        num_periods = df["Periode"].max()

        for worker in self.workers:
            worker_df = df[df["Pekerja"] == worker]
            total_days = len(worker_df)
            work_days = len(worker_df[worker_df["Shift"].isin(["Pagi", "Siang", "Malam"])])
            off_days = len(worker_df[worker_df["Shift"] == "Libur"])

            print(f"\n{worker}:")
            print(f"  Total hari: {total_days}")
            print(f"  Hari kerja: {work_days}")
            print(f"  Hari libur: {off_days}")

            # Hitung distribusi shift per periode
            print(f"\n  Distribusi per Periode (5 hari):")
            for period in range(1, num_periods + 1):
                period_df = worker_df[worker_df["Periode"] == period]
                shifts_in_period = period_df["Shift"].value_counts().to_dict()

                shift_summary = []
                for shift in ["Pagi", "Siang", "Malam", "Libur"]:
                    count = shifts_in_period.get(shift, 0)
                    if count > 0:
                        shift_summary.append(f"{shift}={count}")

                print(f"    Periode {period}: {', '.join(shift_summary)}")

        print("\n" + "="*80)

    def export_to_excel(self, schedule_df: pd.DataFrame, pivot_df: pd.DataFrame, filename: str = "jadwal_shift.xlsx"):
        """Export jadwal ke file Excel"""
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            # Sheet 1: Jadwal Visual (Pivot)
            pivot_df.to_excel(writer, sheet_name='Jadwal Visual', index=False)

            # Sheet 2: Jadwal Detail
            schedule_df.to_excel(writer, sheet_name='Jadwal Detail', index=False)

            # Buat sheet per pekerja
            for worker in self.workers:
                worker_df = schedule_df[schedule_df["Pekerja"] == worker]
                worker_df.to_excel(writer, sheet_name=worker[:30], index=False)

        print(f"\nJadwal berhasil diekspor ke: {filename}")


# ===== SIMULASI =====
if __name__ == "__main__":
    days = 7
    # Daftar pekerja
    workers = ["Andi", "Bobi", "Caca", "Dita"]

    # Inisialisasi scheduler
    scheduler = ShiftScheduler(
        rotation_cycle=days,
        socs=workers,
        start_date="2025-01-01"
    )

    print("="*80)
    print("SIMULASI SISTEM PENJADWALAN SHIFT")
    print("="*80)
    print(f"Pekerja: {', '.join(workers)}")
    print(f"Mulai: {scheduler.start_date.strftime('%Y-%m-%d')}")
    print(f"Pola: Operasional 24/7 (1 orang per shift, 1 libur setiap hari)")
    print(f"Shift: Pagi (07:00-15:00), Siang (15:00-23:00), Malam (23:00-07:00)")
    print(f"Rotasi: Shift tetap 7 hari, lalu rotasi Pagi→Malam→Siang→Libur→Pagi")
    print("="*80)

    # Generate jadwal untuk 56 hari (4 rotasi lengkap)
    schedule_df, pivot_df = scheduler.generate_schedule(days=56)

    # Tampilkan jadwal visual untuk 56 hari pertama
    print("\n" + "="*100)
    print("JADWAL VISUAL - PERIODE 1 (Hari 1-56)")
    print("="*100)
    print(pivot_df.head(56).to_string(index=False))

    # Cetak ringkasan
    scheduler.print_summary(schedule_df)

    # Export ke Excel (opsional, uncomment jika diperlukan)
    # scheduler.export_to_excel(schedule_df, pivot_df, "jadwal_shift_2025.xlsx")

    # Tampilkan perbandingan antar periode
    print("\n" + "="*100)
    print("PERBANDINGAN SHIFT ANTAR PERIODE")
    print("="*100)

    for period in range(1, 5):
        period_df = pivot_df[pivot_df["Periode"] == period]
        print(f"\nPERIODE {period} (Hari {(period-1)*scheduler.rotation_cycle + 1} - {period*scheduler.rotation_cycle}):")
        print(f"  Pagi  : {period_df['Pagi (07-15)'].iloc[0]}")
        print(f"  Siang : {period_df['Siang (15-23)'].iloc[0]}")
        print(f"  Malam : {period_df['Malam (23-07)'].iloc[0]}")
        print(f"  Libur : {period_df['Libur'].iloc[0]}")

    # Contoh: Lihat jadwal transisi antar periode
    print("\n" + "="*100)
    print(f"TRANSISI PERIODE 1 KE PERIODE 2 (Hari {scheduler.rotation_cycle - 1}-{scheduler.rotation_cycle + 2})")
    print("="*100)
    transition = pivot_df[(pivot_df["Hari_ke"] >= scheduler.rotation_cycle - 1) & (pivot_df["Hari_ke"] <= scheduler.rotation_cycle + 2)]
    print(transition.to_string(index=False))