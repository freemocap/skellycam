import enum
from typing import Tuple, Self, Any, Literal

import cv2
import numpy as np
from pydantic import BaseModel, Field, model_validator, field_serializer, field_validator

from skellycam.core.camera.config.image_resolution import ImageResolution
from skellycam.core.camera.config.image_rotation_types import RotationTypes
from skellycam.core.types.numpy_record_dtypes import FRAME_CAMERA_INFO_DTYPE
from skellycam.core.types.type_overloads import CameraIdString, BYTES_PER_MONO_PIXEL
from skellycam.core.types.type_overloads import CameraIndexInt, CameraNameString
from skellycam.core.camera.config.exposure_modes import ExposureModes
from skellycam.core.recorders.videos.fourcc_codec_helpers import FOURCC_TO_EXTENSION

DEFAULT_IMAGE_HEIGHT: int = 720
DEFAULT_IMAGE_WIDTH: int = 1280
DEFAULT_IMAGE_CHANNELS: int = 3
DEFAULT_IMAGE_SHAPE: tuple = (DEFAULT_IMAGE_HEIGHT, DEFAULT_IMAGE_WIDTH, DEFAULT_IMAGE_CHANNELS)
DEFAULT_CAMERA_INDEX: CameraIndexInt = CameraIndexInt(0)
DEFAULT_CAMERA_ID: CameraIdString = "000"
DEFAULT_CAMERA_NAME: CameraNameString = "Default Camera"
DEFAULT_RESOLUTION: ImageResolution = ImageResolution(height=DEFAULT_IMAGE_HEIGHT, width=DEFAULT_IMAGE_WIDTH)
DEFAULT_EXPOSURE_MODE: str = ExposureModes.AUTO.name  # camera-requests.md 1.5 [G1, H7]
DEFAULT_EXPOSURE: int = -7
MAX_MANUAL_EXPOSURE: int = -5  # a MANUAL request above it is clamped (sfn26 43e2b968a); -4 gives about 16 fps
DEFAULT_FRAMERATE: float = -1.0  # Use camera default framerate
DEFAULT_ROTATION: RotationTypes = RotationTypes.NO_ROTATION
DEFAULT_CAPTURE_FOURCC: str = "MJPG"  # skellycam/system/diagnostics/run_cv2_video_capture_diagnostics.py
DEFAULT_WRITER_FOURCC: str = "X264"  # Need set up our installer and whanot so we can us `X264` (or H264, if its easier to set up) skellycam/system/diagnostics/run_cv2_video_writer_diagnostics.py

class OrientationTypes(enum.Enum):
    LANDSCAPE = enum.auto()
    PORTRAIT = enum.auto()
    SQUARE = enum.auto()




def get_video_file_type(fourcc_code: int) -> str:
    """Return the file extension for an OpenCV FOURCC integer code."""
    for fourcc_str, ext in FOURCC_TO_EXTENSION.items():
        if len(fourcc_str) != 4:
            continue  # skip non-OpenCV sentinels (e.g. PYAV_H264_FOURCC)
        if cv2.VideoWriter.fourcc(*fourcc_str) == fourcc_code:
            return ext
    raise ValueError(f"Unrecognized FOURCC code: {fourcc_code}")


class ParameterDifferencesModel(BaseModel):
    parameter_name: str
    self_value: Any
    other_value: Any


class SettableCameraParameters(BaseModel):
    exposure_mode: str
    exposure: int | str
    resolution: ImageResolution
    framerate: float
    rotation: RotationTypes


