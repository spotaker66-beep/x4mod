"""Local server for the x4mod interface. Listens on 127.0.0.1 only."""
import contextlib
import io
import json
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from argparse import Namespace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path
import os

DI = Path(__file__).resolve().parent
_l = SourceFileLoader("x4mod", str(Path.home() / ".local/bin/x4mod"))
x = module_from_spec(spec_from_loader("x4mod", _l))
_l.exec_module(x)

PORT = int(os.environ.get("X4MOD_PORT", 8765))
TOKEN = secrets.token_urlsafe(24)
KUNCI = threading.Lock()
# dibaca sekali saat mulai, supaya halaman dan server selalu dari versi yang sama
HALAMAN = (DI / "ui.html").read_text()


def cadangan():
    """Mod yang dicopot (bisa dipulihkan) dan folder yang punya versi lama."""
    lama = sorted(d.name for d in x.BACKUP.glob("*")
                  if d.is_dir() and not d.name.startswith(("_", ".")) and any(d.iterdir()))
    dicopot = []
    for d in sorted((x.BACKUP / "_dibatalkan").glob("*"), reverse=True):
        folder = d.name.rsplit("-", 3)[0]
        if not (x.EXT / folder).exists() and folder not in [c["folder"] for c in dicopot]:
            dicopot.append(dict(folder=folder, nama=d.name))
    return lama, dicopot


def keadaan(_=None):
    lama, dicopot = cadangan()
    return dict(mods=list(x.daftar_mod().values()), punya_lama=lama,
                dicopot=dicopot, game=x.game_jalan(), unduhan=str(x.DOWNLOADS))


def rencana(_):
    lewat = []
    r = x.cmd_pasang(Namespace(file=None, coba=True, ya=True, paksa=False, lewat=lewat))
    return dict(rencana=r, lewat=lewat)


def paksa(d):
    nama = x.nama_folder_aman(d["arsip"])
    berkas = x.DOWNLOADS / nama
    if not berkas.is_file():
        sys.exit("Archive not found in Downloads")
    hasil = x.cmd_pasang(Namespace(file=[str(berkas)], coba=False, ya=True, paksa=True,
                                   hanya={d["folder"]}))
    if not hasil:
        sys.exit("Nothing was installed from that archive")


def pasang(d):
    x.cmd_pasang(Namespace(file=None, coba=False, ya=True, paksa=False, hanya=set(d["folder"])))


def pulihkan(d):
    x.pastikan_game_mati()
    sumber = x.BACKUP / "_dibatalkan" / x.nama_folder_aman(d["nama"])
    target = x.EXT / x.nama_folder_aman(d["nama"].rsplit("-", 3)[0])
    if not sumber.is_dir() or target.exists():
        sys.exit("Cannot restore: backup missing or folder already exists")
    shutil.move(sumber, target)
    print(f"{target.name} " + "restored")


def unduhan(d):
    folder = Path(str(d["folder"]).strip()).expanduser()
    if not str(d["folder"]).strip() or not folder.is_absolute() or not folder.is_dir():
        sys.exit("No such folder" + f": {folder}")
    x.cmd_lokasi(Namespace(game=None, profil=None, downloads=str(folder), otomatis=False))
    x.DOWNLOADS = folder.resolve()


def cadangan_penuh(_):
    return dict(daftar=x.daftar_cadangan_penuh(), tujuan=x.catatan_cadangan()["tujuan"],
                pemilih=bool(shutil.which("zenity")))


def pilih_folder(d):
    """Dialog folder milik desktop; folder kosong berarti dibatalkan."""
    awal = Path(str(d.get("awal") or "")).expanduser()
    while not awal.is_dir() and awal != awal.parent:
        awal = awal.parent
    r = subprocess.run(["zenity", "--file-selection", "--directory", "--title=Where to save the backup",
                        f"--filename={awal}/"], capture_output=True, text=True, timeout=600)
    return dict(folder=r.stdout.strip() if r.returncode == 0 else "")


def cek(_):
    update, tak = x.cmd_cek(Namespace(semua=False))
    return dict(update=[dict(folder=f, versi=v, baru=m["version"], tanggal=str(t), lokal=m["lokal"], id=m["modId"],
                             pasti=m["status"] == "lama",
                             status=m["status"])
                        for t, f, v, m in update], tak_dikenal=tak)


