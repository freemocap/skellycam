"""
Consolidated FastAPI app factory with proper lifecycle management.
"""
import asyncio
import logging
import multiprocessing
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

import skellycam
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from fastapi.responses import RedirectResponse
from skellycam.api import certify_checks
from skellycam.api.http.app.health import health_router
from skellycam.api.http.app.shutdown import shutdown_router
from skellycam.api.http.cameras.camera_router import camera_router
from skellycam.api.middleware.add_middleware import add_middleware
from skellycam.api.middleware.cors import cors
from skellycam.api.routers import SKELLYCAM_ROUTERS
from skellycam.api.server_constants import APP_URL
from skellycam.certify_app.quick_check_router import camera_starts_admitted
from skellycam.core.camera_group.camera_group_manager import (close_camera_groups_before_exit,
                                                            get_or_create_camera_group_manager)
from skellycam.core.device_detection.device_notifications import DeviceNotifier
from skellycam.core.ipc.process_management.worker_registry import WorkerRegistry
from skellycam.core.types.type_overloads import SharedValue
from skellycam.system.default_paths import (
    SKELLYCAM_FAVICON_ICO_PATH,
    get_default_skellycam_base_folder_path,
)
from skellycam.system.telemetry.telemetry import initialize_telemetry, shutdown_telemetry
from skellycam.utilities.ensure_compiled import ensure_bytecode_compiled
from starlette.responses import FileResponse

logger = logging.getLogger(__name__)


@asynccontextmanager
async def app_lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage the application lifecycle."""
    # ===== STARTUP =====
    logger.api("SkellyCam API starting...")

    # Pre-compile .py → .pyc so spawned child processes hit fast .pyc reads
    # instead of racing on .py file access (Windows multiprocessing.spawn issue)
    # TODO - JSM NOTE - this was added to fix a mysterious bug that was popping up in my dev environment. I'm not sure if its necessary or even helpful. I think it creates a huge burst of python.exe's to be get spawned for a second or two on app start. We should revisit.
    ensure_bytecode_compiled()

    base_path = Path(get_default_skellycam_base_folder_path())
    base_path.mkdir(parents=True, exist_ok=True)
    logger.info(f"Base folder: {base_path}")

    # Initialize anonymous telemetry (respects user opt-out preference)
    initialize_telemetry()

    logger.success(
        f"SkellyCam API v{skellycam.__version__} started successfully 💀📸✨\n"
        f"||\n"
        f"||\tServer API Swagger docs: {APP_URL}/docs\n"
        f"||\n"
    )

    # windows-capture.md 7.6: a rescan when a camera is plugged in or out (Q1064); off Windows nothing registers
    device_notifier = DeviceNotifier(lambda removed: get_or_create_camera_group_manager(app).device_changed(removed))
    device_notifier.start()

    checks_task = None
    if hasattr(app.state, "worker_registry"):  # specs/certify.md 22.3 item 5: an app with no registry has no checks
        certify_checks.start(app)
        checks_task = asyncio.create_task(certify_checks.refresh_loop(app.state.global_kill_flag))

    try:
        yield
    finally:  # 7.6 item 7: also when the lifespan ends with an exception
        # ===== SHUTDOWN =====
        logger.api("SkellyCam API shutting down...")
        device_notifier.stop()  # 7.6 item 7: first, so that no rescan starts during the close

        shutdown_telemetry()

        # A running take ends through the take level before the kill flag (recorder.md 8.1). Ctrl-C comes here
        # too: uvicorn ends the server, and __main__ sets the flag after it. A close of `/shutdown` that runs ends
        # first: two closes at the same time race. The second call then closes only a group whose close raised.
        shutdown_task = getattr(app.state, "shutdown_task", None)
        if shutdown_task is not None:
            await shutdown_task
        # 22.3 item 7: a check that runs ends first, so certify puts back the camera controls before the close
        await certify_checks.stop(checks_task)
        await close_camera_groups_before_exit()

        # Then set the flag — __main__ owns the WorkerRegistry and calls shutdown_all()
        app.state.global_kill_flag.value = True

        logger.success("SkellyCam API shutdown complete - Goodbye! 👋")


def create_fastapi_app(
        *,
        global_kill_flag: SharedValue,
        worker_registry: WorkerRegistry,
) -> FastAPI:
    """
    Create and configure the FastAPI application.
    """
    app = FastAPI(lifespan=app_lifespan)

    app.state.global_kill_flag = global_kill_flag
    app.state.worker_registry = worker_registry

    cors(app)
    _register_routes(app)
    add_middleware(app)
    _customize_openapi(app)

    return app


def _register_routes(app: FastAPI) -> None:
    """Register all application routes."""

    @app.get("/", include_in_schema=False)
    async def root():
        return RedirectResponse("/docs")

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon():
        return FileResponse(SKELLYCAM_FAVICON_ICO_PATH)

    for router in [health_router, shutdown_router]:
        app.include_router(router)
        for route in router.routes:
            logger.api(f"Registered: {route.path}")

    prefix = f"/{skellycam.__package_name__}"
    for router in SKELLYCAM_ROUTERS:
        # 22.3 item 2: on this mount only, so FreeMoCap's mount of camera_router does not change
        dependencies = [camera_starts_admitted] if router is camera_router else None
        app.include_router(router, prefix=prefix, dependencies=dependencies)
        for route in router.routes:
            logger.api(f"Registered: {prefix}{route.path}")


def _customize_openapi(app: FastAPI) -> None:
    """Customize the OpenAPI schema."""

    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema

        schema = get_openapi(
            title="SkellyCam API 💀📸✨",
            version=skellycam.__version__,
            description=(
                f"FastAPI Backend for SkellyCam: {skellycam.__description__}"
            ),
            routes=app.routes,
        )

        app.openapi_schema = schema
        return schema

    app.openapi = custom_openapi
