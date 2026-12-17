import uuid
from django.db import models
from django.utils import timezone
from auth_project.auth_core.models import UserEntity

class StreamSource(models.TextChoices):
    WEBCAM = 'WEBCAM', 'Веб-камера'
    UPLOAD = 'UPLOAD', 'Загруженный файл'
    RTSP = 'RTSP', 'RTSP / IP-поток'


class StreamStatus(models.TextChoices):
    PENDING = 'PENDING', 'Ожидание'
    ACTIVE = 'ACTIVE', 'Активен'
    COMPLETED = 'COMPLETED', 'Завершён'
    FAILED = 'FAILED', 'Ошибка'


class VideoStreamEntity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        UserEntity,
        on_delete=models.CASCADE,
        related_name='video_streams',
        verbose_name='Пользователь',
    )
    source_type = models.CharField(
        max_length=20,
        choices=StreamSource.choices,
        default=StreamSource.UPLOAD,
        verbose_name='Тип источника',
    )
    status = models.CharField(
        max_length=20,
        choices=StreamStatus.choices,
        default=StreamStatus.PENDING,
        verbose_name='Статус потока',
    )
    start_time = models.DateTimeField(
        default=timezone.now,
        verbose_name='Время начала',
    )
    end_time = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Время окончания',
    )

    def __str__(self):
        return f"Stream {str(self.id)[:8]} ({self.get_status_display()}) — {self.user}"

    class Meta:
        verbose_name = 'Видеопоток'
        verbose_name_plural = 'Видеопотоки'
        ordering = ['-start_time']


class VideoFrameEntity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stream = models.ForeignKey(
        VideoStreamEntity,
        on_delete=models.CASCADE,
        related_name='frames',
        verbose_name='Видеопоток',
    )
    timestamp = models.DateTimeField(
        default=timezone.now,
        verbose_name='Временная метка кадра',
    )
    data = models.BinaryField(
        null=True,
        blank=True,
        verbose_name='Данные кадра',
    )
    width = models.PositiveIntegerField(
        verbose_name='Ширина (px)',
    )
    height = models.PositiveIntegerField(
        verbose_name='Высота (px)',
    )

    def __str__(self):
        return f"Frame {str(self.id)[:8]} ({self.width}x{self.height}) — Stream {str(self.stream_id)[:8]}"

    class Meta:
        verbose_name = 'Видеокадр'
        verbose_name_plural = 'Видеокадры'
        ordering = ['timestamp']

class VideoMetadataEntity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stream = models.OneToOneField(
        VideoStreamEntity,
        on_delete=models.CASCADE,
        related_name='metadata',
        verbose_name='Видеопоток',
    )
    duration = models.FloatField(
        null=True,
        blank=True,
        verbose_name='Длительность (сек)',
    )
    frame_rate = models.FloatField(
        null=True,
        blank=True,
        verbose_name='Частота кадров (FPS)',
    )
    resolution = models.CharField(
        max_length=32,
        blank=True,
        verbose_name='Разрешение',
    )
    codec = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Кодек',
    )

    def __str__(self):
        res_info = self.resolution or 'unknown'
        return f"Metadata {str(self.id)[:8]} ({res_info}) — Stream {str(self.stream_id)[:8]}"

    class Meta:
        verbose_name = 'Метаданные видеопотока'
        verbose_name_plural = 'Метаданные видеопотоков'