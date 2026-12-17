from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

class FrameProcessor(ABC):
    @abstractmethod
    def process_frame(self, frame: Dict[str, Any]) -> Dict[str, Any]: ... # обрабатывает кадр

    @abstractmethod
    def extract_metadata(self, frame: Dict[str, Any]) -> Dict[str, Any]: ... # извлекает метаданные кадра/потока


class FrameBuffer(ABC):
    @abstractmethod
    def add_frame(self, frame: Dict[str, Any]) -> None: ... # добавление кадра в буфер

    @abstractmethod
    def get_next_frame(self) -> Optional[Dict[str, Any]]: ... # получает и возвращает след. кадр из буфера или None, если буфер пуст

    @abstractmethod
    def clear(self) -> None: ... # очищает буфер

    @abstractmethod
    def is_full(self) -> bool: ... # проверяет, заполнен ли буфер до макс. размера


class VideoSource(ABC):
    @abstractmethod
    def start_capture(self) -> None: ... # запускает захват видео из источника

    @abstractmethod
    def stop_capture(self) -> None: ... # останавливает захват видео и освобождает ресурсы

    @abstractmethod
    def get_next_frame(self) -> Optional[Dict[str, Any]]: ... # получает и возвращает след. кадр или None, если кадров больше нет

class VideoSourceFactory(ABC):
    @abstractmethod
    def create_source(
        self,
        source_type: str,
        config: Optional[Dict[str, Any]] = None,
    ) -> VideoSource: ... # создаёт и возвращает источник видео по типу и параметрам

class VideoEncoder(ABC):
    @abstractmethod
    def compress(
        self,
        video: Dict[str, Any]
    ) -> Dict[str, Any]: ... # сжимает видео и возвращает словарь с информацией о сжатом видео

    @abstractmethod
    def convert_format(
        self,
        video: Dict[str, Any],
        target_format: str
    ) -> Dict[str, Any]: ... # перекодирует видео в нужный формат/контейнер и возвращает словарь результата

class StorageService(ABC):
    @abstractmethod
    def upload(
        self,
        video: Dict[str, Any]
    ) -> Dict[str, Any]: ... # загружает видео в хранилище и возвращает словарь со ссылкой

    @abstractmethod
    def download(
        self,
        reference: Dict[str, Any]
    ) -> Dict[str, Any]: ... # получает видео из хранилища по словарю-ссылке и возвращает словарь видео

    @abstractmethod
    def delete(self, reference: Dict[str, Any]) -> None: ... # удаляет файл из хранилища по словарю-ссылке

    @abstractmethod
    def generate_resigned_url(
        self,
        reference: Dict[str, Any],
        expiry: int = 3600,
    ) -> str: ... # возвращает URL (или подписанную ссылку) с заданным временем жизни expiry (в секундах)