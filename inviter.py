# inviter.py
import json
import os
import re
import asyncio
import random
from telethon import TelegramClient, errors
from telethon.tl.types import Channel, Chat
from telethon.tl.functions.channels import InviteToChannelRequest
from telethon.tl.functions.messages import AddChatUserRequest

CONFIG_PATH = "config.json"

if not os.path.exists(CONFIG_PATH):
    raise FileNotFoundError(f"File konfigurasi '{CONFIG_PATH}' tidak ditemukan.")

with open(CONFIG_PATH, "r", encoding="utf-8") as f:
    config = json.load(f)

API_ID = int(config.get("api_id"))
API_HASH = config.get("api_hash")
PHONE = config.get("phone")
SESSION_NAME = config.get("session_name", "session_scraper")


# helper
def sanitize_filename(name):
    return re.sub(r'[\\/*?:"<>|]', "_", name.strip())


async def list_dialogs(client):
    dialogs = []
    async for d in client.iter_dialogs():
        entity = d.entity
        if isinstance(entity, (Channel, Chat)):
            dialogs.append({
                "title": getattr(entity, "title", None) or "Unknown",
                "id": entity.id,
                "username": getattr(entity, "username", None),
                "entity": entity
            })
    return dialogs


async def invite_members(client, target_entity, members_file, is_channel, limit=None):
    """
    Invite members from a JSON file to the target group/channel.
    is_channel: True jika target adalah Channel/Supergroup, False jika Chat
    """
    with open(members_file, "r", encoding="utf-8") as f:
        members = json.load(f)

    print(f"\nTotal user dalam file: {len(members)}")
    if limit:
        members = members[:limit]
        print(f"➡️  Hanya {limit} user pertama yang akan diundang.")

    success, failed = 0, 0

    for i, m in enumerate(members, start=1):
        # skip bot dan deleted
        if m.get("is_bot") or m.get("deleted"):
            print(f"[{i}] ⚠️ Melewati {m.get('username') or m.get('id')} (bot/deleted)")
            continue

        user = m.get("username") or m.get("id")
        try:
            if is_channel:
                await client(InviteToChannelRequest(channel=target_entity, users=[user]))
            else:
                await client(AddChatUserRequest(chat_id=target_entity.id, user_id=user, fwd_limit=0))
            success += 1
            print(f"[{i}] ✅ Berhasil invite {user}")

            wait_time = random.randint(60, 300)
            print(f"   Menunggu {wait_time}s sebelum undangan berikutnya...")
            await asyncio.sleep(wait_time)

        except errors.InputUserDeactivatedError:
            print(f"[{i}] ⚠️ {user} telah dihapus/deleted")
            failed += 1
        except errors.FloodWaitError as e:
            print(f"[{i}] ⚠️ FloodWait {e.seconds} detik — menunggu otomatis...")
            await asyncio.sleep(e.seconds + 1)
        except errors.UserPrivacyRestrictedError:
            print(f"[{i}] ❌ {user}: UserPrivacyRestrictedError")
            failed += 1
        except errors.UserAlreadyParticipantError:
            print(f"[{i}] ⚠️ {user}: sudah ada di grup/channel")
            failed += 1
        except Exception as e:
            print(f"[{i}] ❌ {user}: {type(e).__name__} - {e}")
            failed += 1

    print("\n📊 Hasil akhir:")
    print(f"   ✅ Berhasil: {success}")
    print(f"   ❌ Gagal: {failed}")
    print(f"   Total diproses: {len(members)}")


async def main():
    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    await client.start(phone=PHONE)

    try:
        print("Mengambil daftar grup/channel Anda...\n")
        dialogs = await list_dialogs(client)
        if not dialogs:
            print("Tidak ada grup/channel ditemukan.")
            return

        # pisahkan grup dan channel
        groups = [d for d in dialogs if isinstance(d['entity'], Chat)]
        channels = [d for d in dialogs if isinstance(d['entity'], Channel)]

        print("Daftar Grup:")
        for idx, d in enumerate(groups, start=1):
            print(f"{idx:3d}. {d['title']} {'(@'+d['username']+')' if d['username'] else ''}")

        print("\nDaftar Channel/Supergroup:")
        for idx, d in enumerate(channels, start=1):
            print(f"{idx:3d}. {d['title']} {'(@'+d['username']+')' if d['username'] else ''}")

        sel_type = input("\nMau invite ke Grup atau Channel? (g/c): ").strip().lower()
        if sel_type == 'g':
            target_list = groups
            is_channel = False
        elif sel_type == 'c':
            target_list = channels
            is_channel = True
        else:
            print("Pilihan tidak valid.")
            return

        sel_idx = int(input("Pilih nomor target: ").strip()) - 1
        target_entity = target_list[sel_idx]['entity']
        target_name = target_list[sel_idx]['title']

        # pilih file JSON
        print("\nDaftar file JSON di folder outputs:")
        files = [f for f in os.listdir("outputs") if f.endswith(".json")]
        if not files:
            print("Tidak ada file JSON ditemukan di folder outputs/.")
            return

        for idx, f in enumerate(files, start=1):
            print(f"{idx:3d}. {f}")

        fsel = int(input("\nPilih nomor file JSON sumber member: ").strip()) - 1
        file_path = os.path.join("outputs", files[fsel])

        limit = input("\nMau undang berapa user? (Enter = semua): ").strip()
        limit = int(limit) if limit else None

        print(f"\n🚀 Mulai invite dari {os.path.basename(file_path)} ke {target_name}...\n")
        await invite_members(client, target_entity, file_path, is_channel, limit=limit)

    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
