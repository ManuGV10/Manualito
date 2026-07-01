"""Servicio para gestionar almacenamiento en disco de manuales."""

from io import BytesIO
import shutil
from pathlib import Path

from PIL import Image, ImageOps
from fastapi import UploadFile

from pillow_heif import register_heif_opener
register_heif_opener()


class StorageService:
    """Encapsula operaciones de I/O para directorios y archivos de manuales.

    Args:
        base_storage: Ruta base donde se crean directorios por manual.
    """

    def __init__(self, base_storage: str):
        self.base_storage = Path(base_storage)

    def create_manual_dirs(self, manual_id: int) -> tuple[Path, Path, Path, Path]:
        """Crea los directorios estándar de un manual.

        Args:
            manual_id: Identificador del manual.

        Returns:
            tuple[Path, Path, Path, Path]: `(manual_dir, original_dir, pages_dir, processed_dir)`.
        """
        manual_dir = self.base_storage / f"manual_{manual_id}"
        original_dir = manual_dir / "original"
        pages_dir = manual_dir / "pages"
        processed_dir = manual_dir / "processed"

        original_dir.mkdir(parents=True, exist_ok=True)
        pages_dir.mkdir(parents=True, exist_ok=True)
        processed_dir.mkdir(parents=True, exist_ok=True)

        return manual_dir, original_dir, pages_dir, processed_dir

    def save_upload_file(self, file: UploadFile, destination_path: Path) -> None:
        """Guarda un `UploadFile` en la ruta de destino.

        Args:
            file: Archivo subido desde FastAPI.
            destination_path: Ruta final donde persistir el archivo.
        """
        destination_path.parent.mkdir(parents=True, exist_ok=True)

        file.file.seek(0) # Asegura que el cursor esté al inicio del archivo antes de copiar.

        with destination_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

    def get_manual_dirs(self, manual_id: int) -> tuple[Path, Path, Path, Path]:
        """Devuelve rutas estándar de un manual sin crearlas.

        Args:
            manual_id: Identificador del manual.

        Returns:
            tuple[Path, Path, Path, Path]: `(manual_dir, original_dir, pages_dir, processed_dir)`.
        """
        manual_dir = self.base_storage / f"manual_{manual_id}"
        original_dir = manual_dir / "original"
        pages_dir = manual_dir / "pages"
        processed_dir = manual_dir / "processed"
        return manual_dir, original_dir, pages_dir, processed_dir

    def get_original_dir(self, manual_id: int) -> Path:
        """Obtiene el directorio `original` de un manual.

        Args:
            manual_id: Identificador del manual.

        Returns:
            Path: Ruta al directorio de archivos originales.
        """
        return self.base_storage / f"manual_{manual_id}" / "original"

    def get_pages_dir(self, manual_id: int) -> Path:
        """Obtiene el directorio `pages` de un manual.

        Args:
            manual_id: Identificador del manual.

        Returns:
            Path: Ruta al directorio de páginas.
        """
        return self.base_storage / f"manual_{manual_id}" / "pages"

    def get_processed_dir(self, manual_id: int) -> Path:
        """Obtiene el directorio `processed` de un manual.

        Args:
            manual_id: Identificador del manual.

        Returns:
            Path: Ruta al directorio de procesados.
        """
        return self.base_storage / f"manual_{manual_id}" / "processed"

    def get_cover_path(self, manual_id: int) -> Path:
        """Obtiene la ruta de la portada canónica del manual.

        Args:
            manual_id: Identificador del manual.

        Returns:
            Path: Ruta al archivo `cover.png` del manual.
        """
        return self.base_storage / f"manual_{manual_id}" / "cover.png"

    def get_users_dir(self) -> Path:
        """Obtiene el directorio base de perfiles de usuario."""

        return self.base_storage / "users"

    def get_user_dir(self, user_id: int) -> Path:
        """Obtiene el directorio de almacenamiento de un usuario."""

        return self.get_users_dir() / f"user_{user_id}"

    def get_user_avatar_fs_path(self, user_id: int) -> Path:
        """Obtiene la ruta física del avatar canónico del usuario."""

        return self.get_user_dir(user_id) / "avatar.png"

    def get_user_avatar_public_path(self, user_id: int) -> str:
        """Obtiene la ruta pública servida por FastAPI para el avatar del usuario."""

        return f"/storage/users/user_{user_id}/avatar.png"

    def get_audio_dir(self, manual_id: int) -> Path:
        """Obtiene el directorio base de audios cacheados de un manual."""

        return self.base_storage / f"manual_{manual_id}" / "audio"

    def get_summary_audio_dir(self, manual_id: int) -> Path:
        """Obtiene el directorio de audios de resumen de un manual."""

        return self.get_audio_dir(manual_id) / "summary"

    def get_answer_audio_dir(self, manual_id: int) -> Path:
        """Obtiene el directorio de audios de respuestas de un manual."""

        return self.get_audio_dir(manual_id) / "answers"

    def clear_dir(self, path: Path) -> None:
        """Elimina el contenido de un directorio y lo recrea vacío.

        Args:
            path: Directorio a limpiar.
        """
        if path.exists() and path.is_dir():
            shutil.rmtree(path)
        path.mkdir(parents=True, exist_ok=True)

    def clear_manual_generated_dirs(self, manual_id: int) -> None:
        """Limpia directorios derivados de procesamiento de un manual.

        Args:
            manual_id: Identificador del manual.
        """
        self.clear_dir(self.get_pages_dir(manual_id))
        self.clear_dir(self.get_processed_dir(manual_id))
        cover_path = self.get_cover_path(manual_id)
        if cover_path.exists():
            cover_path.unlink()

    def delete_manual_dirs(self, manual_id: int) -> None:
        """Elimina completamente el árbol de directorios de un manual.

        Args:
            manual_id: Identificador del manual.
        """
        manual_dir = self.base_storage / f"manual_{manual_id}"
        if manual_dir.exists() and manual_dir.is_dir():
            shutil.rmtree(manual_dir)

    def delete_user_avatar(self, user_id: int) -> None:
        """Elimina el avatar persistido de un usuario si existe."""

        avatar_path = self.get_user_avatar_fs_path(user_id)
        if avatar_path.exists():
            avatar_path.unlink()

    def save_user_avatar(self, user_id: int, avatar: UploadFile) -> Path:
        """Normaliza y guarda el avatar de un usuario como PNG canónico."""

        user_dir = self.get_user_dir(user_id)
        user_dir.mkdir(parents=True, exist_ok=True)
        avatar_path = self.get_user_avatar_fs_path(user_id)

        avatar.file.seek(0)
        raw_bytes = avatar.file.read()

        with Image.open(BytesIO(raw_bytes)) as img:
            img = ImageOps.exif_transpose(img)

            if img.mode in ("RGBA", "LA"):
                background = Image.new("RGB", img.size, (255, 255, 255))
                background.paste(img, mask=img.getchannel("A"))
                img = background
            else:
                img = img.convert("RGB")

            img.save(avatar_path, format="PNG")

        return avatar_path

    def normalize_image_to_png(self, input_path: Path, output_path: Path) -> Path:
        """Normaliza una imagen a formato PNG con corrección de rotación y eliminación de alpha.
        
        Args:
            input_path: Ruta a la imagen original.
            output_path: Ruta donde se guardará la imagen normalizada.
            
        Returns:
            Path: Ruta a la imagen normalizada.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with Image.open(input_path) as img:
            # 1. Corregir rotación EXIF (crítico para móviles)
            img = ImageOps.exif_transpose(img)

            # 2. Convertir a RGB y eliminar alpha
            if img.mode in ("RGBA", "LA"):
                background = Image.new("RGB", img.size, (255, 255, 255))
                background.paste(img, mask=img.getchannel("A"))
                img = background
            else:
                img = img.convert("RGB")

            # 3. Guardar como PNG (formato canónico)
            img.save(output_path, format="PNG")

        return output_path

    def create_cover_from_image(self, input_path: Path, manual_id: int) -> Path:
        """Genera la portada canónica del manual a partir de una imagen.

        Args:
            input_path: Ruta a la imagen base.
            manual_id: Identificador del manual.

        Returns:
            Path: Ruta de la portada generada.
        """
        return self.normalize_image_to_png(input_path, self.get_cover_path(manual_id))
