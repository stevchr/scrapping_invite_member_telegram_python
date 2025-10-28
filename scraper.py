# scraper.py
import json
import os
import re
import asyncio
from telethon import TelegramClient, errors
from telethon.tl.types import Channel, Chat
from datetime import datetime

# ==== BACA DATA DARI config.json ====
CONFIG_PATH = "config.json"

if not os.path.exists(CONFIG_PATH):
    raise FileNotFoundError(f"File konfigurasi '{CONFIG_PATH}' tidak ditemukan.")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    config = json.load(f)

API_ID = config.get("api_id")
API_HASH = config.get("api_hash")
PHONE = config.get("phone")
SESSION_NAME = config.get("session_name", "session_scraper")

# validasi sederhana
if API_ID is None or API_HASH is None:
    raise ValueError("config.json harus mengandung 'api_id' dan 'api_hash'.")
try:
    API_ID = int(API_ID)
except Exception:
    raise ValueError("api_id harus berupa angka (integer).")
API_HASH = str(API_HASH).strip()

# helper: sanitize filename
def sanitize_filename(name):
    name = name.strip()
    name = re.sub(r'[\\/*?:"<>|]', '_', name)
    name = re.sub(r'\s+', '_', name)
    if not name:
        name = 'telegram_target'
    return name

def is_group_entity(entity):
    # Chat (old groups) OR Channel with megagroup=True (supergroup)
    try:
        return isinstance(entity, Chat) or (isinstance(entity, Channel) and getattr(entity, 'megagroup', False))
    except Exception:
        return False

def is_channel_entity(entity):
    # Channel that is not megagroup -> broadcast channel
    try:
        return isinstance(entity, Channel) and not getattr(entity, 'megagroup', False)
    except Exception:
        return False

async def list_joined_dialogs(client, filter_type='all'):
    """
    filter_type: 'all' | 'groups' | 'channels'
    """
    dialogs = []
    async for d in client.iter_dialogs():
        try:
            entity = d.entity
            keep = False
            if filter_type == 'all':
                if isinstance(entity, (Channel, Chat)):
                    keep = True
            elif filter_type == 'groups':
                if is_group_entity(entity):
                    keep = True
            elif filter_type == 'channels':
                if is_channel_entity(entity):
                    keep = True

            if not keep:
                continue

            title = getattr(entity, 'title', None) or getattr(d, 'name', None) or 'Unknown'
            username = getattr(entity, 'username', None)
            participants = getattr(entity, 'participants_count', None)
            dialogs.append({
                'title': title,
                'username': username,
                'id': entity.id,
                'entity': entity,
                'participants_count': participants
            })
        except Exception as e:
            # jangan biarkan satu dialog bermasalah menghentikan proses
            print(f"  ⚠️ Gagal membaca dialog: {e}")
            continue
    return dialogs

def parse_selection(text, max_index):
    text = (text or "").strip().lower()
    if not text:
        return []
    if text in ('all', '*'):
        return list(range(max_index))
    parts = re.split(r'[,\s]+', text)
    result = set()
    for p in parts:
        if '-' in p:
            try:
                a, b = p.split('-', 1)
                a_i = int(a) - 1
                b_i = int(b) - 1
                a_i = max(0, a_i)
                b_i = min(max_index-1, b_i)
                if a_i <= b_i:
                    result.update(range(a_i, b_i+1))
            except:
                continue
        else:
            try:
                i = int(p) - 1
                if 0 <= i < max_index:
                    result.add(i)
            except:
                continue
    return sorted(result)

async def fetch_and_save_participants(client, entity, title, username=None, output_dir='outputs'):
    os.makedirs(output_dir, exist_ok=True)

    # Tambahkan timestamp supaya tidak overwrite default
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = sanitize_filename(f"{title}_{timestamp}.json")
    path = os.path.join(output_dir, fname)

    participants_data = []
    print("="*60)
    print(f"-> Mengambil peserta dari: {title} ({'@'+username if username else 'id:'+str(entity.id)})")
    print("="*60)

    # gunakan loop untuk menangani FloodWait tanpa rekursi
    while True:
        try:
            participants = await client.get_participants(entity, limit=None)
            break
        except errors.FloodWaitError as e:
            print(f"   FloodWait: harus menunggu {e.seconds} detik. Menunggu...")
            await asyncio.sleep(e.seconds + 1)
        except Exception as e:
            print("   Error saat mengambil peserta:", type(e).__name__, e)
            return

    # === Filter hanya user normal ===
    filtered_users = []
    for p in participants:
        is_bot = getattr(p, "bot", False)
        is_deleted = getattr(p, "deleted", False) or (
            getattr(p, "first_name", "") == "Deleted Account"
        )
        if is_bot or is_deleted:
            continue  # skip
        filtered_users.append(p)

    print(f"   Total peserta: {len(participants)} | Disimpan: {len(filtered_users)} (tanpa bot & deleted)")

    participants_data = []

    for p in filtered_users:
        item = {
            'id': p.id,
            'username': getattr(p, 'username', None),
            'first_name': getattr(p, 'first_name', None),
            'last_name': getattr(p, 'last_name', None),
            'phone': getattr(p, 'phone', None),
            'is_bot': getattr(p, 'bot', False),
            'status': type(getattr(p, 'status', None)).__name__ if getattr(p, 'status', None) else None
        }
        participants_data.append(item)

    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(participants_data, f, ensure_ascii=False, indent=2)
        print(f"   Disimpan ke: {path}")
    except Exception as e:
        print("   Gagal menulis file:", e)

async def main():
    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    await client.start(phone=PHONE)
    try:
        # --- PILIH FILTER SEBELUM MEMBACA DIALOG ---
        print("Tampilkan apa? ketik 'groups' untuk grup, 'channels' untuk channel, atau 'all' untuk keduanya (default: all)")
        choice = input("Pilih (groups/channels/all): ").strip().lower()
        if choice not in ('groups', 'channels', 'all'):
            choice = 'all'

        print(f"\nMengambil daftar '{choice}' yang Anda ikuti...")
        dialogs = await list_joined_dialogs(client, filter_type=choice)
        if not dialogs:
            print("Tidak ada grup atau channel yang ditemukan sesuai filter ini.")
            return

        # tampilkan daftar
        print("\nDaftar grup/channel (masukkan nomor untuk memilih; contoh: 1,3-5 atau 'all'):\n")
        for idx, d in enumerate(dialogs, start=1):
            title = d['title']
            username = d['username']
            cnt = d['participants_count']
            cnt_str = f"{cnt} peserta" if cnt is not None else "jumlah peserta tidak tersedia"
            print(f"{idx:3d}. {title}  {'(@'+username+')' if username else ''}  [{cnt_str}]  id={d['id']}")

        selection = input("\nPilih indeks (contoh: 1,3-4) atau 'all': ").strip()
        selected_indices = parse_selection(selection, len(dialogs))
        if not selected_indices:
            print("Tidak ada pilihan valid. Keluar.")
            return

        print(f"\nAnda memilih {len(selected_indices)} target. Memulai pengambilan peserta...\n")
        for i in selected_indices:
            d = dialogs[i]
            await fetch_and_save_participants(client, d['entity'], d['title'], d['username'])

        print("\nSelesai semua target.")
    finally:
        await client.disconnect()

if __name__ == '__main__':
    asyncio.run(main())