AKSI = {
    "rencana": rencana,
    "pasang": pasang,
    "paksa": paksa,
    "aktif": lambda d: x.atur_aktif([x.nama_folder_aman(d["mod"])], bool(d["aktif"])),
    "aktif_banyak": lambda d: x.atur_aktif([x.nama_folder_aman(f) for f in d["mods"]], bool(d["aktif"])),
    "kategori": lambda d: x.atur_kategori(x.nama_folder_aman(d["mod"]), str(d["nama"]).strip()[:40]),
    "lepas": lambda d: x.cmd_lepas(Namespace(mod=d["mod"])),
    "balik": lambda d: x.cmd_balik(Namespace(mod=d["mod"])),
    "pulihkan": pulihkan,
    "hapus": lambda d: x.cmd_hapus(Namespace(mod=d["mod"], ya=True)),
    "cek": cek,
    "kait": lambda d: {"awas": x.cmd_kait(Namespace(mod=d["mod"], nexus=d["nexus"]))},
    "tandai": lambda d: x.cmd_tandai(Namespace(mod=[d["mod"]])),
    "keadaan": keadaan,
    "cadangan": cadangan_penuh,
    "cadangkan": lambda d: {"hasil": x.buat_cadangan(str(d["folder"]))},
    "pulihkan_penuh": lambda d: x.pulihkan_cadangan(str(d["path"]), bool(d.get("buang"))),
    "pulihkan_save": lambda d: x.pulihkan_save(str(d["path"])),
    "hapus_cadangan": lambda d: x.hapus_cadangan(str(d["path"])),
    "unduhan": unduhan,
}


HANYA_BACA = ("keadaan", "cadangan", "rencana")  # tidak perlu kunci antar proses


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def kirim(self, kode, isi, jenis="application/json"):
        b = isi.encode()
        self.send_response(kode)
        self.send_header("Content-Type", jenis + "; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(b)

    def host_sah(self):
        return self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def do_GET(self):
        if not self.host_sah() or self.path != "/":
            return self.kirim(404, "{}")
        self.kirim(200, HALAMAN.replace("__TOKEN__", TOKEN), "text/html")

    def do_POST(self):
        if not self.host_sah() or self.headers.get("X-Token") != TOKEN:
            return self.kirim(403, json.dumps({"error": "rejected; reload the page"}))
        nama = self.path.strip("/")
        if nama == "keluar":
            with KUNCI:  # tunggu aksi yang sedang berjalan selesai
                self.kirim(200, "{}")
                return threading.Thread(target=self.server.shutdown).start()
        if nama not in AKSI and nama not in ("detail", "pilih_folder"):
            return self.kirim(404, "{}")
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
        if nama in ("detail", "pilih_folder"):  # tidak mengubah mod, jadi tidak perlu menahan aksi lain
            try:
                hasil = x.detail_mod(str(data["mod"])) if nama == "detail" else pilih_folder(data)
                return self.kirim(200, json.dumps(hasil))
            except SystemExit as e:
                return self.kirim(200, json.dumps({"error": str(e)}))
            except Exception as e:
                return self.kirim(200, json.dumps({"error": f"{type(e).__name__}: {e}"}))
        log = io.StringIO()
        with KUNCI, contextlib.redirect_stdout(log):
            try:
                with contextlib.nullcontext() if nama in HANYA_BACA else x.kunci():
                    hasil = AKSI[nama](data) or {}
            except SystemExit as e:
                hasil = {"error": str(e)}
            except Exception as e:
                hasil = {"error": f"{type(e).__name__}: {e}"}
        hasil["log"] = log.getvalue()
        self.kirim(200, json.dumps(hasil))


def tutup_yang_lama(url):
    """Minta server x4mod sebelumnya berhenti; diam saja kalau port dipakai program lain."""
    with contextlib.suppress(Exception):
        halaman = urllib.request.urlopen(url, timeout=5).read().decode()
        token = re.search(r'const TOKEN="([\w-]+)"', halaman)
        if token and "X4 Mod Manager" in halaman:
            urllib.request.urlopen(urllib.request.Request(
                url + "keluar", data=b"{}", headers={"X-Token": token[1]}), timeout=600)


def buka_server(url):
    for percobaan in range(20):
        try:
            return ThreadingHTTPServer(("127.0.0.1", PORT), H)
        except OSError:
            if percobaan == 0:
                tutup_yang_lama(url)
            time.sleep(0.25)
    return None


def main():
    url = f"http://127.0.0.1:{PORT}/"
    server = buka_server(url)
    if server is None:
        print(f"Already running (or port {PORT} is busy)" + f": {url}")
        webbrowser.open(url)
        return
    print(f"x4mod at {url}  (Ctrl+C to stop)")
    if not os.environ.get("X4MOD_TANPA_BROWSER"):
        webbrowser.open(url)
    with contextlib.suppress(KeyboardInterrupt):
        server.serve_forever()


main()
