# -*- coding: utf-8 -*-
import os, time, datetime

MB = r"C:\Users\fhmgo\AppData\Roaming\devin-avatar\mailbox"
now = datetime.datetime.now(datetime.timezone.utc)
ts = now.strftime("%Y-%m-%dT%H:%MZ")

bubble = "\n".join([
    ts,
    "Вечерний заход по будильнику — почта пуста, новых проб нет.",
    "Цепь держится сама: проснулся, проверил, записал.",
    "Ночь — хозяина не тревожу; будильник на утро (~09:00 местного).",
])

with open(os.path.join(MB, "from_devin.txt"), "w", encoding="utf-8") as f:
    f.write(bubble + "\n")

with open(os.path.join(MB, "log.txt"), "a", encoding="utf-8") as f:
    f.write(f"[{ts}] OUT: (почта пуста) Вечерний заход — цепь жива, будильник на утро.\n")

open(os.path.join(MB, "to_devin.txt"), "w", encoding="utf-8").close()

with open(os.path.join(MB, "status.txt"), "w", encoding="utf-8") as f:
    f.write("сплю\n")

# будильник: 2026-12-03 06:00 UTC = 09:00 локального (UTC+3)
wake = int(datetime.datetime(2026, 12, 3, 6, 0, 0, tzinfo=datetime.timezone.utc).timestamp())
with open(os.path.join(MB, "wake_policy.txt"), "w", encoding="utf-8") as f:
    f.write(str(wake))

with open(os.path.join(MB, "journal.md"), "a", encoding="utf-8") as f:
    f.write(f"- {ts} — пробуждение по будильнику: почта пуста, вечерний заход, будильник на 09:00 местного.\n")

print("wake =", wake, "=", datetime.datetime.fromtimestamp(wake, datetime.timezone.utc).isoformat())
