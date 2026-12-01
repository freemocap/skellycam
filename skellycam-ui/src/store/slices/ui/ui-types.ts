export interface UIState {
    openCameraSettingsId: string | null;
    // the button that opened the box: one camera settings box is open at a time, from a row or a tile (camera-requests.md 1.8)
    openCameraSettingsFrom: 'row' | 'tile' | null;
}
