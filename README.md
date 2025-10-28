# Telegram Member Inviter

Project ini adalah skrip Python untuk mengundang/memberikan invite anggota ke grup atau channel Telegram secara otomatis menggunakan [Telethon](https://github.com/LonamiWebs/Telethon).

## Fitur

- Mengambil daftar grup dan channel Telegram Anda.
- Memilih target grup/channel untuk mengundang anggota.
- Mengundang anggota dari file JSON hasil scraping ke grup/channel.
- Penanganan error seperti FloodWait, UserPrivacyRestricted, dan lainnya.
- Delay otomatis antar undangan untuk menghindari spam.

## Persiapan

1. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

2. **Buat file `config.json` di folder utama:**

   ```json
   {
     "api_id": "YOUR_API_ID",
     "api_hash": "YOUR_API_HASH",
     "phone": "YOUR_PHONE_NUMBER",
     "session_name": "session_scraper"
   }
   ```

   - Dapatkan `api_id` dan `api_hash` dari [my.telegram.org](https://my.telegram.org).

3. **Siapkan file anggota hasil scraping di folder `outputs/` dengan format JSON.**
   - File harus berisi list user, contoh:
     ```json
     [
       {
         "id": 123456789,
         "username": "user1",
         "is_bot": false,
         "deleted": false
       },
       {
         "id": 987654321,
         "username": "user2",
         "is_bot": false,
         "deleted": false
       }
     ]
     ```

## Cara Menjalankan

1. Jalankan skrip:

   ```bash
   python inviter.py
   ```

2. Ikuti instruksi di terminal:
   - Pilih target grup/channel.
   - Pilih file JSON sumber anggota.
   - Tentukan jumlah user yang ingin diundang (atau tekan Enter untuk semua).
   - Proses undangan akan berjalan otomatis.

## Catatan Penting

- **Gunakan API Telegram Anda sendiri. Jangan membagikan API ID/API Hash.**
- **Jangan gunakan untuk spam! Telegram dapat membatasi akun Anda jika terlalu banyak undangan dalam waktu singkat.**
- **Delay antar undangan sudah diatur otomatis, namun tetap gunakan dengan bijak.**
- **Pastikan file `config.json` dan file anggota JSON sudah benar sebelum menjalankan.**

## Lisensi

MIT License.
