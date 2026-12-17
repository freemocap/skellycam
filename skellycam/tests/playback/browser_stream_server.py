"""Loopback-only HTTP harness for testing the browser stream in Electron."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import av
import numpy as np

from skellycam.core.recorders.videos.browser_stream import BrowserStreamRequest, browser_video_chunks

NUMBERED_FPS = 30
NUMBERED_FRAMES = 48
BAR_WIDTH = 80


def write_numbered_bframes(path: Path) -> None:
    """48 frames of 640x480 H.264 at 30 fps with B-frames (GOP 12). Bar b is bright when bit b of the frame number is 1.

    The same picture as freemocap-ui/e2e/fixtures/create_decoder_fixture.py of FreeMoCap.
    """
    with av.open(str(path), mode="w") as output:
        stream = output.add_stream("libx264", rate=NUMBERED_FPS)
        stream.width = 8 * BAR_WIDTH
        stream.height = 480
        stream.pix_fmt = "yuv420p"
        stream.options = {"crf": "12", "x264-params": "bframes=2:b-adapt=0:keyint=12:scenecut=0"}
        for number in range(NUMBERED_FRAMES):
            pixels = np.full((480, 8 * BAR_WIDTH, 3), 30, dtype=np.uint8)
            for bit in range(8):
                if number & (1 << bit):
                    pixels[:, bit * BAR_WIDTH:(bit + 1) * BAR_WIDTH] = 220
            for packet in stream.encode(av.VideoFrame.from_ndarray(pixels, format="rgb24")):
                output.mux(packet)
        for packet in stream.encode():
            output.mux(packet)


def frame_number(pixels: np.ndarray, bar_width: int = BAR_WIDTH) -> int:
    """The number that write_numbered_bframes drew, read from an RGB frame at the centre row of each bar."""
    row = pixels[pixels.shape[0] // 2]
    return sum(1 << bit for bit in range(8) if row[bit * bar_width + bar_width // 2, 0] > 125)


class BrowserStreamServer(ThreadingHTTPServer):
    def __init__(self, *, paths: tuple[Path, ...]) -> None:
        self.paths = paths
        super().__init__(("127.0.0.1", 0), BrowserStreamHandler)


class BrowserStreamHandler(BaseHTTPRequestHandler):
    server: BrowserStreamServer

    def do_GET(self) -> None:
        query = parse_qs(urlsplit(self.path).query)
        try:
            index = int(query["video"][0])
            if index < 0:
                raise ValueError("Video index must be nonnegative")
            request = BrowserStreamRequest(path=self.server.paths[index],
                start_seconds=float(query["start"][0]), duration_seconds=float(query["duration"][0]))
            chunks = browser_video_chunks(request=request)
            first = next(chunks)
        except (KeyError, IndexError, ValueError) as error:
            self.send_error(400, str(error))
            return
        try:
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(first)
            for chunk in chunks:
                self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            # Disconnect cancels this request's encoder, without affecting other viewers.
            return
        finally:
            chunks.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("port_file", type=Path)
    parser.add_argument("videos", type=Path, nargs="+")
    args = parser.parse_args()
    with BrowserStreamServer(paths=tuple(args.videos)) as server:
        args.port_file.write_text(str(server.server_port), encoding="utf-8")
        server.serve_forever()


if __name__ == "__main__":
    main()
