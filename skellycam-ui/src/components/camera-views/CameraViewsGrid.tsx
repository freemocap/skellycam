import React, { useState, useCallback, useRef, useEffect, useMemo } from "react";
import clsx from "clsx";
import ReactGridLayout, { noCompactor } from "react-grid-layout";
import type { Layout, LayoutItem } from "react-grid-layout";
import "react-grid-layout/css/styles.css";
import "react-resizable/css/styles.css";
import { CameraGridCell } from "./CameraGridCell";
import { useServer } from "@/services/server/ServerContextProvider";
import { useTranslation } from "react-i18next";
import { useAppDispatch, useAppSelector } from "@/store/hooks";
import { selectCameras } from "@/store/slices/cameras/cameras-selectors";
import { camerasConnectOrUpdate } from "@/store/slices/cameras/cameras-thunks";
import CameraEmptyState from "@/components/ui-components/camerasEmptyState";
import { useRecordingGuard } from "@/components/RecordingGuardProvider";
import { autoLayout, computeTiling, dropTile, GRID_COLS, rowHeightFor } from "@/components/playback/tile-grid";
import type { Tiling } from "@/components/playback/tile-grid";

const MARGIN: [number, number] = [4, 4];

interface CameraViewsGridProps {
    manualColumns: number | null;
    resetKey: number;
}

export const CameraViewsGrid: React.FC<CameraViewsGridProps> = ({ manualColumns, resetKey }) => {
    const { gridCameraIds } = useServer();   // preview-4b.md 5.6: each camera of app_state, in the list order [Q5, Q7]
    const dispatch = useAppDispatch();
    const { requestGuardedAction } = useRecordingGuard();
    const [isConnecting, setIsConnecting] = useState(false);

    const handleConnect = () => {
        requestGuardedAction('Stop Recording & Update Camera Config', async () => {
            setIsConnecting(true);
            try { await dispatch(camerasConnectOrUpdate()).unwrap(); }
            catch { /* error handled by store */ }
            finally { setIsConnecting(false); }
        });
    };
    const { t } = useTranslation();
    const isRecording = useAppSelector(state => state.recording.isRecording);
    const containerRef = useRef<HTMLDivElement>(null);
    const [containerWidth, setContainerWidth] = useState<number>(800);
    const [containerHeight, setContainerHeight] = useState<number>(600);

    useEffect(() => {
        const el = containerRef.current?.parentElement;
        if (!el) return;
        const measure = () => {
            const { width, height } = el.getBoundingClientRect();
            setContainerWidth(width);
            setContainerHeight(height);
        };
        measure();
        const observer = new ResizeObserver(measure);
        observer.observe(el);
        return () => observer.disconnect();
    }, []);

    const cameras = useAppSelector(selectCameras);
    const configFingerprint = useMemo(() =>
        cameras.filter(cam => gridCameraIds.includes(cam.id)).map(cam =>
            `${cam.id}:${cam.actualConfig.rotation}:${cam.actualConfig.resolution.width}x${cam.actualConfig.resolution.height}`
        ).join("|"),
        [cameras, gridCameraIds]
    );

    const prevTilingRef = useRef<Tiling>({ cols: 1, rows: 1 });
    const tiling = useMemo(() => {
        const candidate = computeTiling(gridCameraIds.length, containerWidth, containerHeight, MARGIN, manualColumns);
        const prev = prevTilingRef.current;
        if (candidate.cols === prev.cols && candidate.rows === prev.rows) return prev;
        prevTilingRef.current = candidate;
        return candidate;
    }, [gridCameraIds.length, containerWidth, containerHeight, manualColumns]);

    const [layout, setLayout] = useState<LayoutItem[]>(() => autoLayout(gridCameraIds, tiling));

    useEffect(() => {
        setLayout(autoLayout(gridCameraIds, tiling));
    }, [gridCameraIds, tiling, resetKey, configFingerprint]);

    const layoutBeforeDragRef = useRef<LayoutItem[]>(layout);
    const handleDragStart = useCallback(() => { layoutBeforeDragRef.current = layout; }, [layout]);

    const handleDragStop = useCallback((_: Layout, _old: LayoutItem | null, newItem: LayoutItem | null) => {
        const dropped = newItem && dropTile(layoutBeforeDragRef.current, newItem, tiling.rows);
        if (dropped) setLayout(dropped);
    }, [tiling.rows]);

    const handleLayoutChange = useCallback((_: Layout) => {}, []);
    const handleResizeStop = useCallback((newLayout: Layout) => { setLayout([...newLayout]); }, []);

    const rowHeight = rowHeightFor(containerHeight, tiling.rows, MARGIN);

    if (gridCameraIds.length === 0) {
        return (
            <div ref={containerRef} className="camera-grid-empty-state-container camera-grid-container">
                <CameraEmptyState />
            </div>
        );
    }

    return (
        <div ref={containerRef} className="camera-grid-custom mt-1 br-2 camera-grid-container">
            <ReactGridLayout
                width={containerWidth}
                layout={layout}
                gridConfig={{ cols: GRID_COLS, rowHeight, margin: MARGIN, containerPadding: [0, 0] as [number, number] }}
                dragConfig={{ enabled: true }}
                resizeConfig={{ enabled: true }}
                compactor={noCompactor}
                onLayoutChange={handleLayoutChange}
                onDragStart={handleDragStart}
                onDragStop={handleDragStop}
                onResizeStop={handleResizeStop}
            >
                {gridCameraIds.map((cameraId) => (
                    <div key={cameraId} className={clsx("camera-cell", isRecording && "recording")}>
                        <CameraGridCell cameraId={cameraId} />
                    </div>
                ))}
            </ReactGridLayout>
        </div>
    );
};
