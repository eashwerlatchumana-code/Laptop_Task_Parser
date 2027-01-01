// Electron main process for the Sidequest desktop widget.
//
// The window is frameless and transparent, sits on the desktop layer (behind
// the desktop icons, like Rainmeter) and talks to the FastAPI backend on
// localhost through net.fetch, so no CORS setup is needed.

const { app, BrowserWindow, ipcMain, net, screen } = require('electron');
const path = require('node:path');

const API_BASE = process.env.WIDGET_API_BASE || 'http://localhost:8000';
const WIDGET_WIDTH = 440;
const BASE_HEIGHT = 645;
const EDGE_MARGIN = 32;

let win = null;

function createWindow() {
  const area = screen.getPrimaryDisplay().workArea;

  win = new BrowserWindow({
    width: WIDGET_WIDTH,
    height: BASE_HEIGHT,
    x: area.x + area.width - WIDGET_WIDTH - EDGE_MARGIN,
    y: area.y + EDGE_MARGIN,
    frame: false,
    transparent: true,
    resizable: false,
    movable: false,
    minimizable: false,
    maximizable: false,
    fullscreenable: false,
    skipTaskbar: true,
    hasShadow: false,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  win.loadFile(path.join(__dirname, 'index.html'));

  win.once('ready-to-show', () => {
    win.showInactive();
    pinToDesktop(win);
  });

  win.on('closed', () => {
    win = null;
  });
}

// --- Desktop layer ---------------------------------------------------------
//
// Windows draws the desktop in a window called WorkerW that sits behind the
// icons. Reparenting our window into it is the classic wallpaper-widget trick
// (the one Rainmeter and Wallpaper Engine use). Windows 11 24H2 changed the
// window hierarchy, so we accept the desktop window itself as a fallback host.

function pinToDesktop(browserWindow) {
  if (process.platform !== 'win32') return;

  let koffi;
  try {
    koffi = require('koffi');
  } catch (error) {
    console.warn('koffi is not installed; the widget stays a normal window.');
    return;
  }

  try {
    const user32 = koffi.load('user32.dll');

    const FindWindowW = user32.func(
      'uintptr_t __stdcall FindWindowW(str16 className, str16 windowName)'
    );
    const FindWindowExW = user32.func(
      'uintptr_t __stdcall FindWindowExW(uintptr_t parent, uintptr_t childAfter, str16 className, str16 windowName)'
    );
    const SendMessageTimeoutW = user32.func(
      'intptr_t __stdcall SendMessageTimeoutW(uintptr_t hwnd, uint32_t msg, uintptr_t wParam, intptr_t lParam, uint32_t flags, uint32_t timeout, void *result)'
    );
    const SetParent = user32.func(
      'uintptr_t __stdcall SetParent(uintptr_t child, uintptr_t newParent)'
    );
    const EnumWindowsProc = koffi.proto(
      'bool __stdcall EnumWindowsProc(uintptr_t hwnd, intptr_t lParam)'
    );
    const EnumWindows = user32.func(
      'bool __stdcall EnumWindows(EnumWindowsProc *callback, intptr_t lParam)'
    );

    const progman = FindWindowW('Progman', null);
    if (!progman) return;

    // Ask Progman to spawn the WorkerW window that hosts the wallpaper.
    SendMessageTimeoutW(progman, 0x052c, 0, 0, 0, 1000, null);

    let host = 0n;
    const callback = koffi.register((hwnd) => {
      const defView = FindWindowExW(hwnd, 0n, 'SHELLDLL_DefView', null);
      if (!defView) return true;
      // Classic layout: the next WorkerW sibling of the icon host.
      // Windows 11 24H2: no sibling, so the icon host itself is the desktop.
      host = FindWindowExW(0n, hwnd, 'WorkerW', null) || hwnd;
      return false;
    }, koffi.pointer(EnumWindowsProc));

    EnumWindows(callback, 0);
    koffi.unregister(callback);

    if (!host) host = progman;

    const handle = browserWindow.getNativeWindowHandle();
    const hwnd =
      handle.length >= 8
        ? handle.readBigUInt64LE(0)
        : BigInt(handle.readUInt32LE(0));

    SetParent(hwnd, host);
  } catch (error) {
    console.warn('Could not pin the widget to the desktop layer:', error);
  }
}

// --- Backend calls ---------------------------------------------------------

async function api(pathname, options = {}) {
  try {
    const response = await net.fetch(`${API_BASE}${pathname}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    });
    const text = await response.text();
    const data = text ? JSON.parse(text) : null;
    return {
      ok: response.ok,
      status: response.status,
      data,
      error: response.ok ? null : (data && data.detail) || text || `HTTP ${response.status}`,
    };
  } catch (error) {
    return {
      ok: false,
      status: 0,
      data: null,
      error: `Cannot reach the backend at ${API_BASE}. Is it running?`,
    };
  }
}

ipcMain.handle('api:model-status', () => api('/api/model/status'));
ipcMain.handle('api:model-load', () => api('/api/model/load', { method: 'POST' }));
ipcMain.handle('api:model-unload', () => api('/api/model/unload', { method: 'POST' }));
ipcMain.handle('api:tasks', () => api('/api/tasks'));
ipcMain.handle('api:parse', (_event, text) =>
  api('/api/parse', { method: 'POST', body: JSON.stringify({ text }) })
);
ipcMain.handle('api:delete-task', (_event, id) =>
  api(`/api/tasks/${encodeURIComponent(id)}`, { method: 'DELETE' })
);

// The renderer asks for a taller window when the error strip shows.
ipcMain.handle('ui:set-height', (_event, height) => {
  if (!win) return;
  const next = Math.max(BASE_HEIGHT, Math.ceil(height));
  const [width] = win.getContentSize();
  win.setContentSize(width, next);
});

// --- Lifecycle -------------------------------------------------------------

app.whenReady().then(() => {
  createWindow();

  // Start with Windows, so the widget is there without opening it.
  app.setLoginItemSettings({
    openAtLogin: true,
    path: process.execPath,
    args: app.isPackaged ? [] : [app.getAppPath()],
  });
});

app.on('window-all-closed', () => app.quit());
