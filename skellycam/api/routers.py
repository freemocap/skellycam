from skellycam.api.http.cameras.camera_router import camera_router
from skellycam.api.http.playback.playback_router import playback_router
from skellycam.api.websocket.websocket_connect import websocket_router
from skellycam.certify_app.certify_router import certify_router
from skellycam.certify_app.quick_check_router import quick_check_router

SKELLYCAM_ROUTERS = [
    websocket_router,
    camera_router,
    playback_router,
    certify_router,
    quick_check_router,
]
