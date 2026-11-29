import os
import io
import gzip
import bz2
import tarfile
import hashlib
import ar

DEBS_DIR = "debs"

RELEASE_HEADER = """Origin: My Custom Repo
Label: My Custom Repo
Suite: stable
Version: 1.0
Codename: ios
Architectures: iphoneos-arm iphoneos-arm64
Components: main
Description: Личный репозиторий для Sileo
"""

def extract_control(deb_path):
    with open(deb_path, "rb") as f:
        archive = ar.Archive(f)
        for entry in archive:
            if entry.name.startswith("control.tar"):
                data = archive.open(entry, "rb").read()
                with tarfile.open(fileobj=io.BytesIO(data)) as tar:
                    for member in tar.getmembers():
                        if member.name.endswith("control") and not member.isdir():
                            return tar.extractfile(member).read().decode("utf-8").strip()
    raise RuntimeError(f"Файл control не найден внутри {deb_path}")

def get_hashes(data: bytes):
    return {
        "MD5sum": hashlib.md5(data).hexdigest(),
        "SHA1": hashlib.sha1(data).hexdigest(),
        "SHA256": hashlib.sha256(data).hexdigest(),
    }

def main():
    packages_entries = []

    for root, _, files in os.walk(DEBS_DIR):
        for file in sorted(files):
            if not file.endswith(".deb"):
                continue
            full_path = os.path.join(root, file)
            rel_path = "./" + os.path.relpath(full_path, ".").replace("\\", "/")

            with open(full_path, "rb") as f:
                deb_bytes = f.read()

            control_text = extract_control(full_path)
            hashes = get_hashes(deb_bytes)

            entry = (
                f"{control_text}\n"
                f"Filename: {rel_path}\n"
                f"Size: {len(deb_bytes)}\n"
                f"MD5sum: {hashes['MD5sum']}\n"
                f"SHA1: {hashes['SHA1']}\n"
                f"SHA256: {hashes['SHA256']}"
            )
            packages_entries.append(entry)

    packages_raw = ("\n\n".join(packages_entries) + "\n").encode("utf-8")

    with open("Packages", "wb") as f:
        f.write(packages_raw)
    with gzip.open("Packages.gz", "wb", compresslevel=9) as f:
        f.write(packages_raw)
    with bz2.open("Packages.bz2", "wb", compresslevel=9) as f:
        f.write(packages_raw)

    md5_lines = ["MD5Sum:"]
    sha256_lines = ["SHA256:"]

    for fname in ("Packages", "Packages.bz2", "Packages.gz"):
        with open(fname, "rb") as f:
            b = f.read()
        md5_lines.append(f" {hashlib.md5(b).hexdigest()} {len(b)} {fname}")
        sha256_lines.append(f" {hashlib.sha256(b).hexdigest()} {len(b)} {fname}")

    release_content = (
        RELEASE_HEADER
        + "\n".join(md5_lines) + "\n"
        + "\n".join(sha256_lines) + "\n"
    )

    with open("Release", "w", encoding="utf-8", newline="\n") as f:
        f.write(release_content)

    print(f"Готово! Собрано пакетов: {len(packages_entries)}")

if __name__ == "__main__":
    main()