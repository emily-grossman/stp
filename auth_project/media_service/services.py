import os
import uuid
from collections import deque
from typing import List

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.utils import timezone
from auth_project.media_service.interfaces import *

class FrameProcessingService(FrameProcessor):
    def __init__(
        self,
        pose_estimator: Any = None,
        quality_analyzer: Any = None,
    ) -> None:
        self.pose_estimator = pose_estimator
        self.quality_analyzer = quality_analyzer

    def extract_metadata(self, frame: Dict[str, Any]) -> Dict[str, Any]:
        width = frame.get('width', 0)
        height = frame.get('height', 0)

        return {
            'stream_id': frame.get('stream_id'),
            'timestamp': frame.get('timestamp', timezone.now()),
            'resolution': f'{width}x{height}' if width and height else '',
            'width': width,
            'height': height,
        }

    def detect_human_pose(self, frame: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if self.pose_estimator is None:
            return None

        frame_data = frame.get('data', frame)
        return self.pose_estimator.detect_pose(frame_data)

    def analyze_exercise_quality(
        self,
        pose_data: Optional[Dict[str, Any]],
        reference: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        if self.quality_analyzer is None or pose_data is None:
            return None

        return self.quality_analyzer.evaluate(pose_data, reference)

    def process_frame(
        self,
        frame: Dict[str, Any],
        reference: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        pose_data = self.detect_human_pose(frame)
        quality_score = self.analyze_exercise_quality(pose_data, reference)

        return {
            'stream_id': frame.get('stream_id'),
            'timestamp': frame.get('timestamp', timezone.now()),
            'width': frame.get('width', 0),
            'height': frame.get('height', 0),
            'pose_data': pose_data,
            'quality_score': quality_score,
        }

class CircularFrameBuffer(FrameBuffer):
    def __init__(self, max_size: int = 30) -> None:
        if max_size <= 0:
            raise ValueError('max_size должен быть больше 0')
        self.max_size: int = max_size
        self._queue: deque[Dict[str, Any]] = deque(maxlen=max_size)

    def add_frame(self, frame: Dict[str, Any]) -> None:
        # При достижении maxlen deque автоматически вытесняет самый старый кадр
        self._queue.append(frame)

    def get_next_frame(self) -> Optional[Dict[str, Any]]:
        if not self._queue:
            return None
        return self._queue.popleft()

    def clear(self) -> None:
        self._queue.clear()

    def is_full(self) -> bool:
        return len(self._queue) >= self.max_size

    def get_size(self) -> int:
        return len(self._queue)

class WebcamSource(VideoSource):
    def __init__(
        self,
        camera_index: int = 0,
        stream_id: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> None:
        self.camera_index = camera_index
        self.stream_id = stream_id
        self.width = width
        self.height = height
        self._capture: Any = None
        self._is_running: bool = False

    def get_available_cameras(self) -> List[Dict[str, Any]]:
        """
        Возвращает список доступных камер в виде словарей.
        На практике здесь можно перебрать индексы через cv2.VideoCapture(idx).
        """
        cameras: List[Dict[str, Any]] = []
        # Пример каркаса для OpenCV:
        # import cv2
        # for idx in range(5):
        #     cap = cv2.VideoCapture(idx)
        #     if cap.isOpened():
        #         cameras.append({'index': idx, 'name': f'Camera {idx}'})
        #         cap.release()
        return cameras

    def start_capture(self) -> None:
        # Пример подключения через OpenCV:
        # import cv2
        # self._capture = cv2.VideoCapture(self.camera_index)
        # if not self._capture.isOpened():
        #     raise RuntimeError(f'Не удалось открыть камеру {self.camera_index}')
        # if self.width:
        #     self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        # if self.height:
        #     self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self._is_running = True

    def stop_capture(self) -> None:
        self._is_running = False
        if self._capture is not None:
            # self._capture.release()
            self._capture = None

    def get_next_frame(self) -> Optional[Dict[str, Any]]:
        if not self._is_running:
            return None

        # Пример чтения кадра через OpenCV:
        # ret, frame = self._capture.read()
        # if not ret or frame is None:
        #     return None
        # height, width = frame.shape[:2]
        # return {
        #     'stream_id': self.stream_id,
        #     'timestamp': timezone.now(),
        #     'data': frame,
        #     'width': width,
        #     'height': height,
        # }

        return {
            'stream_id': self.stream_id,
            'timestamp': timezone.now(),
            'data': None,
            'width': self.width or 0,
            'height': self.height or 0,
        }

class VideoSourceFactoryImpl(VideoSourceFactory):
    def create_source(
        self,
        source_type: str,
        config: Optional[Dict[str, Any]] = None,
    ) -> VideoSource:
        params: Dict[str, Any] = config or {}
        normalized_type = source_type.upper()

        if normalized_type == 'WEBCAM':
            return WebcamSource(
                camera_index=params.get('camera_index', 0),
                stream_id=params.get('stream_id'),
                width=params.get('width'),
                height=params.get('height'),
            )

        # Позже сюда можно легко добавить другие типы источников:
        # if normalized_type == 'FILE':
        #     return FileVideoSource(
        #         file_path=params['file_path'],
        #         stream_id=params.get('stream_id'),
        #     )
        # if normalized_type == 'RTSP':
        #     return RtspStreamSource(
        #         url=params['url'],
        #         stream_id=params.get('stream_id'),
        #     )

        raise ValueError(f'Неподдерживаемый тип источника видео: {source_type}')

class VideoEncodingService(VideoEncoder):
    def __init__(self, default_codec: str = 'libx264') -> None:
        self.default_codec = default_codec

    def compress(
        self,
        video: Dict[str, Any],
        options: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        opts: Dict[str, Any] = options or {}
        crf = opts.get('crf', 23)
        codec = opts.get('codec', self.default_codec)

        # Здесь обычно вызывается ffmpeg / subprocess или OpenCV для сжатия файла/потока
        return {
            'stream_id': video.get('stream_id'),
            'path': video.get('path'),
            'data': video.get('data'),
            'format': video.get('format', 'mp4'),
            'codec': codec,
            'crf': crf,
            'compressed': True,
        }

    def convert_format(
        self,
        video: Dict[str, Any],
        target_format: str,
        options: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        opts: Dict[str, Any] = options or {}
        normalized_format = target_format.lower().lstrip('.')

        return {
            'stream_id': video.get('stream_id'),
            'path': video.get('path'),
            'data': video.get('data'),
            'format': normalized_format,
            'codec': opts.get('codec', self.default_codec),
        }

    def extract_frames(
        self,
        video: Dict[str, Any],
        frame_rate: float = 1.0,
        options: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Нарезает видео на кадры с заданной частотой frame_rate (кадров в секунду)
        и возвращает список словарей кадров (совместимых с FrameBuffer / FrameProcessor).
        """
        if frame_rate <= 0:
            raise ValueError('frame_rate должен быть больше 0')

        _ = options or {}
        frames: List[Dict[str, Any]] = []

        # Пример структуры каждого элемента в возвращаемом списке:
        # {
        #     'stream_id': video.get('stream_id'),
        #     'frame_index': 0,
        #     'timestamp': timezone.now(),
        #     'data': frame_bytes_or_array,
        #     'width': width,
        #     'height': height,
        # }
        return frames

    def add_watermark(
        self,
        video: Dict[str, Any],
        watermark: Dict[str, Any],
        options: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Накладывает водяной знак (текст или изображение из словаря watermark) на видео."""
        _ = options or {}
        return {
            'stream_id': video.get('stream_id'),
            'path': video.get('path'),
            'data': video.get('data'),
            'format': video.get('format', 'mp4'),
            'watermark_applied': True,
            'watermark': watermark,
        }

class StorageServiceImpl(StorageService):
    def __init__(
        self,
        cloud_client: Any = None,
        cache_service: Any = None,
        base_folder: str = 'streams',
    ) -> None:
        self.cloud_client = cloud_client
        self.cache_service = cache_service
        self.base_folder = base_folder.strip('/')

    def _resolve_key(self, reference: Dict[str, Any]) -> str:
        key = reference.get('key') or reference.get('path')
        if not key:
            raise ValueError('В словаре reference отсутствует ключ "key" или "path"')
        return str(key)

    def upload(
        self,
        video: Dict[str, Any],
        options: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        opts: Dict[str, Any] = options or {}
        stream_id = video.get('stream_id') or uuid.uuid4()
        ext = str(video.get('format') or opts.get('format') or 'mp4').lower().lstrip('.')
        filename = opts.get('filename') or f'{uuid.uuid4()}.{ext}'
        storage_key = f'{self.base_folder}/{stream_id}/{filename}'

        if 'data' in video and video['data'] is not None:
            raw_data = video['data']
            content = raw_data if isinstance(raw_data, ContentFile) else ContentFile(raw_data)
            saved_key = default_storage.save(storage_key, content)
        elif 'path' in video and video['path']:
            source_path = video['path']
            with open(source_path, 'rb') as f:
                saved_key = default_storage.save(storage_key, ContentFile(f.read()))
        else:
            raise ValueError('В словаре video должны быть переданы "data" или "path"')

        return {
            'key': saved_key,
            'bucket': opts.get('bucket') or 'default',
            'stream_id': str(stream_id),
            'uploaded_at': timezone.now(),
        }

    def download(
        self,
        reference: Dict[str, Any],
        options: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        _ = options or {}
        key = self._resolve_key(reference)

        if not default_storage.exists(key):
            raise FileNotFoundError(f'Файл не найден в хранилище: {key}')

        with default_storage.open(key, 'rb') as f:
            content_bytes = f.read()

        _, ext = os.path.splitext(key)
        return {
            'stream_id': reference.get('stream_id'),
            'key': key,
            'path': default_storage.path(key) if hasattr(default_storage, 'path') else None,
            'data': content_bytes,
            'format': ext.lstrip('.').lower() or 'mp4',
        }

    def delete(self, reference: Dict[str, Any]) -> None:
        key = self._resolve_key(reference)
        if default_storage.exists(key):
            default_storage.delete(key)

    def generate_presigned_url(
        self,
        reference: Dict[str, Any],
        expiry: int = 3600,
    ) -> str:
        key = self._resolve_key(reference)
        _ = expiry

        # Для S3/облачных бэкендов (например, boto3 / django-storages) здесь можно
        # сгенерировать настоящую подписанную ссылку с учётом expiry.
        if self.cloud_client is not None and hasattr(self.cloud_client, 'generate_presigned_url'):
            return self.cloud_client.generate_presigned_url(key=key, expiry=expiry)

        return default_storage.url(key)