class CameraConfig(BaseModel):

    camera_id: CameraIdString = Field(
        default=DEFAULT_CAMERA_ID,
        description="The ID of the camera. May be used for display purposes, must be unique.")

    camera_index: CameraIndexInt = Field(
        default=DEFAULT_CAMERA_INDEX,
        description="The index of the camera in the system. This is used to create the `cv2.VideoCapture` object. ")

    camera_name: CameraNameString = Field(
        default=DEFAULT_CAMERA_NAME,
        description="The name of the camera, if known. May be used for display purposes, does not need to be unique.",
    )
    use_this_camera: bool = Field(
        default=True,
        description="Whether to use this camera in the camera group. If False, the be removed from the camera group when convient within the frame loop. ",
    )
    resolution: ImageResolution = Field(
        default=DEFAULT_RESOLUTION,
        description="The current resolution of the camera, in pixels.",
    )
    color_channels: int = Field(
        default=DEFAULT_IMAGE_CHANNELS,
        description="The number of color channels in the image (3 for RGB, 1 for monochrome)",
    )

    # TODO - Handle options other than RGB
    pixel_format: str = Field(default="RGB",
                              description="How to interpret the color channels")

    exposure_mode: str = Field(default=DEFAULT_EXPOSURE_MODE,
                               description="MANUAL sets `exposure`. AUTO: skellycam finds a manual value with its "
                                           "exposure search at each open, at a rate change and on request, and "
                                           "holds it in `exposure` (specs/camera-requests.md 1.1). The camera's own "
                                           "auto exposure is never a mode. RECOMMEND is read as AUTO.")
    exposure: int = Field(
        default=DEFAULT_EXPOSURE,
        description="The exposure of the camera using the opencv convention (the number is the exposure time in ms, raised to the power of -2). "
                    "https://www.kurokesu.com/main/2020/05/22/uvc-camera-exposure-timing-in-opencv/ "
                    " (Hint! Set this as low as possible to avoid blur."
                    " Mocap likes BRIGHT environments and FAST/LOW exposure settings!)",
    )

    exposure_found_at_fps: float | None = Field(
        default=None,
        description="The mode rate at which an exposure search found the held value of AUTO; None: no search found "
                    "a value yet (specs/camera-requests.md 1.3a).",
    )

    focus: int | Literal["auto"] | None = Field(
        default=None,
        description="The manual focus that the user or a host set. None: SkellyCam does not touch the focus, and the "
                    "camera keeps its own state. \"auto\": a request value only; the camera turns its own auto focus "
                    "on, and the config then holds None (specs/windows-capture.md 11.5.2, 11.5.4, ADR-GXE9).",
    )

    gain: int | None = Field(
        default=None,
        description="MANUAL: the gain to set; None leaves the gain as the camera reads it. AUTO: the held gain of the "
                    "exposure search (specs/windows-capture.md 11.5.5). The config stores the read-back of each open.",
    )

    framerate: float = Field(default=DEFAULT_FRAMERATE,
                             description="The frame rate of the camera (in frames per second), default to `0` to use camera's default framerate and run frame loop as quick as it'll go. ")

    rotation: RotationTypes = Field(
        default=DEFAULT_ROTATION,
        description="The rotation to apply to the images of this camera (after they are captured)",
    )
    capture_fourcc: str = Field(
        default=DEFAULT_CAPTURE_FOURCC,
        description="The fourcc code to use for the video codec in the `cv2.VideoCapture` object",
    )

    writer_fourcc: str = Field(
        default=DEFAULT_WRITER_FOURCC,
        description="The fourcc code to use for the video codec in the `cv2.VideoWriter` object",
    )

    bgr_ring: bool = Field(
        default=False,
        description="Whether this camera also gets a BGR frame ring (specs/frame-ring.md, section 8.1)",
    )

    input_range: Literal["auto", "limited", "full"] = Field(
        default="auto",
        description="The input range of a YUY2 or NV12 mode (specs/windows-capture.md, section 13.3)",
    )

    @field_validator("exposure_mode", mode="before")
    @classmethod
    def read_exposure_mode(cls, value):
        """camera-requests.md 1.5 [G6]: an old RECOMMEND is AUTO; each other value than MANUAL and AUTO is refused."""
        value = "AUTO" if value == "RECOMMEND" else value
        if value not in ("MANUAL", "AUTO"):
            raise ValueError(f"exposure_mode must be MANUAL or AUTO, not {value!r}")
        return value

    @model_validator(mode="after")
    def validate(self) -> Self:
        if self.camera_name == DEFAULT_CAMERA_NAME:
            self.camera_name = f"Camera-{self.camera_id}"
        return self

    @property
    def orientation(self) -> OrientationTypes:
        if self.resolution.width == self.resolution.height:
            return OrientationTypes.SQUARE
        if self.rotation in [RotationTypes.NO_ROTATION, RotationTypes.ROTATE_180]:
            return OrientationTypes.LANDSCAPE

        return OrientationTypes.PORTRAIT

    @property
    def aspect_ratio(self) -> float:
        return self.resolution.aspect_ratio

    @property
    def width(self) -> int:
        if self.orientation == OrientationTypes.PORTRAIT:
            return self.resolution.height
        return self.resolution.width
    @property
    def height(self) -> int:
        if self.orientation == OrientationTypes.PORTRAIT:
            return self.resolution.width
        return self.resolution.height

    @property
    def image_shape(self) -> Tuple[int, ...]:

        if self.orientation == OrientationTypes.PORTRAIT:
            if self.color_channels == 1:
                shape = self.resolution.width, self.resolution.height
            else:
                shape = self.resolution.width, self.resolution.height, self.color_channels
        else:  # Landscape or Square
            if self.color_channels == 1:
                shape = self.resolution.height, self.resolution.width
            else:
                shape = self.resolution.height, self.resolution.width, self.color_channels
        return  shape

    @property
    def video_image_shape(self) -> Tuple[int, int]:
        """
        Returns the image shape as (width, height) for video processing.
        Note this is different from the numpy image shape, which is (height, width, channels), i.e. row-major.
        """
        return self.resolution.width, self.resolution.height

    @property
    def image_size_bytes(self) -> int:
        return self.resolution.width * self.resolution.height * self.color_channels * BYTES_PER_MONO_PIXEL

    @property
    def video_file_extension(self) -> str:
        ext = FOURCC_TO_EXTENSION.get(self.writer_fourcc)
        if ext is None:
            raise ValueError(f"Unrecognized writer_fourcc '{self.writer_fourcc}' — not found in FOURCC_TO_EXTENSION")
        return ext

    def to_settable_parameters(self) -> SettableCameraParameters:
        """
        Converts the CameraConfig to a SettableCameraParameters object.

        Returns
        -------
        SettableCameraParameters
            An object containing the parameters that can be set on the camera.
        """
        return SettableCameraParameters(
            exposure_mode=self.exposure_mode,
            exposure=self.exposure,
            resolution=self.resolution,
            framerate=self.framerate,
            rotation=self.rotation
        )

    def accept_settable_parameters(self, settable_parameters: SettableCameraParameters) -> None:
        """
        Accepts a SettableCameraParameters object and updates the CameraConfig accordingly.

        Parameters
        ----------
        settable_parameters : SettableCameraParameters
            The parameters to update the CameraConfig with.
        """
        self.exposure_mode = settable_parameters.exposure_mode
        self.exposure = settable_parameters.exposure
        self.resolution = settable_parameters.resolution
        self.rotation = settable_parameters.rotation

    def get_setting_differences(self, other: "CameraConfig") -> list[ParameterDifferencesModel]:
        """
        Returns a list of ParameterDifferencesModel objects containing the differences between this CameraConfig and another, but only for the fields that can be set (as defined in SettableCameraParameters).
        """
        self_dict = self.to_settable_parameters().model_dump()
        other_dict = other.to_settable_parameters().model_dump()

        diffs = []
        for key, self_value in self_dict.items():
            other_value = other_dict.get(key)
            if self_value != other_value:
                diffs.append(ParameterDifferencesModel(
                    parameter_name=key,
                    self_value=self_value,
                    other_value=other_value
                ))

        return diffs

    def to_frame_camera_info(self) -> np.recarray:
        """Write the slim per-frame camera identification fields."""
        rec_arr = np.recarray((1,), dtype=FRAME_CAMERA_INFO_DTYPE)
        rec_arr.camera_id[0] = self.camera_id
        rec_arr.camera_index[0] = self.camera_index
        rec_arr.rotation[0] = self.rotation.value
        rec_arr.color_channels[0] = self.color_channels
        return rec_arr

    def __eq__(self, other: "CameraConfig") -> bool:
        """
        Compare two CameraConfig objects with tolerance for floating point values.

        Parameters
        ----------
        other : CameraConfig
            The CameraConfig to compare against

        Returns
        -------
        bool
            True if the configs are equal (with tolerance for floating point values)
        """
        self_dict = self.model_dump()
        other_dict = other.model_dump()

        # Define tolerance for floating point comparisons
        float_tolerance = 1e-3

        for key, self_value in self_dict.items():
            other_value = other_dict.get(key)

            # Special handling for floating point values
            if isinstance(self_value, float) and isinstance(other_value, float):
                if abs(self_value - other_value) > float_tolerance:
                    return False
            # For nested objects like resolution
            elif isinstance(self_value, dict) and isinstance(other_value, dict):
                for nested_key, nested_self_value in self_value.items():
                    nested_other_value = other_value.get(nested_key)
                    if isinstance(nested_self_value, float) and isinstance(nested_other_value, float):
                        if abs(nested_self_value - nested_other_value) > float_tolerance:
                            return False
                    elif nested_self_value != nested_other_value:
                        return False
            # For all other types, use standard equality
            elif self_value != other_value:
                return False

        return True

    def __sub__(self, other: "CameraConfig") -> list[ParameterDifferencesModel]:
        """
        Returns a list of differences between two CameraConfig objects, with tolerance for floating point values.

        Parameters
        ----------
        other : CameraConfig
            The CameraConfig to compare against

        Returns
        -------
        list[ParameterDifferencesModel]
            List of differences between the two configs
        """
        self_dict = self.model_dump()
        other_dict = other.model_dump()

        # Define tolerance for floating point comparisons
        float_tolerance = 1e-5

        diffs = []
        for key, self_value in self_dict.items():
            other_value = other_dict.get(key)

            # Special handling for floating point values
            if isinstance(self_value, float) and isinstance(other_value, float):
                if abs(self_value - other_value) > float_tolerance:
                    diffs.append(ParameterDifferencesModel(
                        parameter_name=key,
                        self_value=self_value,
                        other_value=other_value
                    ))
            # For nested objects like resolution
            elif isinstance(self_value, dict) and isinstance(other_value, dict):
                nested_diffs = []
                for nested_key, nested_self_value in self_value.items():
                    nested_other_value = other_value.get(nested_key)
                    if isinstance(nested_self_value, float) and isinstance(nested_other_value, float):
                        if abs(nested_self_value - nested_other_value) > float_tolerance:
                            nested_diffs.append((nested_key, nested_self_value, nested_other_value))
                    elif nested_self_value != nested_other_value:
                        nested_diffs.append((nested_key, nested_self_value, nested_other_value))

                if nested_diffs:
                    for nested_key, nested_self_value, nested_other_value in nested_diffs:
                        diffs.append(ParameterDifferencesModel(
                            parameter_name=f"{key}.{nested_key}",
                            self_value=nested_self_value,
                            other_value=nested_other_value
                        ))
            # For all other types, use standard equality
            elif self_value != other_value:
                diffs.append(ParameterDifferencesModel(
                    parameter_name=key,
                    self_value=self_value,
                    other_value=other_value
                ))

        return diffs

    def __str__(self):
        out_str = f"\n\tBASE CONFIG:\n"
        for key, value in self.model_dump().items():
            out_str += f"\t\t{key} ({type(value).__name__}): {value} \n"
        out_str += "\tCOMPUTED:\n"
        out_str += f"\t\taspect_ratio(w/h): {self.aspect_ratio:.3f}\n"
        out_str += f"\t\torientation: {self.orientation}\n"
        out_str += f"\t\timage_shape: {self.image_shape}\n"
        out_str += f"\t\timage_size: {self.image_size_bytes / 1024:.3f}KB\n"
        return out_str

    @field_serializer('rotation')
    def serialize_rotation(self, rotation: RotationTypes) -> int:
        return int(rotation.value)


def default_camera_configs_factory():
    return {
        "dummy": CameraConfig()
    }


CameraConfigs = dict[CameraIdString, CameraConfig]


def validate_camera_configs(camera_configs: CameraConfigs) -> None:
    # Ensure camera_configs is a dictionary of CameraConfig instances
    if not isinstance(camera_configs, dict):
        raise TypeError(f"camera_configs must be a dictionary, got {type(camera_configs)} instead.")
    for camera_id, config in camera_configs.items():
        if not isinstance(config, CameraConfig):
            raise TypeError(
                f"Camera config for {camera_id} must be an instance of CameraConfig, got {type(config)} instead.")
        if camera_id != config.camera_id:
            raise ValueError(f"Camera ID mismatch: {camera_id} does not match config's camera_id {config.camera_id}.")

    # Ensure camera indexes are unique
    camera_indexes_by_camera = {config.camera_id: config.camera_index for config in camera_configs.values()}
    camera_indexes = list(camera_indexes_by_camera.values())
    if len(camera_indexes) != len(set(camera_indexes)):
        raise ValueError(f"Camera indexes must be unique across all camera configurations, received: {camera_indexes_by_camera}")
