import React, { useEffect, useRef, useMemo, memo } from 'react';
import { useCamerasHost, useCamerasSelector as useAppSelector } from '../host.tsx';
import { selectIsPaused } from '../store/cameras-selectors.ts';
import { useTranslation } from 'react-i18next';
import clsx from 'clsx';
import { Tile } from '@skellycam/player';
import type { TileTexts } from '@skellycam/player';
import { previewStateTexts } from './preview-state-texts.ts';
import { useZoomTransform } from './useZoomTransform.ts';

interface CameraViewProps {
    cameraId: string;
    scale?: number;
    maxWidth?: boolean;
}

/**
 * CameraView component - the shared tile of the player for one camera (specs/preview-4b.md 5.4): the tile draws
 * the image and its overlay (label, rate text, state, mark) on the main thread. Wrapped in memo to prevent
 * re-renders when props haven't changed. The wheel zooms the image and a drag pans it while zoomed (useZoomTransform).
 */
export const CameraView: React.FC<CameraViewProps> = memo(({ cameraId, scale, maxWidth }) => {
    const canvasRef = useRef<HTMLCanvasElement>(null);
    const frameRef = useRef<HTMLDivElement>(null);
    const { zoomStyle, isZoomed, cursor, containerHandlers } = useZoomTransform(frameRef);
    const { setTile, tileTimings: getTileTimings } = useCamerasHost().usePreview();
    const isPaused = useAppSelector(selectIsPaused);
    const { t } = useTranslation('cameras');
    const tileRef = useRef<Tile | null>(null);
    // the Tile merges these texts with its defaults (specs/player.md 8.3), so the partial object is enough
    const texts = useMemo(() => previewStateTexts(isPaused, {
        paused: t('tilePaused'), starting: t('tileStarting'), waiting: t('tileWaiting'), checking: t('tileChecking'),
    }) as TileTexts, [isPaused, t]);
    const textsRef = useRef(texts);
    textsRef.current = texts;

    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;
        // capture-timings.md 7: the timing handle of the camera; skellycam-ui reads no summary, so no group id
        const tile = new Tile(canvas, { texts: textsRef.current }, {timing: getTileTimings().handle(cameraId, null)});
        tileRef.current = tile;
        setTile(cameraId, tile, canvas);
        return () => {
            tileRef.current = null;
            setTile(cameraId, null, null);
            tile.close();
        };
    }, [cameraId, setTile, getTileTimings]);

    // the tile draws again at once, also while the display is paused (preview-4b.md 5.3 rule 7)
    useEffect(() => tileRef.current?.setOptions({ texts }), [texts]);

    const canvasStyle = useMemo((): React.CSSProperties => {
        if (maxWidth) {
            return { width: '100%', height: '100%', objectFit: 'contain' };
        }
        if (scale !== undefined && scale !== 1.0) {
            return { width: `${scale * 100}%`, height: `${scale * 100}%`, objectFit: 'contain' };
        }
        return { width: '100%', height: '100%', objectFit: 'contain' };
    }, [scale, maxWidth]);

    return (
        // `camera-zoomed` is the drag cancel of the grid (CameraViewsGrid.tsx): the hook stops a mouse drag with its
        // pointerdown, but not a touch, which react-grid-layout takes from touchstart
        <div ref={frameRef} className={clsx("camera-view-frame", isZoomed && "camera-zoomed", cursor !== 'auto' && `camera-zoom-${cursor}`)}
             style={zoomStyle} {...containerHandlers}>
            <div className={clsx("camera-zoom-content", isZoomed && "zoomed")}>
                <canvas
                    ref={canvasRef}
                    data-camera-id={cameraId}
                    style={canvasStyle}
                />
            </div>
            {/* paused: no dimming; the pause icon in the middle, and "Paused" in the state place of the tile (G46F) */}
            {isPaused && <span className="icon pause-icon camera-tile-paused" data-testid="camera-tile-paused" />}
        </div>
    );
}, (prevProps, nextProps) => {
    return prevProps.cameraId === nextProps.cameraId &&
        prevProps.scale === nextProps.scale &&
        prevProps.maxWidth === nextProps.maxWidth;
});

CameraView.displayName = 'CameraView';
