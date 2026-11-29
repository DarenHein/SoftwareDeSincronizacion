import sys
from pathlib import Path
from typing import Dict, List
import mutagen
from mutagen.easyid3 import EasyID3
from mutagen.flac import FLAC
from mutagen.mp4 import MP4

# ==========================================
# CONFIGURACION MANUAL
# ==========================================
# Cambia esta ruta por la carpeta o archivo que deseas etiquetar
TARGET_PATH = Path("/Volumes/MEMORIASD/MUSICA/The Beatles/Please Please Me")

# Define los metadatos que deseas aplicar. 
# Si quieres dejar alguno vacio, simplemente borra el texto o comenta la linea.
METADATA = {
    "artist": "The Beatles",
    "albumartist": "The Beatles",
    "album": "Please Please Me",
    "date": "Unkcown",
    "genre": "Rock",
}
# ==========================================

SUPPORTED_EXTENSIONS = {".flac", ".m4a", ".alac", ".mp3", ".ogg"}


def get_audio_files(target_path: Path) -> List[Path]:
    """Obtiene una lista ordenada de archivos de audio soportados."""
    if target_path.is_file():
        return [target_path] if target_path.suffix.lower() in SUPPORTED_EXTENSIONS else []
    
    if target_path.is_dir():
        return sorted([
            file for file in target_path.iterdir()
            if file.is_file() and file.suffix.lower() in SUPPORTED_EXTENSIONS
        ])
    
    return []


def apply_mp4_alac_tags(file_path: Path, metadata: Dict[str, str], track_num: int, total_tracks: int) -> None:
    """Aplica etiquetas atomicas especificas para contenedores MP4/M4A/ALAC."""
    audio = MP4(file_path)
    if audio.tags is None:
        audio.add_tags()

    mp4_map = {
        "artist": "\xa9ART",
        "albumartist": "aART",
        "album": "\xa9alb",
        "date": "\xa9day",
        "genre": "\xa9gen",
    }

    for key, atom in mp4_map.items():
        if key in metadata and metadata[key]:
            audio.tags[atom] = [metadata[key]]

    audio.tags["trkn"] = [(track_num, total_tracks)]
    audio.save()


def apply_standard_tags(file_path: Path, metadata: Dict[str, str], track_num: int, total_tracks: int) -> None:
    """Aplica etiquetas Vorbis/ID3 para FLAC, OGG y MP3."""
    audio = mutagen.File(file_path, easy=True)
    if audio is None:
        raise ValueError(f"Formato no reconocido por mutagen: {file_path.name}")

    if audio.tags is None:
        audio.add_tags()

    for key, value in metadata.items():
        if value:
            audio[key] = value

    audio["tracknumber"] = f"{track_num}/{total_tracks}"
    audio.save()


def process_batch(files: List[Path], metadata: Dict[str, str]) -> None:
    """Itera sobre los archivos y delega el etiquetado segun el contenedor."""
    total = len(files)
    for index, file_path in enumerate(files, start=1):
        try:
            ext = file_path.suffix.lower()
            if ext in {".m4a", ".alac"}:
                apply_mp4_alac_tags(file_path, metadata, index, total)
            else:
                apply_standard_tags(file_path, metadata, index, total)
            print(f"[OK] ({index}/{total}) {file_path.name}")
        except Exception as e:
            print(f"[ERROR] {file_path.name}: {e}")


def main() -> None:
    target_path = TARGET_PATH.expanduser().resolve()

    if not target_path.exists():
        print(f"[ERROR] La ruta no existe: {target_path}")
        sys.exit(1)

    audio_files = get_audio_files(target_path)
    if not audio_files:
        print("[AVISO] No se encontraron archivos de audio soportados en la ruta.")
        sys.exit(0)

    # Filtrar metadatos vacios
    clean_metadata = {k: v.strip() for k, v in METADATA.items() if v and v.strip()}
    if not clean_metadata:
        print("[AVISO] No hay metadatos definidos en el diccionario. Operacion cancelada.")
        sys.exit(0)

    print(f"Archivos detectados ({len(audio_files)}):")
    for f in audio_files:
        print(f"  - {f.name}")

    print("\nAplicando etiquetas...")
    process_batch(audio_files, clean_metadata)
    print("\nProceso finalizado.")


if __name__ == "__main__":
    main()