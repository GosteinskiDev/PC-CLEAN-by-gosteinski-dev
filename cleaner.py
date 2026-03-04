from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Callable

from utils import write_log

StatusCb = Callable[[str], None]

def get_recent_path() -> Path:
    return Path(os.getenv("APPDATA", "")) / "Microsoft" / "Windows" / "Recent"


def get_d3d_cache_path() -> Path:
    return Path(os.getenv("LOCALAPPDATA", "")) / "D3DSCache"

def analyze(
    clean_temp: bool,
    clean_recycle: bool,
    clean_recent: bool,
    clean_shader: bool,
) -> dict:
    result = {
        "temp_items": 0,
        "temp_size": 0,
        "recycle_size": 0,
        "recent_items": 0,
        "recent_size": 0,
        "shader_items": 0,
        "shader_size": 0,
        "total_size": 0,
    }

    if clean_temp:
        for path in get_temp_paths():
            items, size = _scan_folder(path)
            result["temp_items"] += items
            result["temp_size"] += size

    if clean_recycle:
        result["recycle_size"] = get_recycle_bin_size()

    if clean_recent:
        items, size = _scan_folder(get_recent_path())
        result["recent_items"] = items
        result["recent_size"] = size

    if clean_shader:
        items, size = _scan_folder(get_d3d_cache_path())
        result["shader_items"] = items
        result["shader_size"] = size

    result["total_size"] = (
        result["temp_size"]
        + result["recycle_size"]
        + result["recent_size"]
        + result["shader_size"]
    )
    return result

def _safe_size(path: Path) -> int:
    try:
        return path.stat().st_size
    except Exception:
        return 0


def _dir_size(path: Path) -> int:
    total = 0
    try:
        for root, _, files in os.walk(path, topdown=True):
            for name in files:
                file_path = Path(root) / name
                total += _safe_size(file_path)
    except Exception:
        pass
    return total


def _scan_folder(path: Path) -> tuple[int, int]:
    count = 0
    size = 0

    if not path.exists():
        return count, size

    try:
        for item in path.iterdir():
            count += 1
            if item.is_file():
                size += _safe_size(item)
            elif item.is_dir():
                size += _dir_size(item)
    except Exception:
        pass

    return count, size


def _delete_folder_contents(path: Path, status_cb: StatusCb | None = None) -> tuple[int, int, int]:
    """
    Retorna: (itens_removidos, bytes_liberados, erros)
    """
    removed = 0
    freed = 0
    errors = 0

    if not path.exists():
        return removed, freed, errors

    try:
        for item in path.iterdir():
            try:
                if item.is_file() or item.is_symlink():
                    file_size = _safe_size(item)
                    item.unlink(missing_ok=True)
                    removed += 1
                    freed += file_size
                elif item.is_dir():
                    dir_size = _dir_size(item)
                    shutil.rmtree(item, ignore_errors=False)
                    removed += 1
                    freed += dir_size
            except Exception as e:
                errors += 1
                if status_cb:
                    status_cb(f"Falha ao remover {item}: {e}")
    except Exception as e:
        errors += 1
        if status_cb:
            status_cb(f"Erro ao acessar pasta {path}: {e}")

    return removed, freed, errors


def get_temp_paths() -> list[Path]:
    user_temp = Path(os.getenv("TEMP", ""))
    windows_temp = Path(os.getenv("WINDIR", r"C:\Windows")) / "Temp"

    paths = []
    if str(user_temp):
        paths.append(user_temp)
    paths.append(windows_temp)

    # Remove duplicados
    unique = []
    seen = set()
    for p in paths:
        p_str = str(p).lower()
        if p_str not in seen:
            seen.add(p_str)
            unique.append(p)
    return unique


def get_recycle_bin_size() -> int:
    cmd = (
        "$sum = (Get-ChildItem -Path 'C:\\$Recycle.Bin' -Force -Recurse "
        "-ErrorAction SilentlyContinue | Measure-Object -Property Length -Sum).Sum; "
        "if ($null -eq $sum) { 0 } else { [int64]$sum }"
    )

    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", cmd],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        out = res.stdout.strip()
        return int(out) if out else 0
    except Exception:
        return 0


def clear_recycle_bin(status_cb: StatusCb | None = None) -> tuple[bool, str]:
    cmd = "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", cmd],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if status_cb:
            status_cb("Lixeira esvaziada.")
        return True, "Lixeira esvaziada."
    except Exception as e:
        msg = f"Falha ao esvaziar lixeira: {e}"
        if status_cb:
            status_cb(msg)
        return False, msg


def cleanup(
    clean_temp: bool,
    clean_recycle: bool,
    clean_recent: bool,
    clean_shader: bool,
    status_cb: StatusCb | None = None,
) -> dict:
    removed_items = 0
    freed_bytes = 0
    errors = 0

    if clean_temp:
        for path in get_temp_paths():
            if status_cb:
                status_cb(f"Limpando: {path}")
            rem, freed, err = _delete_folder_contents(path, status_cb=status_cb)
            removed_items += rem
            freed_bytes += freed
            errors += err

    if clean_recycle:
        before = get_recycle_bin_size()
        ok, msg = clear_recycle_bin(status_cb=status_cb)
        if not ok:
            errors += 1
            write_log(msg)
        after = get_recycle_bin_size()
        freed_bytes += max(0, before - after)

    if clean_recent:
        recent_path = get_recent_path()
        if status_cb:
            status_cb(f"Limpando: {recent_path}")
        rem, freed, err = _delete_folder_contents(recent_path, status_cb=status_cb)
        removed_items += rem
        freed_bytes += freed
        errors += err

    if clean_shader:
        shader_path = get_d3d_cache_path()
        if status_cb:
            status_cb(f"Limpando: {shader_path}")
        rem, freed, err = _delete_folder_contents(shader_path, status_cb=status_cb)
        removed_items += rem
        freed_bytes += freed
        errors += err

    summary = {
        "removed_items": removed_items,
        "freed_bytes": freed_bytes,
        "errors": errors,
    }

    write_log(
        f"Cleanup finalizado | removidos={removed_items} | liberado={freed_bytes} bytes | erros={errors}"
    )
    return summary
